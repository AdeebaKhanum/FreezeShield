import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.models.models import (
    AdminNote,
    Case,
    CaseTimelineEvent,
    ChatMessage,
    Document,
    EvidenceMatch,
    ExtractedDocumentField,
    Merchant,
    RiskAlert,
    Transaction,
    User,
)
from app.services.ai_service import build_local_notice_explanation
from app.services.matching_service import evaluate_document_against_transaction
from app.services.ocr_service import extract_document_text, extract_structured_fields
from app.services.risk_engine import assess_transaction_risk

settings = get_settings()

SAMPLE_DOCS_DIR = Path(__file__).resolve().parents[3] / "sample_docs"


def _create_pdf(path: Path, lines: list[str], title: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont("Helvetica-Bold", 13)
    c.drawString(45, y, title)
    y -= 24
    c.setFont("Helvetica", 10)
    for line in lines:
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 10)
        c.drawString(45, y, line)
        y -= 16
    c.save()


def _create_notice_png(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (900, 620), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 880, 600], outline=(15, 41, 74), width=3)
    draw.rectangle([20, 20, 880, 75], fill=(15, 41, 74))
    font_title = ImageFont.load_default()
    draw.text((40, 40), "CANARA BANK - LIEN / HOLD NOTICE [FICTIONAL DEMO DATA]", fill=(255, 255, 255), font=font_title)
    y = 100
    for line in lines:
        draw.text((40, y), line, fill=(30, 41, 59), font=font_title)
        y += 28
    img.save(str(path))


def ensure_sample_docs() -> None:
    SAMPLE_DOCS_DIR.mkdir(parents=True, exist_ok=True)

    notice_lines = [
        "*** FICTIONAL DEMO DOCUMENT FOR HACKATHON DEMONSTRATION ONLY ***",
        "Bank Name: Canara Bank",
        "Notice Ref: CNRB/CYBER/2026/9941",
        "Notice Date: 16 Dec 2026",
        "Account No: 409210104821",
        "Account Holder: Meena Stores (Meena Devi)",
        "Transaction ID: PTM-UPI-20261215-8842",
        "Hold Amount: Rs. 5,000.00",
        "Investigating Authority: Bengaluru South Cyber Crime Unit (Ref: CCU-BLR-774)",
        "Reason for Hold: Disputed UPI credit received on 15 Dec 2026 linked to layer-2 complaint.",
        "Required Documents: Sales invoice or bill, KYC (PAN/Aadhaar), bank statement, written explanation.",
        "Contact Instructions: Submit documents at Indiranagar Branch or email nodal.demo@canarabank-example.in",
    ]
    _create_pdf(
        SAMPLE_DOCS_DIR / "DEMO_Bank_Freeze_Notice_Canara.pdf",
        notice_lines,
        "CANARA BANK - TEMPORARY LIEN / HOLD NOTICE (FICTIONAL DEMO)",
    )
    _create_notice_png(SAMPLE_DOCS_DIR / "DEMO_Bank_Freeze_Notice_Image.png", notice_lines)

    invoice_lines = [
        "*** FICTIONAL DEMO SALES INVOICE ***",
        "Merchant Name: Meena Stores",
        "Address: 14th Main, Indiranagar, Bengaluru 560038",
        "Invoice No: INV-4412",
        "Invoice Date: 15 Dec 2026",
        "Customer Name: Rahul Kumar",
        "Payer VPA: rahul.k99@okaxis",
        "Transaction ID: PTM-UPI-20261215-8842",
        "Items: Monthly Grocery Provision Pack + Cooking Oil 15L Tin + Rice 25kg",
        "Total Amount: Rs. 5,000.00",
        "Payment Mode: Paytm UPI QR (Confirmed via Soundbox)",
    ]
    _create_pdf(
        SAMPLE_DOCS_DIR / "DEMO_Sales_Invoice_INV-4412_5000.pdf",
        invoice_lines,
        "TAX INVOICE / CASH MEMO - MEENA STORES (DEMO)",
    )

    purchase_lines = [
        "*** FICTIONAL DEMO WHOLESALE PURCHASE BILL ***",
        "Supplier: Sri Lakshmi Wholesale Distributors, Yeshwanthpur APMC",
        "Merchant Name: Meena Stores",
        "Bill No: WHL-2026-883",
        "Bill Date: 12 Dec 2026",
        "Items: Pulses, Sugar, Tea Powder, Packaged Biscuits (Bulk Stock)",
        "Total Amount: Rs. 18,500.00",
        "Payment Mode: NEFT",
    ]
    _create_pdf(
        SAMPLE_DOCS_DIR / "DEMO_Purchase_Bill_Wholesale_18500.pdf",
        purchase_lines,
        "WHOLESALE PURCHASE BILL (DEMO)",
    )

    soundbox_txt = (
        "*** FICTIONAL DEMO PAYTM SOUNDBOX RECORD ***\n"
        "Merchant Name: Meena Stores\n"
        "Device ID: SBX-DEMO-9012\n"
        "Timestamp: 2026-12-15 16:42:10\n"
        "Date: 15 Dec 2026\n"
        "Transaction ID: PTM-UPI-20261215-8842\n"
        "Payer VPA: rahul.k99@okaxis\n"
        "Amount: Rs. 5,000.00\n"
        "Audio Announcement: 'Paytm par paanch hazaar rupaye prapt hue'\n"
    )
    (SAMPLE_DOCS_DIR / "DEMO_Soundbox_Log_Dec15.txt").write_text(soundbox_txt, encoding="utf-8")


def seed_demo_data(db: Session, force_reset: bool = False) -> None:
    ensure_sample_docs()

    existing = db.query(User).filter(User.email == "meena@meenastores.in").first()
    if existing and not force_reset:
        if not existing.dpdp_consent_at:
            existing.dpdp_consent_at = datetime.now(timezone.utc)
        existing.dpdp_purpose = (
            "Purpose-limited demo consent: use Paytm QR/Soundbox payments and uploaded "
            "notices to prepare and explain a merchant case file. Configured Gemini and/or "
            "Groq providers, including as fallback, may process relevant chat, case, transaction, "
            "and document text."
        )
        db.query(ChatMessage).filter(
            ChatMessage.merchant_id == existing.merchant.id,
            ChatMessage.sender == "assistant",
            ChatMessage.provider_used == "system",
            ChatMessage.content.like("Namaste Meena!%"),
        ).delete(synchronize_session=False)
        for notice in (
            db.query(Document)
            .filter(
                Document.merchant_id == existing.merchant.id,
                Document.doc_type == "freeze_notice",
                Document.stored_filename.startswith("seed_"),
            )
            .all()
        ):
            extracted_fields = {
                field.field_name: field.field_value
                for field in notice.extracted_fields
                if field.field_value
            }
            sufficient_info = len(extracted_fields) >= 3 and len(notice.ocr_text.strip()) >= 40
            local_explanation = build_local_notice_explanation(
                extracted_fields, notice.ocr_text, sufficient_info
            )
            notice.extracted_summary = local_explanation["original_summary"]
            notice.ai_explanation = local_explanation["simple_explanation"]
            notice.next_steps_json = json.dumps(local_explanation["next_steps"], ensure_ascii=False)
        prepared_case = (
            db.query(Case)
            .filter(
                Case.merchant_id == existing.merchant.id,
                Case.case_ref == "FS-CASE-2026-0089",
                Case.ai_summary
                == "Case FS-CASE-2026-0089 prepared with matching invoice and Soundbox confirmation.",
            )
            .first()
        )
        if prepared_case:
            prepared_case.ai_summary = None
        db.commit()
        return

    if force_reset:
        # Clean all tables in reverse dependency order
        for model in (
            AdminNote,
            CaseTimelineEvent,
            ChatMessage,
            EvidenceMatch,
            ExtractedDocumentField,
            Document,
            Case,
            RiskAlert,
            Transaction,
            Merchant,
            User,
        ):
            db.query(model).delete()
        db.commit()
        if settings.upload_path.exists():
            for f in settings.upload_path.iterdir():
                if f.is_file():
                    f.unlink(missing_ok=True)

    # 1. Users
    meena_user = User(
        email="meena@meenastores.in",
        full_name="Meena Devi",
        hashed_password=get_password_hash("Meena@2026"),
        role="merchant",
        preferred_language="en",
        is_active=True,
        dpdp_consent_at=datetime.now(timezone.utc),
        dpdp_purpose=(
            "Purpose-limited demo consent: use Paytm QR/Soundbox payments and uploaded "
            "notices to prepare and explain a merchant case file. Configured Gemini and/or "
            "Groq providers, including as fallback, may process relevant chat, case, transaction, "
            "and document text."
        ),
    )
    admin_user = User(
        email="admin@freezeshield.in",
        full_name="Arjun Rao (Ops Lead)",
        hashed_password=get_password_hash("Admin@2026"),
        role="admin",
        preferred_language="en",
        is_active=True,
    )
    db.add_all([meena_user, admin_user])
    db.flush()

    # 2. Merchant: Meena Stores
    merchant = Merchant(
        user_id=meena_user.id,
        business_name="Meena Stores",
        owner_name="Meena Devi",
        category="Grocery & General Store",
        phone="+91 98450 11223",
        email="meena@meenastores.in",
        address="No. 42, 14th Main Road, Indiranagar",
        city="Bengaluru",
        state="Karnataka",
        gstin="29ABCDE1234F1Z5",
        masked_bank_account="XXXXXXXX4821",
        bank_name="Canara Bank",
        upi_id="meenastores@paytm",
        avg_ticket_size=450.0,
        daily_avg_txns=48,
    )
    db.add(merchant)
    db.flush()

    # 3. Simulated Paytm-style Transactions
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    txn_specs = [
        ("PTM-UPI-20261218-1012", now - timedelta(hours=2), 240.0, "anita.s@ybl", "Anita Sharma", "UPI QR", "Completed", False, 0, False, 1),
        ("PTM-UPI-20261218-1008", now - timedelta(hours=4), 580.0, "karthik.r@okicici", "Karthik R", "Paytm Soundbox", "Completed", False, 0, False, 2),
        ("PTM-UPI-20261217-9931", now - timedelta(days=1, hours=3), 315.0, "priya.nair@oksbi", "Priya Nair", "UPI QR", "Completed", False, 0, False, 1),
        ("PTM-UPI-20261217-9904", now - timedelta(days=1, hours=7), 1250.0, "suresh.b@paytm", "Suresh Babu", "Paytm Soundbox", "Completed", False, 0, False, 1),
        ("PTM-UPI-20261216-9410", now - timedelta(days=2, hours=1), 2850.0, "vikram.t88@okhdfc", "Vikram T", "UPI Intent", "Completed", True, 1, False, 3),
        ("PTM-UPI-20261216-9388", now - timedelta(days=2, hours=6), 190.0, "lakshmi.m@ybl", "Lakshmi M", "UPI QR", "Completed", False, 0, False, 1),
        # Key flagged transaction for active freeze case (15 Dec)
        ("PTM-UPI-20261215-8842", datetime(2026, 12, 15, 16, 42, tzinfo=timezone.utc), 5000.0, "rahul.k99@okaxis", "Rahul Kumar", "Paytm Soundbox", "Held", True, 2, True, 4),
        ("PTM-UPI-20261215-8810", datetime(2026, 12, 15, 11, 15, tzinfo=timezone.utc), 420.0, "deepa.k@oksbi", "Deepa K", "UPI QR", "Completed", False, 0, False, 1),
        ("PTM-UPI-20261214-8301", now - timedelta(days=4, hours=5), 675.0, "manoj.v@paytm", "Manoj V", "Paytm Soundbox", "Completed", False, 0, False, 1),
        ("PTM-UPI-20261213-7912", now - timedelta(days=5, hours=2), 340.0, "sneha.p@ybl", "Sneha P", "UPI QR", "Completed", False, 0, False, 1),
        # Earlier resolved review transaction
        ("PTM-UPI-20261210-6501", now - timedelta(days=8, hours=4), 3200.0, "arun.g@okicici", "Arun G", "UPI QR", "Completed", True, 0, False, 2),
        ("PTM-UPI-20261209-6102", now - timedelta(days=9, hours=3), 510.0, "divya.r@oksbi", "Divya R", "Paytm Soundbox", "Completed", False, 0, False, 1),
    ]

    created_txns: dict[str, Transaction] = {}
    for ref, ts, amt, pid, pname, method, status_val, first_time, refunds, cashback, vel in txn_specs:
        risk = assess_transaction_risk(
            amount=amt,
            avg_ticket_size=merchant.avg_ticket_size,
            is_first_time_payer=first_time,
            refund_count_30d=refunds,
            cashback_request_flag=cashback,
            txns_in_last_hour=vel,
            timestamp=ts,
        )
        t = Transaction(
            merchant_id=merchant.id,
            txn_ref=ref,
            timestamp=ts,
            amount=amt,
            payer_id=pid,
            payer_name=pname,
            payment_method=method,
            status=status_val,
            is_first_time_payer=first_time,
            refund_count_30d=refunds,
            cashback_request_flag=cashback,
            txns_in_last_hour=vel,
            risk_score=risk.score,
            risk_level=risk.risk_level,
            risk_explanation=risk.explanation,
            is_simulated=True,
        )
        db.add(t)
        db.flush()
        created_txns[ref] = t

        if risk.risk_level in ("Needs Review", "High Risk"):
            alert = RiskAlert(
                merchant_id=merchant.id,
                transaction_id=t.id,
                severity="high" if risk.risk_level == "High Risk" else "medium",
                title=f"{risk.risk_level}: {ref} (₹{amt:,.0f})",
                description=risk.explanation,
                factors_json=json.dumps(
                    [{"factor": f.factor, "points": f.points, "detail": f.detail} for f in risk.factors]
                ),
                acknowledged=(ref == "PTM-UPI-20261210-6501"),
            )
            db.add(alert)

    # 4. Cases
    flagged_txn = created_txns["PTM-UPI-20261215-8842"]
    active_case = Case(
        case_ref="FS-CASE-2026-0104",
        merchant_id=merchant.id,
        transaction_id=flagged_txn.id,
        title="Canara Bank Lien Hold — ₹5,000 UPI Payment (15 Dec)",
        status="Evidence Collection",
        internal_review_status="In Review",
        freeze_amount=5000.0,
        bank_name="Canara Bank",
        notice_ref="CNRB/CYBER/2026/9941",
        authority_name="Bengaluru South Cyber Crime Unit (Demo)",
        merchant_explanation=(
            "Customer Rahul Kumar purchased monthly grocery provisions, a 15L cooking oil tin, "
            "and a 25kg rice bag at Meena Stores on 15 Dec 2026 and paid ₹5,000 via Paytm QR."
        ),
        missing_info_json=json.dumps(
            ["Merchant KYC (PAN/Aadhaar copy)", "Bank statement snippet showing credit"]
        ),
        is_simulated_submission=True,
    )
    resolved_txn = created_txns["PTM-UPI-20261210-6501"]
    prepared_case = Case(
        case_ref="FS-CASE-2026-0089",
        merchant_id=merchant.id,
        transaction_id=resolved_txn.id,
        title="Bulk Order Verification — ₹3,200 UPI Payment (10 Dec)",
        status="Case File Ready",
        internal_review_status="Prepared & Verified",
        freeze_amount=3200.0,
        bank_name="Canara Bank",
        notice_ref="CNRB/VER/2026/8812",
        authority_name="Bank Branch Compliance Desk (Demo)",
        merchant_explanation="Regular neighborhood catering order paid at counter.",
        ai_summary=None,
        case_file_approved=True,
        approved_at=now - timedelta(days=5),
        is_simulated_submission=True,
    )
    db.add_all([active_case, prepared_case])
    db.flush()

    # 5. Seed Sample Documents into uploads/ and DB
    def ingest_sample(src_name: str, doc_type: str, case_obj: Case | None):
        src = SAMPLE_DOCS_DIR / src_name
        stored_name = f"seed_{src_name}"
        dest = settings.upload_path / stored_name
        shutil.copy2(src, dest)
        mime = "application/pdf" if src_name.endswith(".pdf") else ("text/plain" if src_name.endswith(".txt") else "image/png")
        text, eng, source_lines = extract_document_text(dest, mime)
        extracted = extract_structured_fields(text, doc_type, source_lines)
        local_notice = (
            build_local_notice_explanation(
                extracted.fields,
                text,
                len([value for value in extracted.fields.values() if value]) >= 3 and len(text.strip()) >= 40,
            )
            if doc_type == "freeze_notice"
            else None
        )
        doc_rec = Document(
            merchant_id=merchant.id,
            case_id=case_obj.id if case_obj else None,
            doc_type=doc_type,
            original_filename=src_name,
            stored_filename=stored_name,
            mime_type=mime,
            file_size_bytes=dest.stat().st_size,
            ocr_text=text,
            ocr_engine=eng,
            extracted_summary=(
                local_notice["original_summary"]
                if local_notice
                else f"Extracted fields from {src_name}"
            ),
            ai_explanation=local_notice["simple_explanation"] if local_notice else None,
            next_steps_json=(
                json.dumps(local_notice["next_steps"], ensure_ascii=False)
                if local_notice
                else "[]"
            ),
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

        if doc_type != "freeze_notice":
            m_status, m_score, m_exp, m_details = evaluate_document_against_transaction(
                extracted.fields, text, flagged_txn, merchant.business_name
            )
            db.add(
                EvidenceMatch(
                    document_id=doc_rec.id,
                    transaction_id=flagged_txn.id,
                    case_id=active_case.id,
                    match_status=m_status,
                    match_score=m_score,
                    explanation=m_exp,
                    comparison_details_json=json.dumps(m_details),
                    merchant_confirmed="pending",
                )
            )

    ingest_sample("DEMO_Bank_Freeze_Notice_Canara.pdf", "freeze_notice", active_case)
    ingest_sample("DEMO_Sales_Invoice_INV-4412_5000.pdf", "sales_invoice", active_case)
    ingest_sample("DEMO_Purchase_Bill_Wholesale_18500.pdf", "purchase_bill", active_case)

    # 6. Case Timeline Events
    db.add_all(
        [
            CaseTimelineEvent(
                case_id=active_case.id,
                actor_role="system",
                actor_name="Freeze Shield Risk Engine",
                event_type="risk_flagged",
                title="High-Risk Transaction Flagged",
                description="PTM-UPI-20261215-8842 (₹5,000) flagged for review due to 11.1x ticket size, first-time payer, and cashback flag.",
                is_simulated=True,
                created_at=now - timedelta(days=2, hours=5),
            ),
            CaseTimelineEvent(
                case_id=active_case.id,
                actor_role="merchant",
                actor_name="Meena Devi",
                event_type="notice_uploaded",
                title="Bank Freeze Notice Uploaded & Analysed",
                description="Uploaded DEMO_Bank_Freeze_Notice_Canara.pdf (Notice Ref: CNRB/CYBER/2026/9941). OCR extracted ₹5,000 hold.",
                is_simulated=False,
                created_at=now - timedelta(days=1, hours=8),
            ),
            CaseTimelineEvent(
                case_id=active_case.id,
                actor_role="merchant",
                actor_name="Meena Devi",
                event_type="evidence_matched",
                title="Sales Invoice Matched (INV-4412)",
                description="Uploaded DEMO_Sales_Invoice_INV-4412_5000.pdf — Matched on amount (₹5,000), date (15 Dec), and TXN ref.",
                is_simulated=False,
                created_at=now - timedelta(hours=12),
            ),
        ]
    )

    # 7. Admin Note
    db.add(
        AdminNote(
            case_id=active_case.id,
            admin_user_id=admin_user.id,
            admin_name=admin_user.full_name,
            note_type="missing_evidence",
            content="Sales invoice INV-4412 aligns well. Remind merchant to attach KYC copy before branch visit.",
        )
    )

    db.commit()
