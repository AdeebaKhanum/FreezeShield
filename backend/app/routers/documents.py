import json
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, has_ai_processing_consent, mask_account_number
from app.models.models import (
    Case,
    CaseTimelineEvent,
    Document,
    EvidenceMatch,
    ExtractedDocumentField,
    Merchant,
    Transaction,
    User,
)
from app.schemas.schemas import (
    DocumentOut,
    EvidenceMatchOut,
    FieldUpdateItem,
    MatchConfirmRequest,
)
from app.services.ai_service import AIProviderUnavailable, explain_freeze_notice
from app.services.matching_service import evaluate_document_against_transaction
from app.services.ocr_service import (
    estimate_field_confidence,
    extract_document_text,
    extract_structured_fields,
)

router = APIRouter(prefix="/api/documents", tags=["Documents, OCR & Evidence"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt"}


def _get_merchant(current_user: User, db: Session) -> Merchant:
    if current_user.merchant:
        return current_user.merchant
    m = db.query(Merchant).first()
    if not m:
        raise HTTPException(status_code=404, detail="Merchant not found")
    return m


def _serialize_doc(doc: Document) -> dict:
    try:
        steps = json.loads(doc.next_steps_json or "[]")
    except Exception:
        steps = []
    result = DocumentOut(
        id=doc.id,
        case_id=doc.case_id,
        doc_type=doc.doc_type,
        original_filename=doc.original_filename,
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size_bytes,
        ocr_text=doc.ocr_text,
        ocr_engine=doc.ocr_engine,
        extracted_summary=doc.extracted_summary,
        ai_explanation=doc.ai_explanation,
        next_steps=steps,
        uploaded_at=doc.uploaded_at,
        extracted_fields=doc.extracted_fields,
    ).model_dump()
    result["ai_error"] = (
        "No AI explanation has been generated for this notice."
        if doc.doc_type == "freeze_notice" and not doc.ai_explanation
        else None
    )
    result["explanation_mode"] = (
        "local-evidence-only"
        if (doc.ai_explanation or "").startswith("Local evidence-only explanation")
        else "ai-assisted" if doc.ai_explanation else None
    )
    return result


@router.get("")
def list_documents(
    doc_type: Optional[str] = None,
    case_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    q = db.query(Document).filter(Document.merchant_id == merchant.id)
    if doc_type:
        q = q.filter(Document.doc_type == doc_type)
    if case_id:
        q = q.filter(Document.case_id == case_id)
    docs = q.order_by(Document.uploaded_at.desc()).all()
    return [_serialize_doc(d) for d in docs]


@router.post("/upload")
async def upload_document(
    file: Optional[UploadFile] = File(None),
    raw_text: Optional[str] = Form(None),
    doc_type: str = Form("freeze_notice"),
    case_id: Optional[int] = Form(None),
    transaction_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Uploads a freeze notice or supporting evidence (PDF, PNG/JPG, or pasted bank text),
    runs real OCR/text extraction, extracts structured fields, runs AI explanation (for notices),
    and runs transaction matching (for evidence).
    """
    merchant = _get_merchant(current_user, db)
    if not has_ai_processing_consent(current_user):
        raise HTTPException(
            status_code=403,
            detail=(
                "Updated consent for processing by configured Gemini and/or Groq providers, "
                "including fallback, is required before uploading or analysing documents."
            ),
        )
    valid_types = {
        "freeze_notice",
        "sales_invoice",
        "purchase_bill",
        "upi_statement",
        "payment_screenshot",
        "soundbox_record",
        "merchant_kyc",
        "bank_statement",
    }
    if doc_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid doc_type. Must be one of {sorted(valid_types)}")

    if file is None and not (raw_text and raw_text.strip()):
        raise HTTPException(status_code=400, detail="Please upload a file or provide notice text.")

    if file is not None:
        ext = Path(file.filename or "upload.bin").suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Allowed: PDF, PNG, JPG, WEBP, TXT.",
            )
        content = await file.read()
        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.",
            )
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        stored_filename = f"{uuid.uuid4().hex}{ext}"
        dest = settings.upload_path / stored_filename
        dest.write_bytes(content)
        original_name = file.filename or stored_filename
        mime_type = file.content_type or "application/octet-stream"
        size_bytes = len(content)
    else:
        stored_filename = f"{uuid.uuid4().hex}.txt"
        dest = settings.upload_path / stored_filename
        text_bytes = raw_text.strip().encode("utf-8")
        dest.write_bytes(text_bytes)
        original_name = "pasted_notice_text.txt"
        mime_type = "text/plain"
        size_bytes = len(text_bytes)

    # 1. OCR / Text Extraction
    ocr_text, ocr_engine, source_lines = extract_document_text(dest, mime_type)

    # 2. Structured Field Extraction
    extracted = extract_structured_fields(ocr_text, doc_type, source_lines)

    # 3. AI Notice Explanation (if freeze_notice)
    ai_summary = None
    ai_explanation = None
    next_steps: List[str] = []
    sufficient_info = True
    provider_used = None
    explanation_mode = None
    ai_error = None
    if doc_type == "freeze_notice":
        try:
            ai_res = await explain_freeze_notice(
                ocr_text, extracted.fields, source_lines
            )
            for field_name, field_value in ai_res.get("verified_fields", {}).items():
                extracted.fields[field_name] = field_value
                extracted.confidences[field_name] = estimate_field_confidence(
                    field_name, field_value, source_lines
                )
            extracted.missing_fields = [
                name for name, value in extracted.fields.items() if not value
            ]
            ai_summary = ai_res["original_summary"]
            ai_explanation = ai_res["simple_explanation"]
            next_steps = ai_res["next_steps"]
            sufficient_info = ai_res["sufficient_info"]
            provider_used = ai_res["provider_used"]
            explanation_mode = ai_res.get("explanation_mode", "ai-assisted")
        except AIProviderUnavailable as exc:
            ai_error = str(exc)
    elif doc_type == "merchant_kyc":
        detected = [
            f"{k.replace('_', ' ').title()}: {v}"
            for k, v in extracted.fields.items()
            if v
        ]
        sufficient_info = len(detected) >= 1
        explanation_mode = "local-kyc-ocr"
        ai_explanation = (
            "Masked KYC analysed (" + "; ".join(detected) + ")."
            if detected
            else "Merchant KYC uploaded, but OCR did not detect standard PAN, Aadhaar, or GSTIN fields. Check image clarity or file format."
        )

    # Attach to active case if none provided
    target_case = None
    if case_id:
        target_case = db.query(Case).filter(Case.id == case_id, Case.merchant_id == merchant.id).first()
        if not target_case:
            raise HTTPException(status_code=404, detail="Case not found")
    else:
        target_case = (
            db.query(Case)
            .filter(Case.merchant_id == merchant.id, Case.status != "Resolved")
            .order_by(Case.updated_at.desc())
            .first()
        )

    doc_rec = Document(
        merchant_id=merchant.id,
        case_id=target_case.id if target_case else None,
        doc_type=doc_type,
        original_filename=original_name,
        stored_filename=stored_filename,
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        ocr_text=ocr_text,
        ocr_engine=ocr_engine,
        extracted_summary=ai_summary,
        ai_explanation=ai_explanation,
        next_steps_json=json.dumps(next_steps),
    )
    db.add(doc_rec)
    db.flush()

    for fname, fval in extracted.fields.items():
        db.add(
            ExtractedDocumentField(
                document_id=doc_rec.id,
                field_name=fname,
                field_value=fval,
                confidence=extracted.confidences.get(fname, 0.0),
                is_masked=(fname in extracted.masked_keys),
            )
        )

    # 4. Run Transaction Matching for evidence documents
    created_matches = []
    if doc_type in {
        "sales_invoice",
        "purchase_bill",
        "upi_statement",
        "payment_screenshot",
        "soundbox_record",
        "bank_statement",
    }:
        candidate_txns = []
        if transaction_id:
            t = db.query(Transaction).filter(Transaction.id == transaction_id, Transaction.merchant_id == merchant.id).first()
            if t:
                candidate_txns = [t]
        if not candidate_txns:
            # Score against flagged/held transactions first, or most recent 5
            candidate_txns = (
                db.query(Transaction)
                .filter(Transaction.merchant_id == merchant.id)
                .order_by(Transaction.risk_score.desc(), Transaction.timestamp.desc())
                .limit(5)
                .all()
            )
        best_match = None
        for txn in candidate_txns:
            m_status, m_score, m_exp, m_details = evaluate_document_against_transaction(
                extracted.fields, ocr_text, txn, merchant.business_name
            )
            if best_match is None or m_score > best_match[1]:
                best_match = (txn, m_score, m_status, m_exp, m_details)

        if best_match:
            txn, m_score, m_status, m_exp, m_details = best_match
            em = EvidenceMatch(
                document_id=doc_rec.id,
                transaction_id=txn.id,
                case_id=target_case.id if target_case else None,
                match_status=m_status,
                match_score=m_score,
                explanation=m_exp,
                comparison_details_json=json.dumps(m_details),
                merchant_confirmed="pending",
            )
            db.add(em)
            db.flush()
            created_matches.append(em)

    if target_case:
        db.add(
            CaseTimelineEvent(
                case_id=target_case.id,
                actor_role=current_user.role,
                actor_name=current_user.full_name,
                event_type="document_uploaded",
                title=f"Uploaded {doc_type.replace('_', ' ').title()}",
                description=f"Uploaded '{original_name}' (OCR engine: {ocr_engine}).",
                is_simulated=False,
            )
        )

    db.commit()
    db.refresh(doc_rec)

    res = _serialize_doc(doc_rec)
    res["sufficient_info"] = sufficient_info
    res["missing_fields"] = extracted.missing_fields
    res["provider_used"] = provider_used
    res["explanation_mode"] = explanation_mode
    res["ai_error"] = ai_error or (
        "No AI explanation has been generated for this notice."
        if doc_type == "freeze_notice" and not ai_explanation
        else None
    )
    res["matches"] = [
        {
            "id": m.id,
            "transaction_id": m.transaction_id,
            "match_status": m.match_status,
            "match_score": m.match_score,
            "explanation": m.explanation,
        }
        for m in created_matches
    ]
    return res


@router.put("/{doc_id}/fields")
def update_document_fields(
    doc_id: int,
    updates: List[FieldUpdateItem],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.dpdp_consent_at:
        raise HTTPException(
            status_code=403,
            detail="Purpose-limited consent is required before uploading or analysing documents.",
        )
    merchant = _get_merchant(current_user, db)
    doc = db.query(Document).filter(Document.id == doc_id, Document.merchant_id == merchant.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    existing = {f.field_name: f for f in doc.extracted_fields}
    for upd in updates:
        val = upd.field_value
        is_masked = False
        if upd.field_name == "account_identifier" and val:
            val = mask_account_number(val)
            is_masked = True
        if upd.field_name in existing:
            existing[upd.field_name].field_value = val
            existing[upd.field_name].edited_by_merchant = True
            if is_masked:
                existing[upd.field_name].is_masked = True
        else:
            db.add(
                ExtractedDocumentField(
                    document_id=doc.id,
                    field_name=upd.field_name,
                    field_value=val,
                    confidence=0.0,
                    is_masked=is_masked,
                    edited_by_merchant=True,
                )
            )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.get("/matches")
def list_evidence_matches(
    case_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    q = (
        db.query(EvidenceMatch)
        .join(Document, EvidenceMatch.document_id == Document.id)
        .filter(Document.merchant_id == merchant.id)
    )
    if case_id:
        q = q.filter(EvidenceMatch.case_id == case_id)
    matches = q.order_by(EvidenceMatch.updated_at.desc()).all()
    out = []
    for m in matches:
        try:
            details = json.loads(m.comparison_details_json or "{}")
        except Exception:
            details = {}
        out.append(
            EvidenceMatchOut(
                id=m.id,
                document_id=m.document_id,
                document_name=m.document.original_filename,
                doc_type=m.document.doc_type,
                transaction_id=m.transaction_id,
                txn_ref=m.transaction.txn_ref,
                txn_amount=m.transaction.amount,
                case_id=m.case_id,
                match_status=m.match_status,
                match_score=m.match_score,
                explanation=m.explanation,
                comparison_details=details,
                merchant_confirmed=m.merchant_confirmed,
                updated_at=m.updated_at,
            ).model_dump()
        )
    return out


@router.post("/matches/{match_id}/confirm")
def confirm_or_reject_match(
    match_id: int,
    payload: MatchConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    match = (
        db.query(EvidenceMatch)
        .join(Document, EvidenceMatch.document_id == Document.id)
        .filter(EvidenceMatch.id == match_id, Document.merchant_id == merchant.id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=404, detail="Match record not found")
    if payload.decision == "confirmed":
        try:
            comparison = json.loads(match.comparison_details_json or "{}")
        except json.JSONDecodeError:
            comparison = {}
        if not isinstance(comparison, dict):
            comparison = {}
        ref_check = comparison.get("transaction_ref", {})
        amount_check = comparison.get("amount", {})
        date_check = comparison.get("date", {})
        has_conflicts = any(
            isinstance(check, dict)
            and (
                check.get("state") == "conflict"
                or check.get("matched") == "partial"
            )
            for check in comparison.values()
        )
        date_is_conflicting = (
            isinstance(date_check, dict)
            and date_check.get("doc") is not None
            and date_check.get("matched") is not True
        )
        if (
            match.match_status != "Matched"
            or not isinstance(ref_check, dict)
            or ref_check.get("matched") is not True
            or not isinstance(amount_check, dict)
            or amount_check.get("matched") is not True
            or has_conflicts
            or date_is_conflicting
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "This record still needs review. Resolve mismatches and review the source document "
                    "before confirming its alignment."
                ),
            )
    match.merchant_confirmed = payload.decision
    if match.case_id:
        db.add(
            CaseTimelineEvent(
                case_id=match.case_id,
                actor_role=current_user.role,
                actor_name=current_user.full_name,
                event_type="match_decision",
                title=f"Evidence Match {payload.decision.title()}",
                description=f"Merchant marked '{match.document.original_filename}' vs {match.transaction.txn_ref} as {payload.decision}.",
                is_simulated=False,
            )
        )
    db.commit()
    return {"id": match.id, "merchant_confirmed": match.merchant_confirmed}


@router.get("/samples")
def list_sample_files():
    """Lists downloadable fictional demo documents for testing upload & OCR."""
    sample_dir = Path(__file__).resolve().parents[3] / "sample_docs"
    if not sample_dir.exists():
        return []
    return [
        {"filename": p.name, "size_bytes": p.stat().st_size}
        for p in sorted(sample_dir.iterdir())
        if p.is_file()
    ]


@router.get("/samples/{filename}")
def download_sample_file(filename: str):
    sample_dir = Path(__file__).resolve().parents[3] / "sample_docs"
    target = (sample_dir / filename).resolve()
    if not target.is_file() or target.parent != sample_dir.resolve():
        raise HTTPException(status_code=404, detail="Sample file not found")
    return FileResponse(path=str(target), filename=filename)
