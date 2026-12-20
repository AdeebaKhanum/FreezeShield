import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.models import (
    AdminNote,
    Case,
    CaseTimelineEvent,
    Document,
    Merchant,
    RiskAlert,
    User,
)
from app.routers.cases import VALID_CASE_STATUSES, _build_case_report_dict
from app.schemas.schemas import AdminCaseUpdateRequest

router = APIRouter(prefix="/api/admin", tags=["Admin Operations"])


@router.get("/overview")
def admin_overview(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_merchants = db.query(Merchant).count()
    cases = db.query(Case).order_by(Case.updated_at.desc()).all()
    total_active_cases = sum(1 for c in cases if c.status != "Resolved")
    cases_awaiting_review = sum(
        1
        for c in cases
        if c.internal_review_status in ("Pending Triage", "In Review")
    )
    high_risk_alerts = db.query(RiskAlert).filter(RiskAlert.severity == "high").count()
    documents_uploaded = db.query(Document).count()

    prepared = sum(
        1
        for c in cases
        if c.case_file_approved
        or c.status in ("Case File Ready", "Submitted by Merchant", "Resolved")
    )
    completion_rate = round((prepared / len(cases)) * 100, 1) if cases else 0.0

    recent_events = (
        db.query(CaseTimelineEvent)
        .order_by(CaseTimelineEvent.created_at.desc())
        .limit(8)
        .all()
    )

    return {
        "stats": {
            "total_merchants": total_merchants,
            "total_active_cases": total_active_cases,
            "cases_awaiting_review": cases_awaiting_review,
            "high_risk_alerts": high_risk_alerts,
            "documents_uploaded": documents_uploaded,
            "completion_rate": completion_rate,
        },
        "recent_activity": [
            {
                "id": ev.id,
                "case_id": ev.case_id,
                "title": ev.title,
                "description": ev.description,
                "actor_name": ev.actor_name,
                "is_simulated": ev.is_simulated,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in recent_events
        ],
    }


@router.get("/cases")
def admin_list_cases(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cases = db.query(Case).order_by(Case.updated_at.desc()).all()
    out = []
    for c in cases:
        out.append(
            {
                "id": c.id,
                "case_ref": c.case_ref,
                "merchant_name": c.merchant.business_name if c.merchant else "Unknown",
                "owner_name": c.merchant.owner_name if c.merchant else "Unknown",
                "title": c.title,
                "status": c.status,
                "internal_review_status": c.internal_review_status,
                "freeze_amount": c.freeze_amount,
                "bank_name": c.bank_name,
                "documents_count": len(c.documents),
                "matches_count": len(c.evidence_matches),
                "notes_count": len(c.admin_notes),
                "updated_at": c.updated_at.isoformat(),
            }
        )
    return out


@router.get("/cases/{case_id}")
def admin_case_detail(
    case_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return _build_case_report_dict(case, db)


@router.post("/cases/{case_id}/review")
def admin_review_case(
    case_id: int,
    payload: AdminCaseUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if payload.internal_review_status:
        case.internal_review_status = payload.internal_review_status
        db.add(
            CaseTimelineEvent(
                case_id=case.id,
                actor_role="admin",
                actor_name=admin_user.full_name,
                event_type="admin_review",
                title=f"Internal Review: {payload.internal_review_status}",
                description=f"Ops updated internal review status to '{payload.internal_review_status}'.",
                is_simulated=False,
            )
        )

    if payload.status:
        if payload.status not in VALID_CASE_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid status")
        case.status = payload.status

    if payload.note_content and payload.note_content.strip():
        note_type = payload.note_type or "note"
        db.add(
            AdminNote(
                case_id=case.id,
                admin_user_id=admin_user.id,
                admin_name=admin_user.full_name,
                note_type=note_type,
                content=payload.note_content.strip(),
            )
        )
        if note_type == "missing_evidence":
            try:
                existing_missing = json.loads(case.missing_info_json or "[]")
            except Exception:
                existing_missing = []
            existing_missing.append(payload.note_content.strip())
            case.missing_info_json = json.dumps(list(dict.fromkeys(existing_missing)))
            if case.status not in ("Resolved",):
                case.status = "Additional Information Required"

        db.add(
            CaseTimelineEvent(
                case_id=case.id,
                actor_role="admin",
                actor_name=admin_user.full_name,
                event_type="admin_note",
                title="Ops Flagged Missing Evidence" if note_type == "missing_evidence" else "Ops Added Internal Note",
                description=payload.note_content.strip(),
                is_simulated=False,
            )
        )

    db.commit()
    db.refresh(case)
    return _build_case_report_dict(case, db)
