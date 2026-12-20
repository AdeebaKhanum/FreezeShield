import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, ensure_sqlite_columns
from app.services.pitch import get_pitch
from app.core.security import rate_limiter
from app.routers import admin, assistant, auth, cases, documents, merchant
from app.services.seed_service import seed_demo_data
from app.services.ai_service import AIProviderUnavailable, configured_ai_providers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.ENVIRONMENT.lower().strip() == "production":
        secret_key = settings.SECRET_KEY.strip().lower()
        if (
            len(settings.SECRET_KEY) < 32
            or "change-this" in secret_key
            or "dev-secret" in secret_key
            or "placeholder" in secret_key
        ):
            raise RuntimeError("Set a unique secret of at least 32 characters before starting in production.")
        if settings.DATABASE_URL.lower().startswith("sqlite:"):
            raise RuntimeError("Production requires a configured managed database; SQLite is for demo use only.")
        try:
            configured_ai_providers()
        except AIProviderUnavailable as exc:
            raise RuntimeError(
                "Production requires a configured Gemini or Groq AI provider."
            ) from exc
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_columns()
    if settings.ENVIRONMENT.lower().strip() != "production":
        db = SessionLocal()
        try:
            seed_demo_data(db, force_reset=False)
        finally:
            db.close()
    yield


app = FastAPI(
    title="Freeze Shield API",
    description="Paytm for Business add-on: AI case officer for bank freeze/lien grievances",
    version="2.0.0",
    lifespan=lifespan,
    dependencies=[Depends(rate_limiter.check)],
)


@app.exception_handler(AIProviderUnavailable)
async def ai_provider_unavailable_handler(request: Request, exc: AIProviderUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(merchant.router)
app.include_router(documents.router)
app.include_router(cases.router)
app.include_router(assistant.router)
app.include_router(admin.router)


@app.get("/api/health")
def health():
    order = [provider.strip().lower() for provider in settings.AI_PROVIDER_ORDER.split(",")]
    provider_details = []
    for provider in order:
        if provider == "groq":
            configured = bool(settings.GROQ_API_KEY)
            model = settings.GROQ_MODEL
        elif provider == "gemini":
            configured = bool(settings.GEMINI_API_KEY)
            model = settings.GEMINI_MODEL
        else:
            configured = False
            model = "unsupported"
        provider_details.append(
            f"{provider} ({model}; {'configured' if configured else 'no key'})"
        )
    ai_mode = " -> ".join(provider_details) or "not configured"
    ai_provider_ready = any(
        (provider == "groq" and settings.GROQ_API_KEY)
        or (provider == "gemini" and settings.GEMINI_API_KEY)
        for provider in order
    )
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "ai_mode": ai_mode,
        "product_surface": "paytm_for_business_addon",
        "ai_is_core": True,
        "product_concept_ai_is_core": True,
        "ai_provider_ready": ai_provider_ready,
        "production_ai_configured": ai_provider_ready,
    }


@app.get("/api/pitch")
def pitch_case_study():
    return get_pitch()


FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
