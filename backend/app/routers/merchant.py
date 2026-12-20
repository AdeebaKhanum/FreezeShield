import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Case,
    CaseTimelineEvent,
    Document,
    EvidenceMatch,
    Merchant,
    RiskAlert,
    Transaction,
    User,
)
from app.schemas.schemas import MerchantOut, RiskAlertOut, TransactionOut
from app.services.risk_engine import assess_transaction_risk

router = APIRouter(prefix="/api/merchant", tags=["Merchant Dashboard"])


def _get_merchant(current_user: User, db: Session) -> Merchant:
    if current_user.merchant:
        return current_user.merchant
    # Allow admin to inspect default demo merchant if needed
    m = db.query(Merchant).first()
    if not m:
        raise HTTPException(status_code=404, detail="Merchant profile not found")
    return m


@router.get("/profile", response_model=MerchantOut)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_merchant(current_user, db)


@router.get("/overview")
def get_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    txns = (
        db.query(Transaction)
        .filter(Transaction.merchant_id == merchant.id)
        .order_by(Transaction.timestamp.desc())
        .all()
    )
    cases = (
        db.query(Case)
        .filter(Case.merchant_id == merchant.id)
        .order_by(Case.updated_at.desc())
        .all()
    )
    docs = db.query(Document).filter(Document.merchant_id == merchant.id).all()
    documents_by_case: dict[int, list[Document]] = defaultdict(list)
    for document in docs:
        if document.case_id is not None:
            documents_by_case[document.case_id].append(document)
    alerts = (
        db.query(RiskAlert)
        .filter(RiskAlert.merchant_id == merchant.id)
        .order_by(RiskAlert.created_at.desc())
        .all()
    )

    total_transactions = len(txns)
    flagged_transactions = sum(
        1 for t in txns if t.risk_level in ("Needs Review", "High Risk")
    )
    active_freeze_cases = sum(
        1 for c in cases if c.status not in ("Resolved",)
    )
    cases_prepared = sum(
        1
        for c in cases
        if c.case_file_approved
        or c.status in ("Case File Ready", "Submitted by Merchant", "Resolved")
    )

    # Calculate pending documents across active cases
    pending_docs = 0
    for c in cases:
        if c.status != "Resolved":
            try:
                missing = json.loads(c.missing_info_json or "[]")
                pending_docs += len(missing)
            except Exception:
                pass

    # Daily transaction activity chart
    daily_map: dict[str, dict] = defaultdict(lambda: {"date": "", "amount": 0.0, "count": 0, "flagged": 0})
    for t in txns:
        d_key = t.timestamp.strftime("%d %b")
        daily_map[d_key]["date"] = d_key
        daily_map[d_key]["amount"] += t.amount
        daily_map[d_key]["count"] += 1
        if t.risk_level != "Low Risk":
            daily_map[d_key]["flagged"] += 1
    activity_chart = list(reversed(list(daily_map.values())))

    # Risk distribution chart
    risk_counts = {"Low Risk": 0, "Needs Review": 0, "High Risk": 0}
    for t in txns:
        risk_counts[t.risk_level] = risk_counts.get(t.risk_level, 0) + 1
    risk_chart = [
        {"name": "Low Risk", "value": risk_counts["Low Risk"], "color": "#0D9488"},
        {"name": "Needs Review", "value": risk_counts["Needs Review"], "color": "#D97706"},
        {"name": "High Risk", "value": risk_counts["High Risk"], "color": "#DC2626"},
    ]

    # Recent timeline activity
    case_ids = [c.id for c in cases]
    recent_events = (
        db.query(CaseTimelineEvent)
        .filter(CaseTimelineEvent.case_id.in_(case_ids))
        .order_by(CaseTimelineEvent.created_at.desc())
        .limit(6)
        .all()
        if case_ids
        else []
    )

    return {
        "merchant": MerchantOut.model_validate(merchant).model_dump(),
        "stats": {
            "total_transactions": total_transactions,
            "flagged_for_review": flagged_transactions,
            "active_freeze_cases": active_freeze_cases,
            "documents_pending": pending_docs,
            "cases_prepared": cases_prepared,
            "total_documents_uploaded": len(docs),
        },
        "activity_chart": activity_chart,
        "risk_chart": risk_chart,
        "recent_transactions": [
            TransactionOut.model_validate(t).model_dump() for t in txns[:5]
        ],
        "active_cases": [
            {
                "id": c.id,
                "case_ref": c.case_ref,
                "title": c.title,
                "status": c.status,
                "freeze_amount": c.freeze_amount,
                "bank_name": c.bank_name,
                "notice_ref": c.notice_ref,
                "has_notice": any(d.doc_type == "freeze_notice" for d in documents_by_case[c.id]),
                "has_evidence": any(d.doc_type != "freeze_notice" for d in documents_by_case[c.id]),
                "documents_collected": len(documents_by_case[c.id]),
                "case_file_approved": c.case_file_approved,
                "support_route_complete": c.status == "Submitted by Merchant" and not c.is_simulated_submission,
                "is_simulated_submission": c.is_simulated_submission,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in cases
        ],
        "alerts": [
            {
                "id": a.id,
                "transaction_id": a.transaction_id,
                "severity": a.severity,
                "title": a.title,
                "description": a.description,
                "acknowledged": a.acknowledged,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts[:5]
        ],
        "recent_activity": [
            {
                "id": ev.id,
                "title": ev.title,
                "description": ev.description,
                "actor_name": ev.actor_name,
                "is_simulated": ev.is_simulated,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in recent_events
        ],
    }


@router.get("/transactions")
def list_transactions(
    search: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None),
    sort_by: str = Query("timestamp"),
    sort_dir: str = Query("desc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    q = db.query(Transaction).filter(Transaction.merchant_id == merchant.id)

    if risk_level and risk_level != "All":
        q = q.filter(Transaction.risk_level == risk_level)
    if status_filter and status_filter != "All":
        q = q.filter(Transaction.status == status_filter)

    txns = q.all()
    if search:
        s = search.strip().lower()
        txns = [
            t
            for t in txns
            if s in t.txn_ref.lower()
            or s in t.payer_id.lower()
            or (t.payer_name and s in t.payer_name.lower())
            or s in t.payment_method.lower()
        ]

    reverse = sort_dir.lower() != "asc"
    if sort_by == "amount":
        txns.sort(key=lambda x: x.amount, reverse=reverse)
    elif sort_by == "risk_score":
        txns.sort(key=lambda x: x.risk_score, reverse=reverse)
    else:
        txns.sort(key=lambda x: x.timestamp, reverse=reverse)

    return [TransactionOut.model_validate(t).model_dump() for t in txns]


@router.get("/transactions/{txn_id}")
def get_transaction_detail(
    txn_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    txn = (
        db.query(Transaction)
        .filter(Transaction.id == txn_id, Transaction.merchant_id == merchant.id)
        .first()
    )
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    risk = assess_transaction_risk(
        amount=txn.amount,
        avg_ticket_size=merchant.avg_ticket_size,
        is_first_time_payer=txn.is_first_time_payer,
        refund_count_30d=txn.refund_count_30d,
        cashback_request_flag=txn.cashback_request_flag,
        txns_in_last_hour=txn.txns_in_last_hour,
        timestamp=txn.timestamp,
    )
    matches = (
        db.query(EvidenceMatch)
        .filter(EvidenceMatch.transaction_id == txn.id)
        .all()
    )
    linked_cases = db.query(Case).filter(Case.transaction_id == txn.id).all()

    return {
        "transaction": TransactionOut.model_validate(txn).model_dump(),
        "risk_factors": [
            {"factor": f.factor, "points": f.points, "detail": f.detail}
            for f in risk.factors
        ],
        "evidence_matches": [
            {
                "id": m.id,
                "document_id": m.document_id,
                "document_name": m.document.original_filename if m.document else "Document",
                "match_status": m.match_status,
                "match_score": m.match_score,
                "explanation": m.explanation,
                "merchant_confirmed": m.merchant_confirmed,
            }
            for m in matches
        ],
        "linked_cases": [
            {"id": c.id, "case_ref": c.case_ref, "status": c.status, "title": c.title}
            for c in linked_cases
        ],
    }


class SimulateTxnRequest(BaseModel):
    amount: float
    payer_id: str
    payer_name: Optional[str] = None
    payment_method: str = "Paytm Soundbox"
    is_first_time_payer: bool = True
    refund_count_30d: int = 0
    cashback_request_flag: bool = False
    txns_in_last_hour: int = 1


@router.post("/transactions/simulate")
def simulate_transaction(
    payload: SimulateTxnRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Creates a clearly labelled simulated Paytm-style transaction and scores it."""
    merchant = _get_merchant(current_user, db)
    now = datetime.now(timezone.utc)
    ref = f"PTM-UPI-{now.strftime('%Y%m%d')}-{int(now.timestamp()) % 10000:04d}"
    risk = assess_transaction_risk(
        amount=payload.amount,
        avg_ticket_size=merchant.avg_ticket_size,
        is_first_time_payer=payload.is_first_time_payer,
        refund_count_30d=payload.refund_count_30d,
        cashback_request_flag=payload.cashback_request_flag,
        txns_in_last_hour=payload.txns_in_last_hour,
        timestamp=now,
    )
    txn = Transaction(
        merchant_id=merchant.id,
        txn_ref=ref,
        timestamp=now,
        amount=payload.amount,
        payer_id=payload.payer_id,
        payer_name=payload.payer_name,
        payment_method=payload.payment_method,
        status="Held" if risk.risk_level == "High Risk" else "Completed",
        is_first_time_payer=payload.is_first_time_payer,
        refund_count_30d=payload.refund_count_30d,
        cashback_request_flag=payload.cashback_request_flag,
        txns_in_last_hour=payload.txns_in_last_hour,
        risk_score=risk.score,
        risk_level=risk.risk_level,
        risk_explanation=risk.explanation,
        is_simulated=True,
    )
    db.add(txn)
    db.flush()

    if risk.risk_level in ("Needs Review", "High Risk"):
        db.add(
            RiskAlert(
                merchant_id=merchant.id,
                transaction_id=txn.id,
                severity="high" if risk.risk_level == "High Risk" else "medium",
                title=f"{risk.risk_level}: {ref} (₹{payload.amount:,.0f})",
                description=risk.explanation,
                factors_json=json.dumps(
                    [{"factor": f.factor, "points": f.points, "detail": f.detail} for f in risk.factors]
                ),
            )
        )
    db.commit()
    db.refresh(txn)
    return TransactionOut.model_validate(txn).model_dump()


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    alert = (
        db.query(RiskAlert)
        .filter(RiskAlert.id == alert_id, RiskAlert.merchant_id == merchant.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    return {"status": "acknowledged", "id": alert_id}
