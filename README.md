# Freeze Shield — Paytm for Business Feature Prototype

**Tagline:** *"Know what's known. See what's missing. Prepare your response."*

Built for the **Paytm Build for India AI Hackathon – Bengaluru Finale**.

Freeze Shield is a **proposed feature inside Paytm for Business**, not a new Paytm-like payments app. This repository is a standalone web prototype of that feature; it is not embedded in Paytm and has no live Paytm, UPI, Soundbox, bank, or police integration.

The AI Case Officer is the proposed core job: explain a bank notice in plain language, guide the merchant by voice/chat in English, Hindi, or Kannada, and draft a source-grounded case response for merchant review. Its signature mechanic is the **Proof-to-Reply Map**: connect notice facts to a payment and the merchant's evidence, show matches and unknowns, then draft for merchant review. OCR and transaction risk scoring support that work; the current risk score is an explainable heuristic, not an AI fraud decision.

> **Important Scope & Limitations:** Freeze Shield cannot unfreeze a bank account or override an investigation. Only banks and investigating authorities make those decisions. All Paytm transactions, Soundbox records, bank notices, and external submission statuses in this prototype are simulated demo data.

---

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS v4, Recharts, Lucide React
- **Backend:** Python 3.10+, FastAPI, SQLAlchemy, Pydantic, SQLite (PostgreSQL-ready)
- **OCR & PDF:** PyMuPDF (`fitz`), RapidOCR (`rapidocr-onnxruntime`), ReportLab
- **AI Providers:** Groq-first, Gemini-fallback REST APIs with provider-native tool calling for live merchant-scoped case, transaction, notice, missing-document, and evidence lookups

## Architecture & hosting boundary

The working prototype is a local-development architecture: React/TypeScript in the browser, a FastAPI/Python API, SQLite and local demo uploads. OCR and deterministic evidence matching run in the backend. For freeze notices, a configured AI provider may normalize structured fields only when it supplies an exact supporting OCR quote; otherwise the local OCR extraction remains authoritative. The AI Case Officer calls configured external Groq/Gemini APIs over HTTPS; therefore, when AI is enabled, consented text leaves the local backend for that provider. The current model defaults are `openai/gpt-oss-120b` on Groq and `gemini-4-hydrogen` on Gemini; environment settings can change them.

The case study's **production architecture is a proposal, not a deployment**. Its costing reference is an India-region AWS candidate (ECS Fargate, managed PostgreSQL/RDS, encrypted S3, KMS and CloudWatch). Paytm's approved cloud and security requirements take precedence. No AWS account, cloud deployment, Paytm API, payment rail, bank submission, or provider/legal approval is claimed. Before real data is used, confirm the hosting owner and region, access model, encryption and key ownership, retention/deletion, provider processing terms, incident response, and all required security/legal reviews.

## Market and financial scenarios

The Product Case Study and downloadable pitch materials use one shared source in `backend/app/services/pitch.py`. They separate the proposal-attributed merchant ceiling from an assumption-based SAM filter, a five-year reach-to-paid SOM funnel, and 12/24-month capture scenarios aligned to the existing Year 1–2 paid-account model; required reach is derived from the same untested paid-conversion range. The roadmap stages a possible trust ecosystem from approved payments context and case support toward separately consented, partner-led credit, insurance, and savings only after regulatory, user-outcome, and economic gates. The report also shows one-time build hardening, pilot cost (separately), five-year operating scenarios, unit-cost assumptions, and the break-even threshold. These are sensitivity scenarios—not Paytm data, supplier quotations, validated willingness-to-pay, or forecasts. The base subscription-only case does **not** break even within five years; do not present the high case as a guaranteed outcome.

ReGenerate the PowerPoint, detailed Word case study and presenter-script PDF from the shared pitch data (the pitch and case study v2 deliverables are regenerated in place):

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r tools\requirements-pitch-docs.txt
.\backend\.venv\Scripts\python.exe tools\generate_pitch_materials.py
```

Outputs are written to the project root. Confirm the market/source caveats and model assumptions before presenting; update `backend/app/services/pitch.py` first so the app and documents remain aligned.

---

## Installation & Running in VS Code

### 1. Environment Variables
Copy `.env.example` to `backend/.env` and set at least one valid provider key. The default order tries Groq's tool-capable `openai/gpt-oss-120b` model first and falls back to Gemini:
```powershell
if (-not (Test-Path backend\.env)) { Copy-Item .env.example backend\.env }
```
The AI Case Officer and AI case summary/draft require a configured provider; they try providers in `AI_PROVIDER_ORDER` and report a clear error if all configured providers fail. Freeze-notice analysis keeps OCR/field extraction available without a provider and shows an explicitly labelled local, evidence-only explanation; that fallback is not an AI response. The narrow account-release safety response is fixed, non-AI guidance: it does not guess why a bank acted, list unverified requirements, or claim to submit anything. Deterministic evidence matching remains available independently. Automated tests may stub provider responses. In `ENVIRONMENT=production`, the backend also requires a non-default secret, does not seed fictional demo users, and fails closed when no configured AI provider is available.

The Case Officer retains messages per selected case and can call backend tools to retrieve case documents and OCR fields, search the merchant's transactions, compare uploaded evidence with a transaction using the existing deterministic matcher, and identify gaps against notice requirements and the case checklist. Tool results are restricted to the authenticated merchant and cite database/document source identifiers. Choose English, Hindi, or Kannada in the existing language selector. Configure a provider key and internet access before testing AI chat or case drafts; those functions stop clearly without a provider. Freeze notices still receive OCR and an explicitly labelled local, evidence-only explanation.

Before AI chat, document upload/analysis, or AI case summaries, merchants must consent to sending relevant chat, case/transaction records, and extracted document text to configured Gemini and/or Groq providers, including fallback providers. Existing users with older consent are prompted to renew it; AI processing is blocked until then. Check provider terms and configure data-retention practices appropriately before handling real merchant data. Keep API keys only in local environment configuration; never put credentials in `.env.example`.

### 2. Backend Setup & Run
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8001
```
API docs will be available at `http://127.0.0.1:8001/docs`.

### 3. Frontend Setup & Run
Open a second terminal in VS Code:
```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```
Open `http://127.0.0.1:5173` in your browser. The Vite development proxy is configured for backend port `8001`.

### 4. Run Automated End-to-End Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

---

## Demo Login Credentials

- **Merchant (Meena Stores):** `meena@meenastores.in` / `Meena@2026`
- **Admin Operations:** `admin@freezeshield.in` / `Admin@2026`

Sample fictional demo documents for testing OCR & Evidence Matching are located in `sample_docs/` and can also be downloaded directly inside the UI.

## Proposal assumptions and launch requirements

The in-app **Product Case Study** states the target cohort, BFSI bundle, partner/regulatory routes, pilot metric, risks, and market/business-case calculations. Market size, hold incidence, capture, and pricing are explicitly planning assumptions—not verified Paytm data or forecasts. The pilot has not been run, and the sample customer, transaction, notice, and case data are fictional.

Before any real-user launch, Paytm distribution and data access, licensed partners, legal/compliance review, production AI quality, data retention/deletion policy, voice-processing consent, security controls, and a real grievance/support route must be confirmed. Consent withdrawal stops new AI-assisted processing but does not delete already stored prototype case data. This prototype is not a legal-compliance certification.
