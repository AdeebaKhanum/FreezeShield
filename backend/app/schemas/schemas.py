from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2)
    business_name: str = Field(..., min_length=2)
    category: str = "Grocery & General Store"
    phone: str = Field(..., min_length=6)
    address: str = "Shop No. 1, Main Road"
    city: str = "Bengaluru"
    state: str = "Karnataka"
    gstin: Optional[str] = None
    bank_name: str = Field(..., min_length=2)
    account_number: str = Field(..., min_length=4)
    upi_id: Optional[str] = None
    avg_ticket_size: float = Field(default=500.0, gt=0)
    daily_avg_txns: int = Field(default=25, ge=1)


class MerchantOut(BaseModel):
    id: int
    business_name: str
    owner_name: str
    category: str
    phone: str
    email: str
    address: str
    city: str
    state: str
    gstin: Optional[str] = None
    masked_bank_account: str
    bank_name: str
    upi_id: str
    avg_ticket_size: float
    daily_avg_txns: int

    class Config:
        from_attributes = True


class TransactionOut(BaseModel):
    id: int
    txn_ref: str
    timestamp: datetime
    amount: float
    payer_id: str
    payer_name: Optional[str] = None
    payment_method: str
    status: str
    is_first_time_payer: bool
    refund_count_30d: int
    cashback_request_flag: bool
    txns_in_last_hour: int
    risk_score: int
    risk_level: str
    risk_explanation: str
    is_simulated: bool

    class Config:
        from_attributes = True


class RiskAlertOut(BaseModel):
    id: int
    transaction_id: int
    severity: str
    title: str
    description: str
    factors: List[Dict[str, Any]] = []
    acknowledged: bool
    created_at: datetime


class ExtractedFieldOut(BaseModel):
    id: int
    field_name: str
    field_value: Optional[str] = None
    confidence: float
    is_masked: bool
    edited_by_merchant: bool

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: int
    case_id: Optional[int] = None
    doc_type: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    ocr_text: str
    ocr_engine: str
    extracted_summary: Optional[str] = None
    ai_explanation: Optional[str] = None
    next_steps: List[str] = []
    uploaded_at: datetime
    extracted_fields: List[ExtractedFieldOut] = []


class FieldUpdateItem(BaseModel):
    field_name: str
    field_value: Optional[str] = None


class EvidenceMatchOut(BaseModel):
    id: int
    document_id: int
    document_name: str
    doc_type: str
    transaction_id: int
    txn_ref: str
    txn_amount: float
    case_id: Optional[int] = None
    match_status: str
    match_score: int
    explanation: str
    comparison_details: Dict[str, Any] = {}
    merchant_confirmed: str
    updated_at: datetime


class MatchConfirmRequest(BaseModel):
    decision: str = Field(..., pattern="^(confirmed|rejected|pending)$")


class CaseTimelineOut(BaseModel):
    id: int
    actor_role: str
    actor_name: str
    event_type: str
    title: str
    description: str
    is_simulated: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AdminNoteOut(BaseModel):
    id: int
    admin_name: str
    note_type: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class CaseCreateRequest(BaseModel):
    transaction_id: Optional[int] = None
    title: str
    freeze_amount: Optional[float] = None
    bank_name: Optional[str] = None
    notice_ref: Optional[str] = None
    authority_name: Optional[str] = None
    merchant_explanation: Optional[str] = None


class CaseUpdateRequest(BaseModel):
    status: Optional[str] = None
    merchant_explanation: Optional[str] = None
    bank_name: Optional[str] = None
    notice_ref: Optional[str] = None
    authority_name: Optional[str] = None
    freeze_amount: Optional[float] = None
    ai_summary: Optional[str] = None
    suggested_response_draft: Optional[str] = None
    case_file_approved: Optional[bool] = None


class AdminCaseUpdateRequest(BaseModel):
    internal_review_status: Optional[str] = None
    status: Optional[str] = None
    note_type: Optional[str] = "note"
    note_content: Optional[str] = None


class ConsentRequest(BaseModel):
    accepted: bool = True
    purpose: str = (
        "Use my Paytm QR/Soundbox payments and uploaded bank notices to explain the freeze "
        "and prepare a case file. Configured Gemini and/or Groq providers, including as fallback, "
        "may process my chat, relevant case and transaction records, and uploaded document text. "
        "Do not use this data for unrelated marketing."
    )


class VoiceConsentRequest(BaseModel):
    accepted: bool = True
    purpose: str = (
        "Use microphone audio with the browser speech-recognition service to transcribe a merchant's "
        "voice question for the Freeze Shield case conversation. Store the transcript, not raw audio."
    )


class BankSubmitRequest(BaseModel):
    partner_route: str = "paytm_merchant_support_to_settlement_bank"


class ChatSendRequest(BaseModel):
    message: str
    language: str = Field("en", pattern="^(en|hi|kn)$")
    case_id: Optional[int] = None
    attachments: List[str] = []


class ChatMessageOut(BaseModel):
    id: int
    sender: str
    language: str
    content: str
    attachments: List[str] = []
    provider_used: Optional[str] = None
    created_at: datetime
