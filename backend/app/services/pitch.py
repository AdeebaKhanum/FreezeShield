"""Judge-facing case study with explicit assumptions and prototype boundaries."""

from math import ceil


SUBSCRIPTION_MERCHANT_CEILING = 16_400_000
MONTHLY_PRICE_INR = 49
ANNUAL_PRICE_INR = MONTHLY_PRICE_INR * 12
SAM_SHARE_RANGE = (0.10, 0.30)
SAM_SHARE_BASE = 0.20
SOM_REACH_RANGE = (50_000, 150_000)
SOM_PAID_CONVERSION_RANGE = (0.10, 0.20)
SOM_PAID_RANGE = (
    round(SOM_REACH_RANGE[0] * SOM_PAID_CONVERSION_RANGE[0]),
    round(SOM_REACH_RANGE[1] * SOM_PAID_CONVERSION_RANGE[1]),
)
SOM_PAID_BASE = 100_000 * 0.20


def _build_market_capture_horizons() -> list[dict]:
    sam_base = round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_BASE)
    horizons = []
    year_end_paid_targets = [
        FINANCIAL_YEAR_INPUTS[0]["end_paid"],
        FINANCIAL_YEAR_INPUTS[1]["end_paid"],
    ]
    for months, paid_target in zip((12, 24), year_end_paid_targets):
        reached_range = [
            round(paid_target / SOM_PAID_CONVERSION_RANGE[1]),
            round(paid_target / SOM_PAID_CONVERSION_RANGE[0]),
        ]
        base_reached = round(paid_target / SOM_PAID_CONVERSION_RANGE[1])
        horizons.append(
            {
                "months": months,
                "reached_merchants_range": reached_range,
                "base_reached_merchants": base_reached,
                "paid_conversion_range": list(SOM_PAID_CONVERSION_RANGE),
                "base_paid_conversion": SOM_PAID_CONVERSION_RANGE[1],
                "target_paid_accounts": paid_target,
                "target_paid_share_of_sam": paid_target / sam_base,
            }
        )
    return horizons


BUILD_COST_LINES = [
    {
        "name": "Product engineering and production hardening",
        "amount_inr": 900_000,
        "formula": "3 engineer-equivalents × 4 months × ₹75,000 loaded/month",
    },
    {
        "name": "UX, accessibility and QA",
        "amount_inr": 180_000,
        "formula": "1 FTE-equivalent × 3 months × ₹60,000 loaded/month",
    },
    {
        "name": "Security and privacy design review",
        "amount_inr": 400_000,
        "formula": "Planning allowance; obtain a scoped vendor quote",
    },
    {
        "name": "Legal, data-sharing and integration design",
        "amount_inr": 200_000,
        "formula": "Planning allowance; obtain qualified counsel and partner quotes",
    },
    {
        "name": "Initial cloud and AI integration/testing",
        "amount_inr": 100_000,
        "formula": "Planning allowance; not a cloud/provider quote",
    },
]
BUILD_COST_SUBTOTAL_INR = sum(line["amount_inr"] for line in BUILD_COST_LINES)
BUILD_CONTINGENCY_RATE = 0.20
BUILD_CONTINGENCY_INR = round(BUILD_COST_SUBTOTAL_INR * BUILD_CONTINGENCY_RATE)
BUILD_INVESTMENT_INR = BUILD_COST_SUBTOTAL_INR + BUILD_CONTINGENCY_INR

FINANCIAL_YEAR_INPUTS = [
    {"year": 1, "avg_paid": 250, "end_paid": 500, "team": 1_800_000, "gtm": 300_000, "compliance": 300_000},
    {"year": 2, "avg_paid": 1_000, "end_paid": 1_500, "team": 2_200_000, "gtm": 400_000, "compliance": 300_000},
    {"year": 3, "avg_paid": 3_000, "end_paid": 5_000, "team": 3_000_000, "gtm": 800_000, "compliance": 400_000},
    {"year": 4, "avg_paid": 7_500, "end_paid": 10_000, "team": 4_000_000, "gtm": 1_200_000, "compliance": 500_000},
    {"year": 5, "avg_paid": 15_000, "end_paid": 20_000, "team": 5_200_000, "gtm": 1_500_000, "compliance": 700_000},
]
AI_CLOUD_COST_PER_PAID_USER_MONTH_INR = 12
HUMAN_SUPPORT_COST_PER_PAID_USER_MONTH_INR = 8
VARIABLE_COST_PER_PAID_USER_MONTH_INR = (
    AI_CLOUD_COST_PER_PAID_USER_MONTH_INR
    + HUMAN_SUPPORT_COST_PER_PAID_USER_MONTH_INR
)


def _build_financial_model() -> dict:
    annual_rows = []
    cumulative_cash_inr = -BUILD_INVESTMENT_INR
    for inputs in FINANCIAL_YEAR_INPUTS:
        revenue = inputs["avg_paid"] * MONTHLY_PRICE_INR * 12
        ai_cloud_cost = inputs["avg_paid"] * AI_CLOUD_COST_PER_PAID_USER_MONTH_INR * 12
        support_cost = inputs["avg_paid"] * HUMAN_SUPPORT_COST_PER_PAID_USER_MONTH_INR * 12
        fixed_cost = inputs["team"] + inputs["gtm"] + inputs["compliance"]
        operating_cost = fixed_cost + ai_cloud_cost + support_cost
        operating_result = revenue - operating_cost
        cumulative_cash_inr += operating_result
        annual_rows.append(
            {
                **inputs,
                "revenue_inr": revenue,
                "ai_cloud_cost_inr": ai_cloud_cost,
                "human_support_cost_inr": support_cost,
                "fixed_cost_inr": fixed_cost,
                "operating_cost_inr": operating_cost,
                "operating_result_inr": operating_result,
                "cumulative_cash_after_build_inr": cumulative_cash_inr,
            }
        )

    year_five_fixed_cost_inr = sum(
        FINANCIAL_YEAR_INPUTS[-1][key] for key in ("team", "gtm", "compliance")
    )
    contribution_per_user_month = (
        MONTHLY_PRICE_INR - VARIABLE_COST_PER_PAID_USER_MONTH_INR
    )
    break_even_avg_paid_users = ceil(
        year_five_fixed_cost_inr / (contribution_per_user_month * 12)
    )
    year_five_sensitivity = []
    for label, average_paid in (
        ("Low", 7_500),
        ("Base", 15_000),
        ("High", 22_500),
    ):
        revenue = average_paid * MONTHLY_PRICE_INR * 12
        variable_cost = average_paid * VARIABLE_COST_PER_PAID_USER_MONTH_INR * 12
        year_five_sensitivity.append(
            {
                "scenario": label,
                "average_paid_users": average_paid,
                "revenue_inr": revenue,
                "variable_cost_inr": variable_cost,
                "fixed_cost_inr": year_five_fixed_cost_inr,
                "operating_result_inr": revenue - variable_cost - year_five_fixed_cost_inr,
            }
        )

    return {
        "currency": "INR",
        "monthly_price_inr": MONTHLY_PRICE_INR,
        "build_cost_lines": BUILD_COST_LINES,
        "build_cost_subtotal_inr": BUILD_COST_SUBTOTAL_INR,
        "build_contingency_rate": BUILD_CONTINGENCY_RATE,
        "build_contingency_inr": BUILD_CONTINGENCY_INR,
        "initial_build_investment_inr": BUILD_INVESTMENT_INR,
        "pilot_budget_is_separate": True,
        "variable_costs_per_paid_user_month": {
            "ai_cloud_ocr_inr": AI_CLOUD_COST_PER_PAID_USER_MONTH_INR,
            "human_support_inr": HUMAN_SUPPORT_COST_PER_PAID_USER_MONTH_INR,
            "total_inr": VARIABLE_COST_PER_PAID_USER_MONTH_INR,
        },
        "annual_rows": annual_rows,
        "year_five_sensitivity": year_five_sensitivity,
        "year_five_fixed_cost_inr": year_five_fixed_cost_inr,
        "contribution_per_user_month_inr": contribution_per_user_month,
        "operating_break_even_average_paid_users": break_even_avg_paid_users,
        "assumption_rationale": [
            "Build labour is priced as a small-team loaded monthly planning rate multiplied by estimated person-months; confirm actual team opportunity cost before treating it as cash spend.",
            "Security/privacy, legal/integration and initial cloud/model lines are scoped allowances because requirements and vendors are not selected; replace each with a written quote.",
            "The 20% build contingency is a planning reserve for unknown integration and review scope, not an industry benchmark.",
            "AI/cloud/OCR allowance of INR 12 per paid user-month is a target cap (about 24.5% of the INR 49 price), not a provider quote; measure tokens, OCR volume, retries and free-user load.",
            "Human-support allowance of INR 8 per paid user-month is a reserve, not a staffing quote; pilot time-per-case and escalation rates must validate it.",
            "People cost grows with rollout capacity: Year 1 INR 18 lakh is roughly two loaded FTE-equivalents at INR 75,000/month; later increments are planning headroom for added engineering, operations and review capacity, not an approved hiring plan.",
            "Go-to-market and compliance allowances step up only after stage gates and permissioned channel access; no acquisition-cost or legal-vendor quote is available.",
        ],
        "base_operating_break_even": "Not reached in the five-year base case.",
        "high_case_operating_break_even": (
            "The high case crosses annual operating break-even during year 5; "
            "it does not recover the initial build cost and prior losses by year 5."
        ),
        "cumulative_payback": "Not reached within the five-year base case.",
        "excluded_costs": [
            "Taxes, payment processing, partner revenue shares, free-user support, "
            "and any costs above the stated allowances.",
            "The existing prototype is already built; the one-time estimate values "
            "future production hardening and launch preparation, not sunk prototype cost.",
        ],
    }


PITCH = {
    "product_name": "Freeze Shield",
    "team": {
        "name": "Lexical Coders",
        "members": ["Riddhima Agarwal", "Shivani Sundareswaran", "Adeeba Khanum"],
        "theme": "PS 7, Cross-Cutting Plays — Trust as a product feature.",
    },
    "positioning": (
        "Freeze Shield is an AI Case Officer inside the proposed Paytm for Business support journey. When a small "
        "merchant receives a bank hold notice, it connects the notice to the payment and the merchant's own evidence, "
        "shows facts and gaps in the merchant's language, and drafts a response for review—without guessing why the "
        "bank acted or promising release. This prototype is not a live Paytm integration."
    ),
    "signature_mechanic": {
        "name": "The Proof-to-Reply Map",
        "promise": (
            "Connect what the bank notice says to the payment record and the merchant's own evidence, "
            "then show what matches, what is missing, and what is still unknown before drafting a response."
        ),
        "steps": [
            {
                "name": "Read the notice",
                "detail": "Extract notice facts and requested items; leave unreadable or absent fields unknown.",
            },
            {
                "name": "Find the payment",
                "detail": "Match the notice reference, amount, and date to merchant-scoped payment records.",
            },
            {
                "name": "Show proof and gaps",
                "detail": "Compare uploaded bills or payment records; label matches as checks, never proof of innocence.",
            },
            {
                "name": "Draft, review, decide",
                "detail": "AI prepares a cited draft for merchant approval; the bank or authority decides the outcome.",
            },
        ],
        "difference": (
            "Most tools flag a risky payment. Freeze Shield helps a small merchant explain a disputed payment "
            "with a traceable trail from notice to transaction to evidence—and makes uncertainty visible instead of guessing."
        ),
    },
    "cross_cutting_plays": [
        {
            "name": "Trust as a product feature",
            "description": (
                "At the moment a merchant is worried about a payment or account hold, explain what is known, "
                "what is missing, and what the merchant can safely do next."
            ),
        },
        {
            "name": "Conversations, not screens",
            "description": (
                "Make the AI case officer the first step: voice or chat in English, Hindi, or Kannada; "
                "the conversation gathers only facts needed to explain a notice and assemble evidence."
            ),
        },
        {
            "name": "Underserved segment",
            "description": (
                "Small employers with 1–5 workers who rely on UPI, starting with shopkeepers in a proposed "
                "Bengaluru and Mysuru pilot. The prototype persona is fictional."
            ),
        },
    ],
    "target_segments": [
        {
            "name": "UPI-first neighbourhood retailers",
            "examples": "Grocery, convenience and household-goods shops with 1–5 workers.",
            "priority": "Beachhead",
            "reason": "Frequent small-ticket digital sales and bills/stock records may help explain a disputed sale.",
            "evidence_status": "Segment hypothesis; confirm through interviews and Paytm cohort data.",
        },
        {
            "name": "Food and market-stall merchants",
            "examples": "Small eateries, tiffin sellers and market stalls with 1–5 workers.",
            "priority": "Adjacent pilot-learning segment",
            "reason": "UPI collections and informal purchase records may create a distinct evidence-organisation need.",
            "evidence_status": "Segment hypothesis; do not assume the same workflow or hold incidence as retail.",
        },
        {
            "name": "Local personal and repair services",
            "examples": "Salons, tailoring, phone repair and other local services with 1–5 workers.",
            "priority": "Later validation segment",
            "reason": "Service records and customer receipts differ from retail invoices; validate separately.",
            "evidence_status": "Not in the first pilot unless recruitment and research support expansion.",
        },
    ],
    "go_to_market": {
        "positioning_by_segment": [
            "Retail: organise the notice, sale record and bill in one reviewable case file.",
            "Food/market: explain the notice and help assemble the available payment and purchase evidence.",
            "Services: test whether a digital receipt or work-order trail is useful before designing a tailored flow.",
        ],
        "channels": [
            {
                "channel": "Paytm for Business support entry",
                "status": "Proposed; needs Paytm approval and a safe, permissioned placement.",
                "message": "Understand the notice and prepare your records; this tool cannot release funds.",
            },
            {
                "channel": "Local merchant associations and opt-in field outreach",
                "status": "Pilot hypothesis; requires consent and eligible participants.",
                "message": "Try a guided, multilingual case-preparation workflow; participation does not affect a bank decision.",
            },
            {
                "channel": "Independent CA/legal reviewer and merchant referrals",
                "status": "Potential trust route; avoid implying endorsement or legal representation.",
                "message": "Check every material fact against its source before a merchant uses the draft.",
            },
        ],
        "funnel_scenario": {
            "five_year_reached_merchants_range": list(SOM_REACH_RANGE),
            "paid_conversion_range": list(SOM_PAID_CONVERSION_RANGE),
            "five_year_paid_accounts_range": list(SOM_PAID_RANGE),
            "base_reach": 100_000,
            "base_paid_conversion": 0.20,
            "base_paid_accounts": int(SOM_PAID_BASE),
            "status": (
                "Planning funnel only: 100,000 reached × 20% paid conversion = 20,000 paid accounts. "
                "No Paytm channel or conversion rate is confirmed; validate in staged tests."
            ),
        },
        "ethical_guardrail": (
            "Keep essential freeze/grievance explanation free. Do not market a financial product during a distress "
            "moment or make case help conditional on buying a product."
        ),
    },
    "customer": {
        "segment": "Small shopkeepers with 1–5 workers who take most payments by UPI, such as a grocery owner with two workers.",
        "persona": "Meena, a fictional grocery-shop owner with two workers.",
        "problem": (
            "A payment may later be linked to suspected fraud and an account restricted. A shopkeeper may not "
            "know why, what information to prepare, or whom to contact while still needing to pay suppliers and staff. "
            "The bank or investigating authority—not Paytm—controls the restriction."
        ),
        "current_workaround": (
            "The proposal hypothesises that merchants call customer care, visit a bank branch, or ask peers, "
            "without a clear view of what is pending. This has not yet been validated through field interviews."
        ),
        "evidence_status": "Problem hypothesis; no field interviews or incidence data are represented as completed.",
        "prototype_evidence": (
            "The demo contains fictional merchants, transactions, notices, and evidence. Automated tests verify "
            "the software workflow only; they are not customer research or proof of fraud reduction."
        ),
    },
    "ai_is_core": {
        "test": (
            "Without AI, the product's central job—turning a merchant's notice and records into a grounded "
            "explanation and conversational next steps in the merchant's language—cannot be delivered. "
            "OCR and deterministic risk rules are supporting components, not the product's AI claim."
        ),
        "ai_jobs": [
            "Explain notice text in plain English, Hindi, or Kannada and identify uncertainty or missing facts.",
            "Guide the merchant through a voice/chat conversation to gather case facts.",
            "Draft a reviewable response using only source-linked notice, transaction, and merchant facts.",
        ],
        "prototype_boundary": (
            "Chat and case drafts require a configured Gemini/Groq provider and fail clearly when one is unavailable. "
            "Notice analysis uses OCR and may use a configured model to normalize fields only when an exact OCR quote "
            "supports them; otherwise it shows a clearly labelled local evidence-only explanation. A narrow, fixed "
            "safe-guidance response handles account-release questions without guessing bank procedures; it is not a "
            "substitute for the AI case-officer job. A launch must verify an approved model, source-grounding quality, "
            "consent, and safe failure behavior."
        ),
        "risk_scoring": (
            "Current transaction risk scores are explainable heuristics, not an AI fraud verdict. "
            "A high score is a review prompt, never a finding of fraud."
        ),
    },
    "size_of_prize": {
        "target_segment": "Paytm subscription merchants with 1–5 workers who mainly accept UPI; the first pilot remains shopkeepers in Bengaluru and Mysuru.",
        "market_method": (
            "The supplied proposal attributes 5.2 crore registered and 1.64 crore subscription merchants to a "
            "September 2026 Paytm/Kotak Neo source; that source and definitions have not been independently checked. "
            "TAM is therefore a broad ceiling. SAM uses a deliberately wide 10–30% planning filter (20% base) for "
            "the narrower worker/UPI segment, not a measured cohort. SOM uses a five-year reach × paid-conversion "
            "funnel rather than an arbitrary share of all Paytm merchants. Hold incidence and willingness to pay "
            "remain unmeasured; validate with Paytm and field research before presenting the scenario as obtainable."
        ),
        "reported_market_context": {
            "registered_merchants": 52000000,
            "subscription_merchants": SUBSCRIPTION_MERCHANT_CEILING,
            "source_note": (
                "Figures attributed in the supplied idea proposal to a Paytm report cited by Kotak Neo "
                "(September 2026); not independently rechecked."
            ),
        },
        "tam_reference": {
            "merchant_count": SUBSCRIPTION_MERCHANT_CEILING,
            "annual_gross_value_inr": SUBSCRIPTION_MERCHANT_CEILING * ANNUAL_PRICE_INR,
            "annual_gross_value_crore": SUBSCRIPTION_MERCHANT_CEILING * ANNUAL_PRICE_INR / 10_000_000,
            "formula": "16.4 million × ₹49/month × 12; theoretical 100%-paid ceiling, not a forecast.",
            "status": "Broad reported subscription-merchant ceiling only; not the qualified target segment.",
        },
        "sam": {
            "segment": "Subscription merchants with 1–5 workers who primarily accept UPI.",
            "screen_share_range": list(SAM_SHARE_RANGE),
            "base_screen_share": SAM_SHARE_BASE,
            "merchant_range": [
                round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_RANGE[0]),
                round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_RANGE[1]),
            ],
            "base_merchant_count": round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_BASE),
            "annual_gross_value_range_crore": [
                SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_RANGE[0] * ANNUAL_PRICE_INR / 10_000_000,
                SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_RANGE[1] * ANNUAL_PRICE_INR / 10_000_000,
            ],
            "rationale": (
                "10–30% is a sensitivity band, not external market data: both 1–5 workers and UPI-first use "
                "narrow the broad subscription base, but Paytm has not supplied the cross-tab. The 20% midpoint "
                "is a planning centre only; replace it with an aggregated permissioned cohort count."
            ),
            "status": "Unverified planning estimate; no partner cohort data or freeze-incidence data available.",
        },
        "som_five_year": {
            "reached_merchants_range": list(SOM_REACH_RANGE),
            "paid_conversion_range": list(SOM_PAID_CONVERSION_RANGE),
            "paid_account_range": list(SOM_PAID_RANGE),
            "base_reached_merchants": 100_000,
            "base_paid_conversion": 0.20,
            "base_paid_accounts": int(SOM_PAID_BASE),
            "base_share_of_sam": int(SOM_PAID_BASE) / round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_BASE),
            "reached_merchants_rationale": (
                "50,000–150,000 reached over five years equals 10,000–30,000 a year, a deliberately limited "
                "opt-in channel scenario rather than a claim on all Paytm merchants. Base 100,000 equals 20,000 "
                "a year and assumes an approved support entry plus local outreach; neither is confirmed."
            ),
            "paid_conversion_rationale": (
                "10–20% is a sensitivity for high-intent support visitors who choose an optional paid tier, not "
                "an industry benchmark. The lower and upper cases must be tested; the pilot does not yet measure conversion."
            ),
            "annual_gross_value_range_crore": [
                SOM_PAID_RANGE[0] * ANNUAL_PRICE_INR / 10_000_000,
                SOM_PAID_RANGE[1] * ANNUAL_PRICE_INR / 10_000_000,
            ],
            "status": (
                "Five-year operating funnel scenario: 50,000–150,000 reached × 10–20% paid conversion "
                "= 5,000–30,000 paying accounts. Base: 100,000 × 20% = 20,000, or about 0.61% of the "
                "3.28 million SAM midpoint. Reach and conversion are untested; Paytm distribution is not confirmed."
            ),
        },
        "business_case": {
            "core_service": "Basic grievance explanation and case preparation remain free in the pilot.",
            "optional_price_hypothesis_inr_per_month": MONTHLY_PRICE_INR,
            "price_rationale": (
                "₹49/month is a low-ticket test point retained from the proposal, not observed willingness to pay. "
                "Test comprehension and willingness to pay against free core help; never gate urgent grievance guidance."
            ),
            "base_som_annual_gross_run_rate_inr": int(SOM_PAID_BASE) * ANNUAL_PRICE_INR,
            "base_som_annual_gross_run_rate_crore": int(SOM_PAID_BASE) * ANNUAL_PRICE_INR / 10_000_000,
            "calculation": "20,000 five-year base SOM accounts × ₹49 × 12 = ₹1.176 crore end-of-year gross run-rate.",
        },
        "market_capture_12_24_month": {
            "sam_denominator": round(SUBSCRIPTION_MERCHANT_CEILING * SAM_SHARE_BASE),
            "basis": (
                "The 12- and 24-month paid targets use the existing financial model's Year 1 and "
                "Year 2 end-paid-account assumptions. The reach range is derived by dividing each "
                "paid target by the existing 10–20% conversion sensitivity; it is not a separate "
                "acquisition forecast."
            ),
            "adoption_basis": (
                "Paid capture applies the existing untested 10–20% conversion range to reached "
                "merchants; 20% is the base case. This refers only to the optional paid tier; "
                "essential freeze/grievance support remains free."
            ),
            "market_share_basis": (
                "Paid accounts divided by the unverified 3.28 million SAM midpoint. It is a "
                "scenario share of the screened base, not observed market penetration."
            ),
            "horizons": _build_market_capture_horizons(),
        },
    },
    "technical_architecture": {
        "prototype_stack": [
            "Client: React 18, TypeScript, Vite web app; local browser/device.",
            "API: Python 3.10+, FastAPI, SQLAlchemy; local SQLite in the demo.",
            "OCR/documents: RapidOCR/PyMuPDF in the backend; demo uploads stored locally.",
            "AI: configurable Groq openai/gpt-oss-120b first and Gemini gemini-4-hydrogen fallback via HTTPS APIs; provider/model defaults are configurable and must be approved before real data.",
        ],
        "production_reference": (
            "Costing reference only: a Paytm-approved India-region AWS deployment candidate (ECS Fargate API/worker, "
            "managed RDS PostgreSQL, encrypted S3 documents, KMS keys, CloudWatch logs). Gemini/Groq remain external "
            "AI SaaS APIs, not hosted inside that cloud. No cloud account, deployment, Paytm integration or vendor approval "
            "exists today; Paytm's mandated platform and current security/legal review take precedence."
        ),
        "data_flow": [
            "Merchant device → approved support entry → authenticated FastAPI service.",
            "API → merchant-scoped PostgreSQL records and encrypted document storage.",
            "OCR worker extracts text; deterministic matcher compares records and uploaded evidence.",
            "Only consented, minimized case context → approved external AI provider → cited, merchant-reviewed draft.",
            "Merchant uses independently verified official bank channel; no automated bank/police submission.",
        ],
        "hosting_boundary": (
            "Current demo runs locally; AI calls leave the local backend for the selected provider API when enabled. "
            "A production cloud location and provider data-processing terms remain launch gates."
        ),
    },
    "journey_map": [
        {"stage": "Problem trigger", "merchant": "Receives a hold notice; worries about suppliers and staff.", "touchpoint": "Bank/authority notice or support conversation."},
        {"stage": "Discovery", "merchant": "Finds a clearly scoped help entry.", "touchpoint": "Proposed Paytm for Business support route; requires approval."},
        {"stage": "Consent and understand", "merchant": "Chooses language, reviews consent, uploads notice.", "touchpoint": "Notice OCR; missing facts stay unknown."},
        {"stage": "Build the proof map", "merchant": "Selects a payment and checks available bills/records.", "touchpoint": "Merchant-scoped evidence match and human-readable gaps."},
        {"stage": "Review and act", "merchant": "Edits the draft and chooses whether to use it.", "touchpoint": "Verified official bank route; no promise or automated submission."},
    ],
    "human_oversight": {
        "roles": [
            "Product lead: owns scope, user research, complaint review and stop/go decisions.",
            "Engineering/AI lead: owns access controls, provider failures, grounded-output tests and incident response.",
            "Independent CA/legal reviewer: checks a pilot sample against source records; does not provide legal representation.",
            "Human support owner: handles distress, accessibility, disputed OCR, AI complaints and safe hand-off.",
        ],
        "interaction_rules": [
            "Acknowledge stress in calm, non-judgmental language; never imply guilt or blame.",
            "Do not use urgency, fear or the freeze event to sell credit, insurance or savings.",
            "Offer human review when the notice is unclear, sources conflict, the user is distressed, or the AI fails.",
            "Keep a documented route to report inaccurate content and suspend unsafe features.",
        ],
        "quality_gates": [
            "Zero material fabricated case facts in the pilot; one such event pauses the affected workflow.",
            "Measure source attribution, OCR corrections, language quality, abandonment, complaints and human escalation.",
            "Test prompt injection in uploaded evidence, disparate outcomes across languages, and non-accusatory tone before launch.",
        ],
    },
    "five_year_roadmap": [
        {"year": "Year 1 · prove the need", "focus": "45-day, 30-merchant Bengaluru/Mysuru pilot; source-verified case files; no live integration. Establish payment-record needs using demo data only.", "gate": "At least 21/30 complete within 30 minutes and no material fabricated facts; otherwise redesign/stop."},
        {"year": "Year 2 · validate safe operations", "focus": "Permissioned research across the three segments; privacy/security design; cost and paid-price tests. Validate approved payment-context use; map credit, insurance and savings needs without offering them.", "gate": "Written approvals, measured cohort/incidence, reviewer process and unit-cost evidence before a live channel; partner and compliance review before any adjacent product."},
        {"year": "Year 3 · controlled release", "focus": "One approved market/channel; small opt-in rollout; human escalation; no cross-sell in the distress flow. Keep the trust layer focused on approved payments context and case preparation.", "gate": "Meet accuracy, complaint, language, security and support-cost thresholds for two consecutive review periods; no financial-product expansion without separate approval."},
        {"year": "Year 4 · measured expansion", "focus": "Expand only the proven segment/channel; test a second segment separately; formalise support and partner controls. If user research warrants, test separate opt-in credit referrals via an RBI-regulated lender, insurance via licensed routes, and savings via an authorised bank.", "gate": "Positive contribution trend, partner permissions, suitability/disclosure review and no deterioration in safety or user outcomes; each module must pass independently."},
        {"year": "Year 5 · scale or stop", "focus": "Scenario target 10,000–30,000 paid accounts only if reach and conversion are evidenced; consider additional regions. Scale validated payments/support and partner-led credit, insurance and savings as separate modules.", "gate": "Sustainable unit economics, cumulative funding plan, independent safety review and user benefit before scale; stop any module that fails its gates."},
    ],
    "bfsi_ecosystem_principle": (
        "Build trust first through approved merchant-payments context and case support. Only then consider "
        "separate, opt-in journeys to authorised lenders, licensed insurance distributors/insurers, and "
        "authorised banks. Never make freeze or grievance assistance conditional on another product."
    ),
    "tradeoffs": [
        {"component": "AI notice explanation and drafting", "benefit": "Makes complex text and next steps easier to understand in the user's language.", "downside": "Can hallucinate or mistranslate high-stakes instructions.", "control": "Source labels, unknowns, merchant review, independent audit and human hand-off."},
        {"component": "OCR and evidence matching", "benefit": "Reduces manual copying and brings bills/records together.", "downside": "Poor scans and approximate matches can mislead.", "control": "Editable fields, visible match basis, no claim of innocence, and stop on ambiguous matches."},
        {"component": "Paytm support distribution", "benefit": "Could meet merchants in a familiar support journey.", "downside": "No approval or access is confirmed; perceived endorsement creates risk.", "control": "Permissioned placement, explicit scope, no release promise and measured opt-in."},
        {"component": "Optional ₹49 subscription", "benefit": "Simple price hypothesis for a paid-service experiment.", "downside": "Willingness to pay and retention are unknown; small ARPU may not cover support.", "control": "Keep essential case help free; test price and unit economics before launch."},
        {"component": "External AI APIs and voice", "benefit": "Access to capable multilingual models without training a foundation model.", "downside": "Provider outage, data egress, cost and language quality are dependencies.", "control": "Consent, minimisation, approved terms, safe failure, usage caps and no raw-audio retention by this prototype."},
    ],
    "why_paytm": [
        {
            "advantage": "Distribution",
            "basis": "Could be opened from the existing merchant-support journey, subject to Paytm approval and integration.",
        },
        {
            "advantage": "Timestamped payment context",
            "basis": (
                "With merchant consent and approved access, a timestamped QR/Soundbox payment record could anchor "
                "the event chronology beside the merchant's invoice and notice. It is a record to compare, not proof "
                "of a sale, document authenticity, or the bank's decision."
            ),
        },
        {
            "advantage": "Trust at the hardest moment",
            "basis": (
                "Hypothesis to test: a clear, source-linked case journey can make merchant support more useful "
                "when money is restricted; retention impact is not yet proven."
            ),
        },
    ],
    "bfsi_bundle": {
        "segment": "Small employers with 1–5 workers who rely mainly on UPI; partner products are future options, not pilot offers.",
        "payments": {
            "role": "Merchant UPI QR/Soundbox collections and existing merchant payment services.",
            "prototype_status": "Demo records only; no Paytm payment rail connection.",
        },
        "grievance_and_trust": {
            "role": "AI notice explanation, voice/chat assistance, evidence matching, and merchant-reviewed case preparation.",
            "prototype_status": "Working simulated prototype; not a bank or authority submission channel.",
        },
        "credit": {
            "role": "Optional working-capital referral only if useful to the merchant.",
            "route": "Authorised RBI-regulated bank/NBFC lender; lender owns underwriting, disclosures, and decision.",
            "prototype_status": "Not offered or originated.",
        },
        "insurance": {
            "role": "Optional shop, stock, or staff cover only with explicit separate consent and suitability disclosures.",
            "route": (
                "Potentially through Paytm's IRDAI-licensed broking entity and appointed insurers, only after "
                "confirming the entity's current licence, product permissions, insurer appointments, and distribution approvals."
            ),
            "prototype_status": "Not offered or sold.",
        },
        "savings": {
            "role": "Optional savings/deposit only through an authorised bank; no unlicensed wallet or implied deposit.",
            "route": (
                "RBI-authorised deposit-taking bank for deposits. A securities/investment product, if ever considered, "
                "would require an appropriately SEBI-registered route."
            ),
            "prototype_status": "No savings product offered.",
        },
    },
    "regulatory": {
        "product_scope": (
            "Merchant support and document-preparation software only. It does not hold funds, decide disputes, "
            "promise release, lend, sell insurance, or submit a complaint as an authority."
        ),
        "upi_and_payments": (
            "Any live UPI/Soundbox access requires Paytm and relevant authorised acquiring/settlement partners' "
            "approval, data-sharing terms, and applicable NPCI/RBI requirements. This prototype has no such integration."
        ),
        "holds_and_grievances": (
            "A bank and competent investigating authority control freeze/lien decisions. The proposed case file "
            "is reviewed by the merchant and routed only through an approved bank/Paytm merchant-support process."
        ),
        "credit_insurance_savings": (
            "No partner product is offered in this prototype or pilot. Any future credit must use an authorised "
            "RBI-regulated lender; insurance needs confirmed IRDAI permissions and insurer appointments; deposits "
            "must be through an authorised bank. SEBI applies only if a securities/investment product is proposed."
        ),
        "dpdp_and_voice": (
            "Prototype records purpose-limited consent and supports withdrawal to stop future AI/document processing. "
            "Production requires a reviewed notice, data minimisation, retention/deletion schedule, grievance contact, "
            "processor agreements, security controls, and separate informed consent before voice capture or external "
            "speech processing. This prototype alone is not a legal-compliance certification."
        ),
        "cross_border": "Out of scope; no cross-border payments or services are proposed.",
        "launch_gate": (
            "Legal/compliance review must confirm the then-current RBI, NPCI, IRDAI, SEBI (if applicable), "
            "DPDP, Paytm licence, and partner requirements before any live launch."
        ),
    },
    "pilot": {
        "duration_days": 45,
        "geography": "Bengaluru and Mysuru",
        "participants": 30,
        "recruitment": (
            "Recruit merchants who have experienced a hold/freeze, with informed consent. If 30 cannot be recruited "
            "within the pilot window, treat incidence/recruitment as an unresolved feasibility risk."
        ),
        "plan_b": (
            "If 30 affected merchants cannot be recruited, switch to a desk-based workflow test using 30 anonymised "
            "case files only if a qualified reviewer can lawfully provide them. Test extraction, source links, and "
            "reviewer agreement—not merchant outcomes, adoption, hold incidence, or willingness to pay. If suitable "
            "files are unavailable, pause and report recruitment as infeasible rather than substitute simulated facts."
        ),
        "data": "Consented or properly anonymised records; no live Paytm integration in this pilot.",
        "primary_metric": {
            "name": "Source-verified case file completed within 30 minutes",
            "definition": (
                "Share of participating merchants who create a case file within 30 minutes without staff help. "
                "An independent CA/legal reviewer checks each material fact against its notice, payment, or merchant "
                "source and confirms that unknowns are not presented as facts."
            ),
            "pass": "At least 70% (21 of 30 participants).",
            "kill_or_redesign": "Below 70% (fewer than 21 of 30) or any material fabricated case fact.",
        },
        "estimated_budget_inr": 60000,
        "budget_breakdown_inr": {
            "AI_and_voice_testing": 15000,
            "merchant_participation": 15000,
            "independent_CA_or_legal_review": 20000,
            "outreach": 10000,
        },
        "budget_note": (
            "Planning estimate for 45-day validation/pilot operations, not the full product build or production launch. "
            "Existing prototype engineering time is in-kind/not costed; excludes team salaries and requires quotes."
        ),
        "outcome_not_used": "Account unfreezing is not a success metric because the product cannot control that decision.",
    },
    "risks_and_controls": [
        {
            "risk": "AI invents or misstates a notice fact or legal instruction.",
            "control": "Use source-grounded prompts, show source facts and uncertainty, require merchant review, and independently audit pilot files.",
        },
        {
            "risk": "Risk score is misunderstood as a fraud accusation.",
            "control": "Label scores as heuristics/review prompts, show contributing factors, and never describe them as confirmed fraud.",
        },
        {
            "risk": "Sensitive financial or voice data is processed without informed consent.",
            "control": "Purpose-limited consent, separate voice consent, data minimisation, retention/deletion policy, and approved processors before launch.",
        },
        {
            "risk": "Merchant expects Paytm to unfreeze the account.",
            "control": "Repeat that only the bank/authority decides; case file preparation is not a resolution guarantee.",
        },
        {
            "risk": "Distress, blame or an upsell damages merchant trust.",
            "control": "Use calm non-accusatory language, keep essential help free, prohibit distress-time cross-sell, and offer human escalation.",
        },
        {
            "risk": "Prompt injection or malicious content in an uploaded notice manipulates the AI.",
            "control": "Treat OCR and uploaded text as untrusted evidence, restrict tools to merchant-scoped reads, and test adversarial documents before launch.",
        },
        {
            "risk": "Market size, hold incidence, or willingness to pay is wrong.",
            "control": "Validate eligible cohort and incidence with Paytm; test pricing separately from the free grievance journey.",
        },
    ],
    "financial_model": _build_financial_model(),
    "open_dependencies": [
        "Paytm approval, distribution surface, API access, and data-sharing permissions.",
        "Paytm-validated target cohort, subscription-merchant figures, and freeze/hold incidence data.",
        "Current RBI/NPCI and police hold/grievance procedures confirmed with qualified counsel.",
        "Confirmed named licensed partners and current permissions for any future regulated product route.",
        "Production AI provider approval, quality evaluation, and safe-failure thresholds.",
        "Pilot recruitment, independent reviewer, data-retention policy, and operational grievance contact.",
    ],
}


def get_pitch() -> dict:
    return PITCH
