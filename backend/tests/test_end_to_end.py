from pathlib import Path
import asyncio
import json as json_module
from datetime import datetime
from types import SimpleNamespace
from fastapi.testclient import TestClient
import pytest
import fitz

from app.main import app
from app.routers import assistant as assistant_router
from app.routers import cases as cases_router
from app.services import ai_service
from app.services.matching_service import evaluate_document_against_transaction
from app.services.pdf_service import build_case_file_pdf


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_rbac(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["ai_is_core"] is True
    assert r.json()["production_ai_configured"] == r.json()["ai_provider_ready"]

    merchant_headers = _login(client, "meena@meenastores.in", "Meena@2026")
    # Merchant must be blocked from admin endpoints
    r_adm = client.get("/api/admin/overview", headers=merchant_headers)
    assert r_adm.status_code == 403


def test_notice_ai_fields_require_verbatim_source_evidence(monkeypatch):
    source = (
        "Bank Name: Canara Bank\n"
        "Notice Ref. CNRB/C YBER/2026/9941\n"
        "Transaction ID: PTM-UPI-2026 1215-8842"
    )
    response = {
        "original_summary": "Notice text summary.",
        "simple_explanation": "Review the notice details.",
        "next_steps": ["Check the original notice."],
        "fields": {
            "notice_ref": "CNRB/CYBER/2026/9941",
            "transaction_ref": "PTM-UPI-20269999-0000",
        },
        "evidence": {
            "notice_ref": "Notice Ref. CNRB/C YBER/2026/9941",
            "transaction_ref": "Transaction ID: PTM-UPI-2026 1215-8842",
        },
    }

    async def verified_provider(*args, **kwargs):
        return json_module.dumps(response), "test-provider"

    monkeypatch.setattr(ai_service, "_call_llm", verified_provider)
    result = asyncio.run(
        ai_service.explain_freeze_notice(
            source,
            {"notice_ref": None, "transaction_ref": "PTM-UPI-20261215-8842"},
        )
    )

    assert result["verified_fields"] == {"notice_ref": "CNRB/CYBER/2026/9941"}
    assert result["explanation_mode"] == "ai-assisted"


def test_bank_case_pdf_excludes_risk_scores_and_supports_rupee_amounts():
    pdf_bytes = build_case_file_pdf(
        {
            "case_ref": "FS-TEST-1",
            "status": "Evidence Collection",
            "merchant": {"business_name": "Meena Stores"},
            "transaction": {
                "txn_ref": "PTM-UPI-20261215-8842",
                "amount": 5000,
                "risk_level": "High Risk",
                "risk_score": 93,
                "risk_explanation": "Suspicious Cash-Back",
            },
            "freeze_notice": {"amount_involved": "₹5,000.00"},
            "ai_summary": "The invoice is for ₹5,000.",
        }
    )
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        pdf_text = "\n".join(page.get_text() for page in document)

    assert "High Risk" not in pdf_text
    assert "93/100" not in pdf_text
    assert "Suspicious Cash-Back" not in pdf_text
    assert "INR 5,000.00" in pdf_text
    assert "■" not in pdf_text


def test_case_missing_information_is_not_repeated_in_checklist():
    checklist = [
        {"key": "kyc_copy", "label": "Merchant KYC (PAN / Aadhaar)", "collected": False},
        {"key": "bank_statement", "label": "Bank Statement Snippet", "collected": False},
    ]

    missing = cases_router._missing_info_not_covered_by_checklist(
        [
            "Merchant KYC (PAN/Aadhaar copy)",
            "Bank statement snippet showing credit",
            "Confirm the notice reference",
            "Confirm the notice reference",
        ],
        checklist,
    )

    assert missing == ["Confirm the notice reference"]


def test_case_study_discloses_unvalidated_market_assumptions(client: TestClient):
    pitch = client.get("/api/pitch")
    assert pitch.status_code == 200
    data = pitch.json()
    market = data["size_of_prize"]
    som = market["som_five_year"]

    assert market["tam_reference"]["merchant_count"] == 16_400_000
    assert market["sam"]["merchant_range"] == [1_640_000, 4_920_000]
    assert market["sam"]["base_merchant_count"] == 3_280_000
    assert som["paid_account_range"] == [5_000, 30_000]
    assert som["base_reached_merchants"] * som["base_paid_conversion"] == som["base_paid_accounts"]
    assert som["base_paid_accounts"] == 20_000
    assert "opt-in channel scenario" in som["reached_merchants_rationale"]
    assert "not an industry benchmark" in som["paid_conversion_rationale"]
    assert market["business_case"]["base_som_annual_gross_run_rate_inr"] == 11_760_000
    assert "If 30 affected merchants cannot be recruited" in data["pilot"]["plan_b"]
    assert "not merchant outcomes" in data["pilot"]["plan_b"]
    capture = market["market_capture_12_24_month"]
    month_12, month_24 = capture["horizons"]
    assert capture["sam_denominator"] == market["sam"]["base_merchant_count"] == 3_280_000
    assert month_12["reached_merchants_range"] == [2_500, 5_000]
    assert month_12["base_reached_merchants"] == 2_500
    assert month_12["target_paid_accounts"] == 500
    assert month_24["reached_merchants_range"] == [7_500, 15_000]
    assert month_24["base_reached_merchants"] == 7_500
    assert month_24["target_paid_accounts"] == 1_500
    assert month_12["target_paid_share_of_sam"] == pytest.approx(500 / 3_280_000)
    assert month_24["target_paid_share_of_sam"] == pytest.approx(1_500 / 3_280_000)

    financial = data["financial_model"]
    assert len(financial["assumption_rationale"]) >= 5
    assert financial["build_cost_subtotal_inr"] == 1_780_000
    assert financial["build_contingency_inr"] == 356_000
    assert financial["initial_build_investment_inr"] == 2_136_000
    assert len(financial["annual_rows"]) == 5
    assert month_12["target_paid_accounts"] == financial["annual_rows"][0]["end_paid"]
    assert month_24["target_paid_accounts"] == financial["annual_rows"][1]["end_paid"]
    for row in financial["annual_rows"]:
        assert row["revenue_inr"] == row["avg_paid"] * 49 * 12
        assert row["operating_result_inr"] == row["revenue_inr"] - row["operating_cost_inr"]
    assert financial["operating_break_even_average_paid_users"] == 21_265
    assert financial["annual_rows"][-1]["operating_result_inr"] < 0
    high_case = next(row for row in financial["year_five_sensitivity"] if row["scenario"] == "High")
    assert high_case["operating_result_inr"] == 430_000
    assert len(data["target_segments"]) == 3
    assert len(data["five_year_roadmap"]) == 5
    assert "authorised banks" in data["bfsi_ecosystem_principle"]
    assert all(
        any(product in stage["focus"].lower() for product in ("payments", "payment"))
        for stage in data["five_year_roadmap"][:3]
    )
    assert "RBI-regulated lender" in data["five_year_roadmap"][3]["focus"]
    assert "insurance" in data["five_year_roadmap"][4]["focus"]
    assert "savings" in data["five_year_roadmap"][4]["focus"]
    assert "No cloud account" in data["technical_architecture"]["production_reference"]

    assert data["pilot"]["duration_days"] == 45
    assert data["pilot"]["participants"] == 30
    assert data["pilot"]["primary_metric"]["kill_or_redesign"].startswith("Below 70%")
    assert data["team"]["name"] == "Lexical Coders"
    assert "without guessing why the bank acted" in data["positioning"]
    assert data["signature_mechanic"]["name"] == "The Proof-to-Reply Map"
    assert len(data["signature_mechanic"]["steps"]) == 4
    assert "unknown" in data["signature_mechanic"]["promise"]
    assert "require a configured" in data["ai_is_core"]["prototype_boundary"]


def test_case_officer_uses_nonjudgmental_language_and_offers_human_escalation():
    prompt = ai_service._case_officer_system_prompt("en", None)
    assert "non-judgmental language" in prompt
    assert "Do not use the user's distress to promote" in prompt
    assert "Offer a human reviewer" in prompt
    assert "raw JSON" in prompt
    assert "clear, idiomatic English" in prompt
    assert "cannot unfreeze accounts, submit bank complaints" in prompt
    assert "do not connect to a bank or live payment network" in prompt


def test_case_officer_rejects_unverified_bank_outcomes_and_cleans_markdown():
    with pytest.raises(ai_service.AIProviderUnavailable):
        ai_service._validate_case_officer_response(
            "Until you submit the documents, the hold will stay."
        )
    assert ai_service.is_safe_case_officer_response(ai_service._hold_release_guidance("en"))

    answer = ai_service._validate_case_officer_response(
        "### What we know\n\n**The bank notice** names one case.\n\n---\n\n- Check the original notice."
    )
    assert "###" not in answer
    assert "**" not in answer
    assert "---" not in answer
    assert "• Check the original notice." in answer


def _matching_transaction():
    return SimpleNamespace(
        txn_ref="PTM-UPI-20261215-8842",
        amount=5000.0,
        timestamp=datetime(2026, 12, 15, 11, 30),
        payer_id="customer@upi",
        payer_name="A Customer",
    )


def test_evidence_amount_conflict_never_becomes_a_matched_record():
    status, _, explanation, checks = evaluate_document_against_transaction(
        {
            "transaction_ref": "PTM-UPI-20261215-8842",
            "amount": "₹5,200",
            "date": "2026-12-15",
        },
        "",
        _matching_transaction(),
        "Meena Stores",
    )

    assert status == "Requires manual verification"
    assert checks["amount"] == {
        "matched": False,
        "state": "conflict",
        "doc": 5200.0,
        "txn": 5000.0,
    }
    assert "Amount differs" in explanation
    assert "not a probability" in explanation


def test_evidence_matching_requires_exact_reference_and_amount_alignment():
    transaction = _matching_transaction()
    status, _, _, checks = evaluate_document_against_transaction(
        {"transaction_ref": "8842", "amount": "5000", "date": "2026-12-15"},
        "Payment received for PTM-UPI-20261215-8842",
        transaction,
        "Meena Stores",
    )
    assert status == "Requires manual verification"
    assert checks["transaction_ref"]["state"] == "conflict"

    status, _, _, checks = evaluate_document_against_transaction(
        {
            "transaction_ref": transaction.txn_ref,
            "amount": "5000",
            "date": "2026-12-15",
        },
        "",
        transaction,
        "Meena Stores",
    )
    assert status == "Matched"
    assert checks["transaction_ref"]["state"] == "matched"
    assert checks["amount"]["state"] == "matched"


@pytest.mark.parametrize(
    ("language", "message", "expected_phrase"),
    [
        ("en", "What do I do with the frozen account? How do I get it unfrozen?", "cannot unfreeze"),
        ("hi", "मेरा बैंक खाता फ्रीज है, मैं क्या करूं?", "अनफ्रीज़ नहीं कर सकता"),
        ("kn", "ನನ್ನ ಬ್ಯಾಂಕ್ ಖಾತೆ ಫ್ರೀಜ್ ಆಗಿದೆ, ಏನು ಮಾಡಬೇಕು?", "ಅನ್‌ಫ್ರೀಜ್ ಮಾಡಲು ಸಾಧ್ಯವಿಲ್ಲ"),
    ],
)
def test_account_release_questions_use_safe_guidance_without_model(
    monkeypatch, language, message, expected_phrase
):
    async def provider_must_not_be_called(*args, **kwargs):
        raise AssertionError("Account-release guidance must not use a free-form model answer.")

    monkeypatch.setattr(ai_service, "_call_case_officer_provider", provider_must_not_be_called)
    reply, provider = asyncio.run(
        ai_service.generate_assistant_reply(
            message,
            language,
            {},
            db=object(),
            merchant=object(),
        )
    )

    assert provider == "safe-guidance"
    assert expected_phrase in reply
    assert "delivery receipt" not in reply.lower()
    assert "compliance desk" not in reply.lower()


def test_production_ai_fails_closed_when_provider_is_unavailable(monkeypatch):
    monkeypatch.setattr(ai_service.settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "")

    with pytest.raises(ai_service.AIProviderUnavailable):
        asyncio.run(ai_service._call_llm("system", "user"))


def test_groq_first_provider_order_falls_back_to_gemini(monkeypatch):
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-gemini-key")
    attempted_text_providers = []

    async def call_text_provider(provider, system_prompt, user_prompt):
        attempted_text_providers.append(provider)
        if provider == "groq":
            raise ai_service.AIProviderUnavailable("Groq is unavailable.")
        return "Grounded test response.", "gemini:test-model"

    monkeypatch.setattr(ai_service, "_call_llm_provider", call_text_provider)
    text, text_provider = asyncio.run(ai_service._call_llm("system", "user"))
    assert text == "Grounded test response."
    assert text_provider == "gemini:test-model"
    assert attempted_text_providers == ["groq", "gemini"]

    attempted_case_providers = []

    async def groq_case(*args, **kwargs):
        attempted_case_providers.append("groq")
        raise ai_service.AIProviderUnavailable("Groq is unavailable.")

    async def gemini_case(*args, **kwargs):
        attempted_case_providers.append("gemini")
        return "Grounded case response.", "gemini:test-model"

    monkeypatch.setattr(ai_service, "_call_groq_case_officer", groq_case)
    monkeypatch.setattr(ai_service, "_call_gemini_case_officer", gemini_case)
    reply, case_provider = asyncio.run(
        ai_service._call_case_officer_provider("system", [], None, None, None)
    )
    assert reply == "Grounded case response."
    assert case_provider == "gemini:test-model"
    assert attempted_case_providers == ["groq", "gemini"]


def test_case_officer_retries_when_provider_returns_raw_json(monkeypatch):
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-gemini-key")
    attempted = []

    async def groq_case(*args, **kwargs):
        attempted.append("groq")
        return '{"case_id": 1, "match_status": "Matched"}', "groq:test-model"

    async def gemini_case(*args, **kwargs):
        attempted.append("gemini")
        return "The uploaded invoice lists ₹5,000. I cannot verify its authenticity.", "gemini:test-model"

    monkeypatch.setattr(ai_service, "_call_groq_case_officer", groq_case)
    monkeypatch.setattr(ai_service, "_call_gemini_case_officer", gemini_case)
    reply, provider = asyncio.run(
        ai_service._call_case_officer_provider("system", [], None, None, None)
    )

    assert reply.startswith("The uploaded invoice")
    assert "case_id" not in reply
    assert provider == "gemini:test-model"
    assert attempted == ["groq", "gemini"]


def test_case_officer_reports_safe_provider_failure_guidance(monkeypatch):
    import httpx

    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-gemini-key")

    def http_status_error(status_code):
        response = httpx.Response(
            status_code,
            request=httpx.Request("POST", "https://provider.invalid"),
        )
        return httpx.HTTPStatusError(
            "provider request failed",
            request=response.request,
            response=response,
        )

    async def groq_case(*args, **kwargs):
        raise ai_service.AIProviderUnavailable(
            ai_service._provider_http_error("Groq", http_status_error(401))
        )

    async def gemini_case(*args, **kwargs):
        raise ai_service.AIProviderUnavailable(
            ai_service._provider_http_error("Gemini", http_status_error(400))
        )

    monkeypatch.setattr(ai_service, "_call_groq_case_officer", groq_case)
    monkeypatch.setattr(ai_service, "_call_gemini_case_officer", gemini_case)
    with pytest.raises(ai_service.AIProviderUnavailable) as error:
        asyncio.run(
            ai_service._call_case_officer_provider("system", [], None, None, None)
        )

    assert "GROQ_API_KEY" in str(error.value)
    assert "HTTP 401" in str(error.value)
    assert "GEMINI_API_KEY" in str(error.value)
    assert "HTTP 400" in str(error.value)


def test_case_draft_does_not_invent_a_genuine_sale(monkeypatch):
    async def no_provider(system_prompt: str, user_prompt: str):
        raise ai_service.AIProviderUnavailable("No configured provider is available.")

    monkeypatch.setattr(ai_service.settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(ai_service, "_call_case_file_llm", no_provider)
    with pytest.raises(ai_service.AIProviderUnavailable, match="No configured provider"):
        asyncio.run(
            ai_service.generate_case_summary_and_draft(
                {
                    "case": {},
                    "merchant": {"business_name": "Test Shop", "owner_name": "Test Owner"},
                    "transaction": {},
                    "documents": [],
                    "evidence_matches": [],
                }
            )
        )


def test_case_file_draft_tries_next_provider_when_first_response_is_invalid(monkeypatch):
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-gemini-key")
    attempted_providers = []

    async def call_provider(provider, system_prompt, user_prompt):
        attempted_providers.append(provider)
        if provider == "groq":
            return "The response is not valid case-file JSON.", "groq:test-model"
        return (
            '```json\n{"ai_summary":"Grounded summary.",'
            '"suggested_response_draft":"Merchant-reviewed draft."}\n```',
            "gemini:test-model",
        )

    monkeypatch.setattr(ai_service, "_call_llm_provider", call_provider)
    result = asyncio.run(
        ai_service.generate_case_summary_and_draft(
            {
                "case": {},
                "merchant": {"business_name": "Test Shop"},
                "transaction": {},
                "documents": [],
                "evidence_matches": [],
            }
        )
    )

    assert attempted_providers == ["groq", "gemini"]
    assert result["ai_summary"] == "Grounded summary."
    assert result["suggested_response_draft"] == "Merchant-reviewed draft."
    assert result["provider_used"] == "gemini:test-model"


def test_merchant_overview_and_transactions(client: TestClient):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    ov = client.get("/api/merchant/overview", headers=headers)
    assert ov.status_code == 200
    stats = ov.json()["stats"]
    assert stats["total_transactions"] >= 12
    assert stats["active_freeze_cases"] >= 1

    # Simulate a high-risk transaction
    sim = client.post(
        "/api/merchant/transactions/simulate",
        headers=headers,
        json={
            "amount": 6000.0,
            "payer_id": "test.payer@ybl",
            "payer_name": "Test Payer",
            "payment_method": "Paytm Soundbox",
            "is_first_time_payer": True,
            "refund_count_30d": 3,
            "cashback_request_flag": True,
            "txns_in_last_hour": 5,
        },
    )
    assert sim.status_code == 200
    assert sim.json()["risk_level"] == "High Risk"
    assert sim.json()["risk_score"] >= 70


def test_ocr_notice_evidence_matching_case_pdf_and_tracking(client: TestClient, monkeypatch):
    async def no_provider(system_prompt: str, user_prompt: str):
        return None, "test-provider"

    monkeypatch.setattr(ai_service, "_call_llm", no_provider)
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    sample_dir = Path(__file__).resolve().parents[2] / "sample_docs"

    # 1. Upload PNG freeze notice to test image OCR
    png_path = sample_dir / "DEMO_Bank_Freeze_Notice_Image.png"
    assert png_path.exists()
    with png_path.open("rb") as f:
        up_notice = client.post(
            "/api/documents/upload",
            headers=headers,
            data={"doc_type": "freeze_notice"},
            files={"file": ("DEMO_Bank_Freeze_Notice_Image.png", f, "image/png")},
        )
    assert up_notice.status_code == 200, up_notice.text
    notice_data = up_notice.json()
    assert len(notice_data["ocr_text"]) > 30
    assert notice_data["ai_explanation"]
    assert notice_data["explanation_mode"] == "local-evidence-only"
    assert notice_data["provider_used"] == "local-evidence-only"
    extracted_fields = {
        field["field_name"]: field
        for field in notice_data["extracted_fields"]
    }
    assert extracted_fields["bank_name"]["field_value"] == "Canara Bank"
    assert extracted_fields["notice_ref"]["field_value"] == "CNRB/CYBER/2026/9941"
    assert extracted_fields["transaction_ref"]["field_value"] == "PTM-UPI-20261215-8842"
    assert extracted_fields["transaction_ref"]["confidence"] > 0
    assert extracted_fields["transaction_ref"]["confidence"] < 1
    assert "Contact Instructions" not in extracted_fields["required_documents"]["field_value"]
    assert "AI" in notice_data["ai_explanation"]

    # 2. Upload Soundbox log as evidence and verify matching
    sbx_path = sample_dir / "DEMO_Soundbox_Log_Dec15.txt"
    with sbx_path.open("rb") as f:
        up_ev = client.post(
            "/api/documents/upload",
            headers=headers,
            data={"doc_type": "soundbox_record"},
            files={"file": ("DEMO_Soundbox_Log_Dec15.txt", f, "text/plain")},
        )
    assert up_ev.status_code == 200, up_ev.text
    ev_data = up_ev.json()
    assert len(ev_data["matches"]) >= 1
    assert ev_data["matches"][0]["match_status"] in (
        "Matched",
        "Partially matched",
        "Unmatched",
        "Requires manual verification",
    )
    saved_match = next(
        match
        for match in client.get("/api/documents/matches", headers=headers).json()
        if match["document_id"] == ev_data["id"]
    )
    assert saved_match["merchant_confirmed"] == "pending"
    all_matches = client.get("/api/documents/matches", headers=headers).json()
    uncertain_match = next(
        match for match in all_matches if match["match_status"] != "Matched"
    )
    rejected_confirmation = client.post(
        f"/api/documents/matches/{uncertain_match['id']}/confirm",
        headers=headers,
        json={"decision": "confirmed"},
    )
    assert rejected_confirmation.status_code == 409
    still_pending = next(
        match
        for match in client.get("/api/documents/matches", headers=headers).json()
        if match["id"] == uncertain_match["id"]
    )
    assert still_pending["merchant_confirmed"] == "pending"

    # 3. Generate AI Case Summary, Approve, and Download PDF
    cases = client.get("/api/cases", headers=headers).json()
    assert len(cases) >= 1
    case_id = next(
        case["id"] for case in cases if case["case_ref"] == "FS-CASE-2026-0104"
    )

    async def test_case_draft(payload: dict):
        assert any("PTM-UPI-20261215-8842" in d.get("ocr_text", "") for d in payload["documents"])
        assert all(d["source_id"].startswith("document:") for d in payload["documents"])
        assert payload["transaction"]["source_id"].startswith("transaction:")
        assert payload["evidence_matches"][0]["source_id"].startswith("evidence_match:")
        assert payload["document_checklist"]
        return {
            "ai_summary": "Test provider summary grounded in the uploaded case records.",
            "suggested_response_draft": "Test provider draft for merchant review.",
            "provider_used": "test-provider",
        }

    monkeypatch.setattr(cases_router, "generate_case_summary_and_draft", test_case_draft)
    gen = client.post(f"/api/cases/{case_id}/generate-summary", headers=headers)
    assert gen.status_code == 200
    assert gen.json()["ai_summary"]
    assert gen.json()["suggested_response_draft"]

    upd = client.put(
        f"/api/cases/{case_id}",
        headers=headers,
        json={"case_file_approved": True, "status": "Case File Ready"},
    )
    assert upd.status_code == 200
    assert upd.json()["case_file_approved"] is True

    pdf = client.get(f"/api/cases/{case_id}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"


def test_multilingual_assistant(client: TestClient, monkeypatch):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    cases = client.get("/api/cases", headers=headers).json()
    assert cases
    captured_context = {}

    async def capture_context(message: str, language: str, context: dict, **kwargs):
        captured_context.update(context)
        return "Grounded test response.", "test"

    monkeypatch.setattr(assistant_router, "generate_assistant_reply", capture_context)
    scoped_chat = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={
            "message": "Explain this case",
            "language": "en",
            "case_id": cases[0]["id"],
        },
    )
    assert scoped_chat.status_code == 200, scoped_chat.text
    assert captured_context["selected_case"]["case_ref"] == cases[0]["case_ref"]
    assert "uploaded_document_types" in captured_context
    assert "uploaded_documents" not in captured_context

    for lang, msg in [
        ("en", "My bank account has been frozen. What should I do?"),
        ("hi", "मेरा बैंक खाता फ्रीज हो गया है। मुझे क्या करना चाहिए?"),
        ("kn", "ನನ್ನ ಬ್ಯಾಂಕ್ ಖಾತೆ ಫ್ರೀಜ್ ಆಗಿದೆ. ನಾನು ಏನು ಮಾಡಬೇಕು?"),
    ]:
        res = client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": msg, "language": lang},
        )
        assert res.status_code == 200, res.text
        assert res.json()["assistant_message"]["language"] == lang
        assert len(res.json()["assistant_message"]["content"]) > 20
        assert "provider_used" not in res.json()["assistant_message"]

    history = client.get(
        f"/api/assistant/messages?case_id={cases[0]['id']}", headers=headers
    )
    assert history.status_code == 200
    assert all("provider_used" not in message for message in history.json())


def test_assistant_provider_failure_is_logged_and_localized(client, monkeypatch, caplog):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")

    async def unavailable(*args, **kwargs):
        raise ai_service.AIProviderUnavailable("GROQ_API_KEY failed with HTTP 401")

    monkeypatch.setattr(assistant_router, "generate_assistant_reply", unavailable)
    response = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"message": "मेरे केस की स्थिति क्या है?", "language": "hi"},
    )

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert "स्रोत-आधारित" in detail
    assert "GROQ_API_KEY" not in detail
    assert "HTTP 401" not in detail
    assert "GROQ_API_KEY failed with HTTP 401" in caplog.text


def test_case_officer_calls_merchant_scoped_backend_tools_and_keeps_case_history(
    client: TestClient, monkeypatch
):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    cases = client.get("/api/cases", headers=headers).json()
    active_case = next(
        case for case in cases if case["case_ref"] == "FS-CASE-2026-0104"
    )
    case_detail = client.get(
        f"/api/cases/{active_case['id']}", headers=headers
    ).json()
    invoice = next(
        document
        for document in case_detail["documents"]
        if document["doc_type"] == "sales_invoice"
    )
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "test-provider-key")
    requests = []

    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self.data

    class FakeProviderClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers=None, json=None):
            requests.append(json)
            if len(requests) in (1, 3):
                return FakeResponse(
                    {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "tool_calls": [
                                        {
                                            "id": f"tool-{len(requests)}-{name}",
                                            "type": "function",
                                            "function": {
                                                "name": name,
                                                "arguments": arguments,
                                            }
                                        }
                                        for name, arguments in [
                                            ("inspect_case", "{}"),
                                            ("list_missing_documents", "{}"),
                                            (
                                                "search_transactions",
                                                '{"amount":5000,"limit":5}',
                                            ),
                                            (
                                                "compare_evidence",
                                                json_module.dumps(
                                                    {
                                                        "document_id": invoice["id"],
                                                        "transaction_ref": "PTM-UPI-20261215-8842",
                                                    }
                                                ),
                                            ),
                                        ]
                                    ]
                                }
                            }
                        ]
                    }
                )
            tool_messages = [message for message in json["messages"] if message["role"] == "tool"]
            tool_results = [
                json_module.loads(message["content"]) for message in tool_messages
            ]
            tool_result = next(result for result in tool_results if "case" in result)
            assert tool_result["case"]["source_id"] == f"case:{active_case['id']}"
            assert any(
                item["filename"] == "DEMO_Bank_Freeze_Notice_Canara.pdf"
                for item in tool_result["documents"]
            )
            gaps = next(
                result for result in tool_results if "notice_requirements" in result
            )["notice_requirements"]
            assert any(
                requirement["requirement_from_notice"] == "KYC (PAN/Aadhaar)"
                and requirement["satisfied_by_case_records"] is False
                for requirement in gaps
            )
            transactions = next(
                result for result in tool_results if "transactions" in result
            )["transactions"]
            assert any(
                transaction["txn_ref"] == "PTM-UPI-20261215-8842"
                for transaction in transactions
            )
            comparison = next(
                result for result in tool_results if "calculated_match" in result
            )
            assert comparison["calculated_match"]["score"] >= 75
            return FakeResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    f"Case {tool_result['case']['case_ref']} includes the uploaded notice "
                                    "and its extracted records."
                                )
                            }
                        }
                    ]
                }
            )

    monkeypatch.setattr(ai_service, "_new_async_client", lambda timeout: FakeProviderClient())
    first = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={
            "message": "Please summarize my freeze notice.",
            "language": "en",
            "case_id": active_case["id"],
        },
    )
    assert first.status_code == 200, first.text
    assert "provider_used" not in first.json()["assistant_message"]
    assert requests[0]["tools"]
    assert requests[0]["tool_choice"] == "auto"

    second = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={
            "message": "What should I ask the bank about next?",
            "language": "kn",
            "case_id": active_case["id"],
        },
    )
    assert second.status_code == 200, second.text
    previous_turns = requests[2]["messages"]
    assert any(
        message["role"] == "user"
        and message["content"] == "Please summarize my freeze notice."
        for message in previous_turns
    )
    assert any(
        message["role"] == "assistant" and "Case FS-CASE" in message["content"]
        for message in previous_turns
    )
    history = client.get(
        f"/api/assistant/messages?case_id={active_case['id']}", headers=headers
    )
    assert history.status_code == 200
    assert [message["sender"] for message in history.json()][-4:] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]


def test_chat_without_live_ai_provider_fails_clearly(client: TestClient, monkeypatch):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "")

    response = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"message": "What is my case status?", "language": "en"},
    )
    assert response.status_code == 503
    assert "could not produce a clear" in response.json()["detail"]
    assert "GROQ_API_KEY" not in response.json()["detail"]


def test_gemini_interactions_api_executes_function_results(client: TestClient, monkeypatch):
    headers = _login(client, "meena@meenastores.in", "Meena@2026")
    case = next(
        item
        for item in client.get("/api/cases", headers=headers).json()
        if item["case_ref"] == "FS-CASE-2026-0104"
    )
    monkeypatch.setattr(ai_service.settings, "AI_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setattr(ai_service.settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-provider-key")
    monkeypatch.setattr(ai_service.settings, "GEMINI_MODEL", "gemini-4-hydrogen")
    requests = []

    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self.data

    class FakeProviderClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers=None, json=None):
            requests.append((url, headers, json))
            if len(requests) == 1:
                return FakeResponse(
                    {
                        "id": "interaction-1",
                        "steps": [
                            {
                                "type": "function_call",
                                "id": "call-1",
                                "name": "inspect_case",
                                "arguments": {},
                            }
                        ],
                    }
                )
            tool_result = json_module.loads(json["input"][0]["result"][0]["text"])
            assert tool_result["case"]["case_ref"] == case["case_ref"]
            return FakeResponse(
                {
                    "id": "interaction-2",
                    "steps": [
                        {
                            "type": "model_output",
                            "content": [
                                {
                                    "type": "text",
                                    "text": f"Case {case['case_ref']} was reviewed from its records.",
                                }
                            ],
                        }
                    ],
                }
            )

    monkeypatch.setattr(ai_service, "_new_async_client", lambda timeout: FakeProviderClient())
    response = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={
            "message": "Summarize my notice.",
            "language": "en",
            "case_id": case["id"],
        },
    )
    assert response.status_code == 200, response.text
    assert "provider_used" not in response.json()["assistant_message"]
    assert requests[0][0] == "https://generativelanguage.googleapis.com/v1beta/interactions"
    assert requests[0][1] == {"x-goog-api-key": "test-provider-key"}
    assert requests[0][2]["tools"][0]["name"] == "inspect_case"
    assert requests[1][2]["previous_interaction_id"] == "interaction-1"
    assert requests[1][2]["input"][0]["type"] == "function_result"


def test_admin_review_and_demo_reset(client: TestClient):
    admin_headers = _login(client, "admin@freezeshield.in", "Admin@2026")
    ov = client.get("/api/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    assert ov.json()["stats"]["total_merchants"] >= 1

    cases = client.get("/api/admin/cases", headers=admin_headers).json()
    assert len(cases) >= 1
    case_id = cases[0]["id"]

    rev = client.post(
        f"/api/admin/cases/{case_id}/review",
        headers=admin_headers,
        json={
            "internal_review_status": "Prepared & Verified",
            "note_type": "note",
            "note_content": "Verified by ops during automated test.",
        },
    )
    assert rev.status_code == 200
    assert rev.json()["internal_review_status"] == "Prepared & Verified"

    # Reset demo data back to clean initial state
    reset = client.post("/api/demo/reset", headers=admin_headers)
    assert reset.status_code == 200
    merchant_headers = _login(client, "meena@meenastores.in", "Meena@2026")
    notices = client.get(
        "/api/documents?doc_type=freeze_notice", headers=merchant_headers
    )
    assert notices.status_code == 200
    seeded_notice = next(
        doc for doc in notices.json() if doc["original_filename"] == "DEMO_Bank_Freeze_Notice_Canara.pdf"
    )
    assert seeded_notice["explanation_mode"] == "local-evidence-only"
    assert seeded_notice["ai_explanation"]
    assert seeded_notice["next_steps"]


def test_live_merchant_registration_and_feature_access(client: TestClient, monkeypatch):
    demo_headers = _login(client, "meena@meenastores.in", "Meena@2026")
    demo_case_id = client.get("/api/cases", headers=demo_headers).json()[0]["id"]
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "kiran@kiranelectronics.in",
            "password": "Kiran@2026",
            "full_name": "Kiran Kumar",
            "business_name": "Kiran Electronics",
            "category": "Electronics & Mobile",
            "phone": "+91 98765 43210",
            "address": "MG Road, Bengaluru",
            "city": "Bengaluru",
            "state": "Karnataka",
            "bank_name": "HDFC Bank",
            "account_number": "501002349812",
            "avg_ticket_size": 1200.0,
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["merchant"]["business_name"] == "Kiran Electronics"
    assert data["user"]["merchant"]["masked_bank_account"] == "XXXXXXXX9812"
    live_headers = {"Authorization": f"Bearer {data['access_token']}"}
    blocked_chat = client.post(
        "/api/assistant/chat",
        headers=live_headers,
        json={"message": "Explain my hold", "language": "en"},
    )
    assert blocked_chat.status_code == 403
    outdated_consent = client.post(
        "/api/auth/consent",
        headers=live_headers,
        json={
            "accepted": True,
            "purpose": "Use my payment and notice data to prepare a case file.",
        },
    )
    assert outdated_consent.status_code == 400
    consent = client.post(
        "/api/auth/consent",
        headers=live_headers,
        json={
            "accepted": True,
            "purpose": (
                "Test purpose: prepare and explain the live merchant case file. "
                "Gemini and/or Groq providers, including as fallback, may process relevant case data."
            ),
        },
    )
    assert consent.status_code == 200
    voice_consent = client.post(
        "/api/auth/voice-consent",
        headers=live_headers,
        json={"accepted": True, "purpose": "Test voice transcript consent."},
    )
    assert voice_consent.status_code == 200
    assert voice_consent.json()["voice_consent_at"]

    cross_merchant_chat = client.post(
        "/api/assistant/chat",
        headers=live_headers,
        json={
            "message": "Explain this case",
            "language": "en",
            "case_id": demo_case_id,
        },
    )
    assert cross_merchant_chat.status_code == 404

    # Overview starts clean for the new live account
    ov = client.get("/api/merchant/overview", headers=live_headers)
    assert ov.status_code == 200
    assert ov.json()["stats"]["total_transactions"] == 0

    # Simulate a transaction on the live account
    sim = client.post(
        "/api/merchant/transactions/simulate",
        headers=live_headers,
        json={
            "amount": 15000.0,
            "payer_id": "newbuyer@okhdfc",
            "payer_name": "New Buyer",
            "is_first_time_payer": True,
            "cashback_request_flag": True,
            "txns_in_last_hour": 3,
        },
    )
    assert sim.status_code == 200, sim.text
    txn_id = sim.json()["id"]

    # Create a case on the live account
    case_res = client.post(
        "/api/cases",
        headers=live_headers,
        json={
            "title": "HDFC Lien Hold — ₹15,000 Electronics Sale",
            "transaction_id": txn_id,
            "freeze_amount": 15000.0,
            "bank_name": "HDFC Bank",
            "notice_ref": "HDFC/CYBER/2026/1042",
        },
    )
    assert case_res.status_code == 200, case_res.text
    case_id = case_res.json()["id"]

    # Generate PDF for the live account's case
    pdf = client.get(f"/api/cases/{case_id}/pdf", headers=live_headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"

    # Chat with AI Case Officer
    async def test_reply(message, language, context, **kwargs):
        return "Test provider response.", "test-provider"

    monkeypatch.setattr(assistant_router, "generate_assistant_reply", test_reply)
    chat = client.post(
        "/api/assistant/chat",
        headers=live_headers,
        json={"message": "What should I do for my HDFC hold?", "language": "en", "case_id": case_id},
    )
    assert chat.status_code == 200
    assert len(chat.json()["assistant_message"]["content"]) > 20

    withdrawn = client.post("/api/auth/withdraw-consent", headers=live_headers)
    assert withdrawn.status_code == 200
    assert withdrawn.json()["voice_consent_at"] is None
    denied_chat = client.post(
        "/api/assistant/chat",
        headers=live_headers,
        json={"message": "Explain my hold", "language": "en"},
    )
    assert denied_chat.status_code == 403

    # Verify Meena Stores prefetched data is still intact
    meena_headers = _login(client, "meena@meenastores.in", "Meena@2026")
    meena_ov = client.get("/api/merchant/overview", headers=meena_headers)
    assert meena_ov.status_code == 200
    assert meena_ov.json()["merchant"]["business_name"] == "Meena Stores"
    assert meena_ov.json()["stats"]["total_transactions"] >= 10
