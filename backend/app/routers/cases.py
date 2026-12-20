import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, has_ai_processing_consent
from app.models.models import (
    Case,
    CaseTimelineEvent,
    Document,
    EvidenceMatch,
    Merchant,
    Transaction,
    User,
)
from app.schemas.schemas import (
    CaseCreateRequest,
    CaseTimelineOut,
    CaseUpdateRequest,
    MerchantOut,
    TransactionOut,
)
from app.services.ai_service import generate_case_summary_and_draft
from app.services.case_officer_tools import redact_document_text
from app.services.pdf_service import build_case_file_pdf

router = APIRouter(prefix="/api/cases", tags=["Cases & Case File Generator"])

VALID_CASE_STATUSES = [
    "New",
    "Under Review",
    "Evidence Collection",
    "Case File Ready",
    "Awaiting Merchant Approval",
    "Submitted by Merchant",
    "Resolved",
    "Additional Information Required",
]


def _get_merchant(current_user: User, db: Session) -> Merchant:
    if current_user.merchant:
        return current_user.merchant
    m = db.query(Merchant).first()
    if not m:
        raise HTTPException(status_code=404, detail="Merchant not found")
    return m


def _missing_info_not_covered_by_checklist(
    missing_info: List[Any], checklist: List[Dict[str, Any]]
) -> List[str]:
    categories = {
        "kyc_copy": ("kyc", "pan", "aadhaar", "aadhar", "shop act"),
        "bank_statement": ("bank statement", "statement snippet"),
    }

    def category_for(value: str) -> Optional[str]:
        normalized = value.casefold()
        return next(
            (
                key
                for key, terms in categories.items()
                if any(term in normalized for term in terms)
            ),
            None,
        )

    checklist_categories = {
        item["key"] for item in checklist if item.get("key") in categories
    }
    remaining = []
    seen = set()
    for item in missing_info:
        if not isinstance(item, str) or not item.strip():
            continue
        category = category_for(item)
        if category in checklist_categories:
            continue
        normalized = " ".join(item.casefold().split())
        if normalized not in seen:
            seen.add(normalized)
            remaining.append(item)
    return remaining


def _build_case_report_dict(case: Case, db: Session) -> Dict[str, Any]:
    merchant = case.merchant
    txn = case.transaction
    docs = db.query(Document).filter(Document.case_id == case.id).all()
    matches = (
        db.query(EvidenceMatch)
        .filter(EvidenceMatch.case_id == case.id)
        .all()
    )

    notice_fields: Dict[str, Any] = {}
    has_notice = False
    has_invoice = False
    has_soundbox_or_upi = False
    has_kyc = False
    has_bank_statement = False

    for d in docs:
        if d.doc_type == "freeze_notice":
            has_notice = True
            for f in d.extracted_fields:
                if f.field_value:
                    notice_fields[f.field_name] = f.field_value
        elif d.doc_type in ("sales_invoice", "purchase_bill"):
            has_invoice = True
        elif d.doc_type in ("soundbox_record", "upi_statement", "payment_screenshot"):
            has_soundbox_or_upi = True
        elif d.doc_type == "merchant_kyc":
            has_kyc = True
        elif d.doc_type == "bank_statement":
            has_bank_statement = True

    try:
        missing_info = json.loads(case.missing_info_json or "[]")
    except Exception:
        missing_info = []

    checklist = [
        {"key": "freeze_notice", "label": "Bank Freeze / Lien Notice", "collected": has_notice},
        {"key": "sales_invoice", "label": "Sales Invoice / Purchase Bill", "collected": has_invoice},
        {"key": "payment_proof", "label": "Paytm Soundbox / UPI Statement / Screenshot", "collected": has_soundbox_or_upi},
        {"key": "merchant_explanation", "label": "Merchant Written Explanation", "collected": bool(case.merchant_explanation)},
        {"key": "kyc_copy", "label": "Merchant KYC (PAN / Aadhaar / Shop Act)", "collected": has_kyc},
        {"key": "bank_statement", "label": "Bank Statement Snippet", "collected": has_bank_statement},
    ]
    missing_info = _missing_info_not_covered_by_checklist(missing_info, checklist)

    return {
        "id": case.id,
        "case_ref": case.case_ref,
        "title": case.title,
        "status": case.status,
        "internal_review_status": case.internal_review_status,
        "freeze_amount": case.freeze_amount,
        "bank_name": case.bank_name,
        "notice_ref": case.notice_ref,
        "authority_name": case.authority_name,
        "case_file_approved": case.case_file_approved,
        "approved_at": case.approved_at.isoformat() if case.approved_at else None,
        "is_simulated_submission": case.is_simulated_submission,
        "created_at": case.created_at.isoformat(),
        "updated_at": case.updated_at.isoformat(),
        "merchant": MerchantOut.model_validate(merchant).model_dump(),
        "transaction": TransactionOut.model_validate(txn).model_dump() if txn else None,
        "freeze_notice": notice_fields,
        "documents": [
            {
                "id": d.id,
                "doc_type": d.doc_type,
                "id": d.id,
                "original_filename": d.original_filename,
                "ocr_engine": d.ocr_engine,
                "uploaded_at": d.uploaded_at.isoformat(),
                "extracted_fields": {
                    field.field_name: field.field_value
                    for field in d.extracted_fields
                    if field.field_value
                },
            }
            for d in docs
        ],
        "evidence_matches": [
            {
                "id": em.id,
                "document_id": em.document_id,
                "document_name": em.document.original_filename,
                "transaction_id": em.transaction_id,
                "match_status": em.match_status,
                "match_score": em.match_score,
                "explanation": em.explanation,
                "merchant_confirmed": em.merchant_confirmed,
            }
            for em in matches
        ],
        "missing_info": missing_info,
        "merchant_explanation": case.merchant_explanation,
        "ai_summary": case.ai_summary,
        "suggested_response_draft": case.suggested_response_draft,
        "checklist": checklist,
        "timeline": [
            CaseTimelineOut.model_validate(ev).model_dump() for ev in case.timeline_events
        ],
        "admin_notes": [
            {
                "id": n.id,
                "admin_name": n.admin_name,
                "note_type": n.note_type,
                "content": n.content,
                "created_at": n.created_at.isoformat(),
            }
            for n in case.admin_notes
        ],
    }


@router.get("")
def list_cases(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    cases = (
        db.query(Case)
        .filter(Case.merchant_id == merchant.id)
        .order_by(Case.updated_at.desc())
        .all()
    )
    out = []
    for c in cases:
        try:
            missing = json.loads(c.missing_info_json or "[]")
        except Exception:
            missing = []
        out.append(
            {
                "id": c.id,
                "case_ref": c.case_ref,
                "title": c.title,
                "status": c.status,
                "internal_review_status": c.internal_review_status,
                "freeze_amount": c.freeze_amount,
                "bank_name": c.bank_name,
                "notice_ref": c.notice_ref,
                "transaction_ref": c.transaction.txn_ref if c.transaction else None,
                "documents_collected": len(c.documents),
                "pending_actions": missing,
                "case_file_approved": c.case_file_approved,
                "is_simulated_submission": c.is_simulated_submission,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
        )
    return out


@router.post("")
def create_case(
    payload: CaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    now = datetime.now(timezone.utc)
    case_ref = f"FS-CASE-{now.strftime('%Y')}-{int(now.timestamp()) % 10000:04d}"

    txn = None
    if payload.transaction_id:
        txn = (
            db.query(Transaction)
            .filter(Transaction.id == payload.transaction_id, Transaction.merchant_id == merchant.id)
            .first()
        )
        if not txn:
            raise HTTPException(status_code=404, detail="Linked transaction not found")

    new_case = Case(
        case_ref=case_ref,
        merchant_id=merchant.id,
        transaction_id=txn.id if txn else None,
        title=payload.title,
        status="New",
        freeze_amount=payload.freeze_amount or (txn.amount if txn else None),
        bank_name=payload.bank_name or merchant.bank_name,
        notice_ref=payload.notice_ref,
        authority_name=payload.authority_name,
        merchant_explanation=payload.merchant_explanation,
        missing_info_json=json.dumps(["Bank Freeze Notice", "Supporting Sales Invoice / Bill"]),
        is_simulated_submission=True,
    )
    db.add(new_case)
    db.flush()
    db.add(
        CaseTimelineEvent(
            case_id=new_case.id,
            actor_role=current_user.role,
            actor_name=current_user.full_name,
            event_type="case_created",
            title="Case Created",
            description=f"Created case {case_ref}: {payload.title}",
            is_simulated=False,
        )
    )
    db.commit()
    db.refresh(new_case)
    return _build_case_report_dict(new_case, db)


@router.get("/{case_id}")
def get_case_detail(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    q = db.query(Case).filter(Case.id == case_id)
    if current_user.role != "admin":
        q = q.filter(Case.merchant_id == merchant.id)
    case = q.first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return _build_case_report_dict(case, db)


@router.post("/{case_id}/generate-summary")
async def generate_case_ai_summary(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not has_ai_processing_consent(current_user):
        raise HTTPException(
            status_code=403,
            detail=(
                "Updated consent for processing by configured Gemini and/or Groq providers, "
                "including fallback, is required before generating an AI case summary."
            ),
        )
    merchant = _get_merchant(current_user, db)
    case = db.query(Case).filter(Case.id == case_id, Case.merchant_id == merchant.id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    report = _build_case_report_dict(case, db)
    case_documents = {
        document.id: document
        for document in db.query(Document).filter(Document.case_id == case.id).all()
    }
    ai_res = await generate_case_summary_and_draft(
        {
            "case": {
                "source_id": f"case:{case.id}",
                "case_ref": case.case_ref,
                "status": case.status,
                "notice_ref": case.notice_ref,
                "bank_name": case.bank_name,
                "freeze_amount": case.freeze_amount,
                "authority_name": case.authority_name,
                "merchant_explanation": case.merchant_explanation,
                "recorded_missing_info": report["missing_info"],
            },
            "merchant": {
                **report["merchant"],
                "source_id": f"merchant:{report['merchant']['id']}",
            },
            "transaction": (
                {
                    **report["transaction"],
                    "source_id": f"transaction:{report['transaction']['id']}",
                }
                if report["transaction"]
                else {}
            ),
            "document_checklist": report["checklist"],
            "documents": [
                {
                    **document,
                    "source_id": f"document:{document['id']}",
                    "ocr_text": redact_document_text(
                        case_documents[document["id"]].ocr_text[:3500]
                    ),
                }
                for document in report["documents"]
            ],
            "evidence_matches": [
                {
                    **match,
                    "source_id": f"evidence_match:{match['id']}",
                }
                for match in report["evidence_matches"]
            ],
        }
    )
    case.ai_summary = ai_res["ai_summary"]
    case.suggested_response_draft = ai_res["suggested_response_draft"]
    if case.status in ("New", "Evidence Collection"):
        case.status = "Awaiting Merchant Approval"

    db.add(
        CaseTimelineEvent(
            case_id=case.id,
            actor_role="system",
            actor_name="Freeze Shield AI",
            event_type="summary_generated",
            title="AI Case Summary & Draft Generated",
            description=f"Generated traceable case summary and response draft (provider: {ai_res.get('provider_used', 'fallback')}).",
            is_simulated=False,
        )
    )
    db.commit()
    db.refresh(case)
    return _build_case_report_dict(case, db)


@router.put("/{case_id}")
def update_case(
    case_id: int,
    payload: CaseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    case = db.query(Case).filter(Case.id == case_id, Case.merchant_id == merchant.id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if payload.status is not None:
        if payload.status not in VALID_CASE_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid case status")
        old_status = case.status
        case.status = payload.status
        is_sim = payload.status in ("Submitted by Merchant", "Resolved")
        db.add(
            CaseTimelineEvent(
                case_id=case.id,
                actor_role=current_user.role,
                actor_name=current_user.full_name,
                event_type="status_updated",
                title=f"Status Changed to {payload.status}",
                description=f"Case status updated from '{old_status}' to '{payload.status}'"
                + (" (Demo simulation — external bank submission is not automated)." if is_sim else "."),
                is_simulated=is_sim,
            )
        )

    for attr in (
        "merchant_explanation",
        "bank_name",
        "notice_ref",
        "authority_name",
        "freeze_amount",
        "ai_summary",
        "suggested_response_draft",
    ):
        val = getattr(payload, attr)
        if val is not None:
            setattr(case, attr, val)

    if payload.case_file_approved is True and not case.case_file_approved:
        case.case_file_approved = True
        case.approved_at = datetime.now(timezone.utc)
        if case.status in ("New", "Evidence Collection", "Awaiting Merchant Approval"):
            case.status = "Case File Ready"
        db.add(
            CaseTimelineEvent(
                case_id=case.id,
                actor_role="merchant",
                actor_name=current_user.full_name,
                event_type="case_approved",
                title="Merchant Approved Case File",
                description="Merchant reviewed extracted facts, matched evidence, and approved the Case File for PDF export.",
                is_simulated=False,
            )
        )

    db.commit()
    db.refresh(case)
    return _build_case_report_dict(case, db)


@router.get("/{case_id}/pdf")
def download_case_pdf(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    q = db.query(Case).filter(Case.id == case_id)
    if current_user.role != "admin":
        q = q.filter(Case.merchant_id == merchant.id)
    case = q.first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    report = _build_case_report_dict(case, db)
    pdf_bytes = build_case_file_pdf(report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="FreezeShield_{case.case_ref}.pdf"'
        },
    )
