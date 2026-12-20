import json
import logging
from typing import Literal, Optional

import edge_tts
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, has_ai_processing_consent
from app.models.models import Case, ChatMessage, Document, Merchant, Transaction, User
from app.schemas.schemas import ChatMessageOut, ChatSendRequest
from app.services.ai_service import (
    AIProviderUnavailable,
    _call_llm,
    case_officer_unavailable_message,
    generate_assistant_reply,
    is_safe_case_officer_response,
)

router = APIRouter(prefix="/api/assistant", tags=["Freeze Shield AI Assistant"])
logger = logging.getLogger(__name__)


def _get_merchant(current_user: User, db: Session) -> Merchant:
    if current_user.merchant:
        return current_user.merchant
    m = db.query(Merchant).first()
    if not m:
        raise HTTPException(status_code=404, detail="Merchant not found")
    return m


@router.get("/messages")
def get_messages(
    case_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = _get_merchant(current_user, db)
    query = db.query(ChatMessage).filter(ChatMessage.merchant_id == merchant.id)
    if case_id is not None:
        case = (
            db.query(Case)
            .filter(Case.id == case_id, Case.merchant_id == merchant.id)
            .first()
        )
        if not case:
            raise HTTPException(status_code=404, detail="Case not found")
        query = query.filter(ChatMessage.case_id == case.id)
    msgs = query.order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc()).all()
    out = []
    for m in msgs:
        try:
            atts = json.loads(m.attachments_json or "[]")
        except Exception:
            atts = []
        out.append(
            ChatMessageOut(
                id=m.id,
                sender=m.sender,
                language=m.language,
                content=(
                    m.content
                    if m.sender != "assistant" or is_safe_case_officer_response(m.content)
                    else case_officer_unavailable_message(m.language)
                ),
                attachments=atts,
                provider_used=None,
                created_at=m.created_at,
            ).model_dump(exclude={"provider_used"})
        )
    return out


@router.post("/chat")
async def send_chat(
    payload: ChatSendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not has_ai_processing_consent(current_user):
        raise HTTPException(
            status_code=403,
            detail=(
                "Updated consent for processing by configured Gemini and/or Groq providers, "
                "including fallback, is required."
            ),
        )
    merchant = _get_merchant(current_user, db)
    selected_case = None
    if payload.case_id is not None:
        selected_case = (
            db.query(Case)
            .filter(Case.id == payload.case_id, Case.merchant_id == merchant.id)
            .first()
        )
        if not selected_case:
            raise HTTPException(status_code=404, detail="Case not found")
    else:
        selected_case = (
            db.query(Case)
            .filter(Case.merchant_id == merchant.id, Case.status != "Resolved")
            .order_by(Case.updated_at.desc())
            .first()
        )

    conversation_query = db.query(ChatMessage).filter(
        ChatMessage.merchant_id == merchant.id,
        ChatMessage.case_id == (selected_case.id if selected_case else None),
    )
    history_rows = (
        conversation_query.order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(12)
        .all()
    )
    history = [
        {
            "role": "assistant" if row.sender == "assistant" else "user",
            "content": (
                row.content
                if row.sender != "assistant" or is_safe_case_officer_response(row.content)
                else case_officer_unavailable_message(row.language)
            ),
        }
        for row in reversed(history_rows)
    ]

    user_msg = ChatMessage(
        merchant_id=merchant.id,
        case_id=selected_case.id if selected_case else None,
        sender="user",
        language=payload.language,
        content=payload.message.strip(),
        attachments_json=json.dumps(payload.attachments),
    )
    db.add(user_msg)
    db.flush()

    # Build grounded DB context
    cases = (
        db.query(Case)
        .filter(Case.merchant_id == merchant.id, Case.status != "Resolved")
        .order_by(Case.updated_at.desc())
        .limit(5)
        .all()
    )
    flagged = (
        db.query(Transaction)
        .filter(
            Transaction.merchant_id == merchant.id,
            Transaction.risk_level.in_(["Needs Review", "High Risk"]),
        )
        .order_by(Transaction.risk_score.desc())
        .limit(3)
        .all()
    )
    doc_query = db.query(Document).filter(Document.merchant_id == merchant.id)
    if selected_case:
        doc_query = doc_query.filter(Document.case_id == selected_case.id)
    docs = doc_query.order_by(Document.uploaded_at.desc()).limit(10).all()
    notice = next((doc for doc in docs if doc.doc_type == "freeze_notice"), None)
    notice_field_names = {
        "bank_name",
        "notice_ref",
        "notice_date",
        "amount_involved",
        "transaction_ref",
        "authority",
        "reason",
        "required_documents",
    }
    notice_facts = (
        {
            field.field_name: field.field_value
            for field in notice.extracted_fields
            if field.field_name in notice_field_names and field.field_value
        }
        if notice
        else {}
    )

    missing_docs = []
    for c in cases:
        if c.status != "Resolved":
            try:
                missing_docs.extend(json.loads(c.missing_info_json or "[]"))
            except Exception:
                pass

    context = {
        "business_name": merchant.business_name,
        "owner_name": merchant.owner_name,
        "bank_name": merchant.bank_name,
        "masked_bank_account": merchant.masked_bank_account,
        "active_cases": [
            {
                "case_ref": c.case_ref,
                "status": c.status,
                "freeze_amount": c.freeze_amount,
                "bank_name": c.bank_name,
                "notice_ref": c.notice_ref,
            }
            for c in cases
        ],
        "selected_case": (
            {
                "id": selected_case.id,
                "case_ref": selected_case.case_ref,
                "status": selected_case.status,
                "bank_name": selected_case.bank_name,
                "notice_ref": selected_case.notice_ref,
                "freeze_amount": selected_case.freeze_amount,
                "transaction_ref": selected_case.transaction.txn_ref if selected_case.transaction else None,
            }
            if selected_case
            else None
        ),
        "latest_notice_facts": notice_facts,
        "flagged_transactions": [
            {
                "txn_ref": t.txn_ref,
                "amount": t.amount,
                "risk_score": t.risk_score,
                "risk_level": t.risk_level,
                "risk_explanation": t.risk_explanation,
            }
            for t in flagged
        ],
        "uploaded_document_types": sorted({d.doc_type for d in docs}),
        "missing_documents": list(dict.fromkeys(missing_docs)),
    }

    try:
        reply_text, provider = await generate_assistant_reply(
            payload.message.strip()
            + (
                "\n\nFiles just uploaded: " + ", ".join(payload.attachments)
                if payload.attachments
                else ""
            ),
            payload.language,
            context,
            db=db,
            merchant=merchant,
            history=history,
        )
    except AIProviderUnavailable as exc:
        logger.warning(
            "AI Case Officer chat failed after provider fallback: %s",
            exc,
        )
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=case_officer_unavailable_message(payload.language),
        ) from exc

    ai_msg = ChatMessage(
        merchant_id=merchant.id,
        case_id=selected_case.id if selected_case else None,
        sender="assistant",
        language=payload.language,
        content=reply_text,
        provider_used=provider,
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)

    return {
        "user_message": ChatMessageOut(
            id=user_msg.id,
            sender=user_msg.sender,
            language=user_msg.language,
            content=user_msg.content,
            attachments=payload.attachments,
            provider_used=None,
            created_at=user_msg.created_at,
        ).model_dump(exclude={"provider_used"}),
        "assistant_message": ChatMessageOut(
            id=ai_msg.id,
            sender=ai_msg.sender,
            language=ai_msg.language,
            content=ai_msg.content,
            attachments=[],
            provider_used=None,
            created_at=ai_msg.created_at,
        ).model_dump(exclude={"provider_used"}),
    }


TTS_VOICE_MAP = {
    "kn": "kn-IN-SapnaNeural",
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    language: Literal["en", "hi", "kn"] = "en"


@router.post("/tts")
async def synthesize_speech(
    payload: TtsRequest,
    current_user: User = Depends(get_current_user),
):
    """Synthesize natural-accent speech (MP3) for English, Hindi, or Kannada."""
    clean_text = payload.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text is required for speech synthesis.")
    voice = TTS_VOICE_MAP.get(payload.language, "en-IN-NeerjaNeural")
    try:
        communicate = edge_tts.Communicate(clean_text, voice)
        chunks = [
            chunk["data"]
            async for chunk in communicate.stream()
            if chunk.get("type") == "audio" and chunk.get("data")
        ]
        audio_bytes = b"".join(chunks)
    except Exception as exc:
        logger.warning("TTS synthesis failed for voice %s: %s", voice, exc)
        raise HTTPException(status_code=503, detail="Speech synthesis is temporarily unavailable.") from exc

    if not audio_bytes:
        raise HTTPException(status_code=503, detail="Speech synthesis returned empty audio.")
    return Response(content=audio_bytes, media_type="audio/mpeg")


@router.post("/translate")
async def translate_text(
    payload: TtsRequest,
    current_user: User = Depends(get_current_user),
):
    """Faithfully translate a notice explanation into English, Hindi, or Kannada."""
    clean_text = payload.text.strip()
    if not clean_text or payload.language == "en":
        return {"translated_text": clean_text, "language": payload.language}
    target_lang = "Hindi (Devanagari script)" if payload.language == "hi" else "Kannada (Kannada script)"
    system_prompt = (
        f"You are a faithful translator for Indian small merchants. Translate the given bank-notice explanation "
        f"accurately into {target_lang}. Do NOT add new facts, numbers, promises, or legal conclusions. "
        f"Return only the translated plain text."
    )
    try:
        translated, _ = await _call_llm(system_prompt, clean_text)
        return {"translated_text": translated.strip() or clean_text, "language": payload.language}
    except Exception:
        return {"translated_text": clean_text, "language": "en"}
