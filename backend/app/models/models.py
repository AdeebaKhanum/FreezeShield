from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="merchant")  # merchant | admin
    preferred_language = Column(String(10), nullable=False, default="en")
    is_active = Column(Boolean, default=True, nullable=False)
    dpdp_consent_at = Column(DateTime(timezone=True), nullable=True)
    dpdp_purpose = Column(Text, nullable=True)
    voice_consent_at = Column(DateTime(timezone=True), nullable=True)
    voice_consent_purpose = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    merchant = relationship("Merchant", back_populates="user", uselist=False)


class Merchant(Base):
    __tablename__ = "merchants"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    business_name = Column(String(255), nullable=False)
    owner_name = Column(String(255), nullable=False)
    category = Column(String(120), nullable=False, default="Grocery & General Store")
    phone = Column(String(30), nullable=False)
    email = Column(String(255), nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String(100), nullable=False, default="Bengaluru")
    state = Column(String(100), nullable=False, default="Karnataka")
    gstin = Column(String(30), nullable=True)
    masked_bank_account = Column(String(50), nullable=False)
    bank_name = Column(String(150), nullable=False)
    upi_id = Column(String(150), nullable=False)
    avg_ticket_size = Column(Float, default=450.0, nullable=False)
    daily_avg_txns = Column(Integer, default=45, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="merchant")
    transactions = relationship("Transaction", back_populates="merchant", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="merchant", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="merchant", cascade="all, delete-orphan")
    alerts = relationship("RiskAlert", back_populates="merchant", cascade="all, delete-orphan")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, ForeignKey("merchants.id"), index=True, nullable=False)
    txn_ref = Column(String(100), unique=True, index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), index=True, nullable=False)
    amount = Column(Float, nullable=False)
    payer_id = Column(String(150), nullable=False)
    payer_name = Column(String(150), nullable=True)
    payment_method = Column(String(80), nullable=False, default="UPI QR")
    status = Column(String(50), nullable=False, default="Completed")
    is_first_time_payer = Column(Boolean, default=False, nullable=False)
    refund_count_30d = Column(Integer, default=0, nullable=False)
    cashback_request_flag = Column(Boolean, default=False, nullable=False)
    txns_in_last_hour = Column(Integer, default=1, nullable=False)
    risk_score = Column(Integer, default=0, nullable=False)
    risk_level = Column(String(40), nullable=False, default="Low Risk")
    risk_explanation = Column(Text, nullable=False, default="")
    is_simulated = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    merchant = relationship("Merchant", back_populates="transactions")
    alerts = relationship("RiskAlert", back_populates="transaction", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="transaction")
    evidence_matches = relationship("EvidenceMatch", back_populates="transaction", cascade="all, delete-orphan")


class RiskAlert(Base):
    __tablename__ = "risk_alerts"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, ForeignKey("merchants.id"), index=True, nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), index=True, nullable=False)
    severity = Column(String(30), nullable=False, default="medium")  # low | medium | high
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    factors_json = Column(Text, nullable=False, default="[]")
    acknowledged = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    merchant = relationship("Merchant", back_populates="alerts")
    transaction = relationship("Transaction", back_populates="alerts")


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_ref = Column(String(80), unique=True, index=True, nullable=False)
    merchant_id = Column(Integer, ForeignKey("merchants.id"), index=True, nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    title = Column(String(255), nullable=False)
    status = Column(String(80), nullable=False, default="New")
    internal_review_status = Column(String(80), nullable=False, default="Pending Triage")
    freeze_amount = Column(Float, nullable=True)
    bank_name = Column(String(150), nullable=True)
    notice_ref = Column(String(120), nullable=True)
    authority_name = Column(String(200), nullable=True)
    merchant_explanation = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    suggested_response_draft = Column(Text, nullable=True)
    missing_info_json = Column(Text, nullable=False, default="[]")
    case_file_approved = Column(Boolean, default=False, nullable=False)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    is_simulated_submission = Column(Boolean, default=True, nullable=False)
    partner_bank = Column(String(150), nullable=True)
    bank_submission_status = Column(String(120), nullable=True)
    bank_submission_at = Column(DateTime(timezone=True), nullable=True)
    licensed_route = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    merchant = relationship("Merchant", back_populates="cases")
    transaction = relationship("Transaction", back_populates="cases")
    documents = relationship("Document", back_populates="case")
    evidence_matches = relationship("EvidenceMatch", back_populates="case")
    timeline_events = relationship(
        "CaseTimelineEvent",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseTimelineEvent.created_at.asc()",
    )
    admin_notes = relationship(
        "AdminNote",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="AdminNote.created_at.desc()",
    )


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, ForeignKey("merchants.id"), index=True, nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id"), index=True, nullable=True)
    doc_type = Column(String(60), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    mime_type = Column(String(120), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    ocr_text = Column(Text, nullable=False, default="")
    ocr_engine = Column(String(60), nullable=False, default="none")
    extracted_summary = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    next_steps_json = Column(Text, nullable=False, default="[]")
    uploaded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    merchant = relationship("Merchant", back_populates="documents")
    case = relationship("Case", back_populates="documents")
    extracted_fields = relationship(
        "ExtractedDocumentField", back_populates="document", cascade="all, delete-orphan"
    )
    evidence_matches = relationship(
        "EvidenceMatch", back_populates="document", cascade="all, delete-orphan"
    )


class ExtractedDocumentField(Base):
    __tablename__ = "extracted_document_fields"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), index=True, nullable=False)
    field_name = Column(String(100), nullable=False)
    field_value = Column(Text, nullable=True)
    confidence = Column(Float, default=0.85, nullable=False)
    is_masked = Column(Boolean, default=False, nullable=False)
    edited_by_merchant = Column(Boolean, default=False, nullable=False)

    document = relationship("Document", back_populates="extracted_fields")


class EvidenceMatch(Base):
    __tablename__ = "evidence_matches"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), index=True, nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), index=True, nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id"), index=True, nullable=True)
    match_status = Column(String(60), nullable=False, default="Requires manual verification")
    match_score = Column(Integer, default=0, nullable=False)
    explanation = Column(Text, nullable=False)
    comparison_details_json = Column(Text, nullable=False, default="{}")
    merchant_confirmed = Column(String(30), nullable=False, default="pending")  # pending | confirmed | rejected
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    document = relationship("Document", back_populates="evidence_matches")
    transaction = relationship("Transaction", back_populates="evidence_matches")
    case = relationship("Case", back_populates="evidence_matches")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, ForeignKey("merchants.id"), index=True, nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=True)
    sender = Column(String(20), nullable=False)  # user | assistant
    language = Column(String(10), nullable=False, default="en")
    content = Column(Text, nullable=False)
    attachments_json = Column(Text, nullable=False, default="[]")
    provider_used = Column(String(40), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CaseTimelineEvent(Base):
    __tablename__ = "case_timeline_events"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), index=True, nullable=False)
    actor_role = Column(String(40), nullable=False)
    actor_name = Column(String(120), nullable=False)
    event_type = Column(String(80), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    case = relationship("Case", back_populates="timeline_events")


class AdminNote(Base):
    __tablename__ = "admin_notes"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), index=True, nullable=False)
    admin_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    admin_name = Column(String(120), nullable=False)
    note_type = Column(String(40), nullable=False, default="note")  # note | missing_evidence | status_change
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    case = relationship("Case", back_populates="admin_notes")
