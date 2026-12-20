import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    AI_PROVIDER_CONSENT_MARKER,
    create_access_token,
    get_current_user,
    get_password_hash,
    mask_account_number,
    verify_password,
)
from app.models.models import Merchant, User
from app.schemas.schemas import (
    ConsentRequest,
    LoginRequest,
    MerchantOut,
    RegisterRequest,
    TokenResponse,
    VoiceConsentRequest,
)
from app.services.seed_service import seed_demo_data

router = APIRouter(prefix="/api", tags=["Auth & Demo"])


def _user_payload(user: User) -> dict:
    merchant_data = (
        MerchantOut.model_validate(user.merchant).model_dump()
        if user.merchant
        else None
    )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "dpdp_consent_at": user.dpdp_consent_at.isoformat() if user.dpdp_consent_at else None,
        "dpdp_purpose": user.dpdp_purpose,
        "voice_consent_at": user.voice_consent_at.isoformat() if user.voice_consent_at else None,
        "voice_consent_purpose": user.voice_consent_purpose,
        "merchant": merchant_data,
    }


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(data={"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=_user_payload(user))


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists",
        )

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=get_password_hash(payload.password),
        role="merchant",
        preferred_language="en",
        is_active=True,
    )
    db.add(user)
    db.flush()

    slug = re.sub(r"[^a-z0-9]", "", payload.business_name.lower())[:20] or "merchant"
    upi_id = (payload.upi_id or "").strip() or f"{slug}@paytm"
    masked_acct = mask_account_number(payload.account_number.strip()) or "XXXX"

    merchant = Merchant(
        user_id=user.id,
        business_name=payload.business_name.strip(),
        owner_name=payload.full_name.strip(),
        category=payload.category.strip(),
        phone=payload.phone.strip(),
        email=email,
        address=payload.address.strip(),
        city=payload.city.strip(),
        state=payload.state.strip(),
        gstin=payload.gstin.strip() if payload.gstin else None,
        masked_bank_account=masked_acct,
        bank_name=payload.bank_name.strip(),
        upi_id=upi_id,
        avg_ticket_size=payload.avg_ticket_size,
        daily_avg_txns=payload.daily_avg_txns,
    )
    db.add(merchant)
    db.flush()

    db.commit()
    db.refresh(user)
    db.refresh(merchant)

    token = create_access_token(data={"sub": str(user.id), "role": user.role})
    merchant_data = MerchantOut.model_validate(merchant).model_dump()
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "preferred_language": user.preferred_language,
            "dpdp_consent_at": None,
            "dpdp_purpose": None,
            "voice_consent_at": None,
            "voice_consent_purpose": None,
            "merchant": merchant_data,
        },
    )


@router.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    merchant_data = (
        MerchantOut.model_validate(current_user.merchant).model_dump()
        if current_user.merchant
        else None
    )
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "preferred_language": current_user.preferred_language,
        "dpdp_consent_at": current_user.dpdp_consent_at.isoformat() if current_user.dpdp_consent_at else None,
        "dpdp_purpose": current_user.dpdp_purpose,
        "voice_consent_at": current_user.voice_consent_at.isoformat() if current_user.voice_consent_at else None,
        "voice_consent_purpose": current_user.voice_consent_purpose,
        "merchant": merchant_data,
    }


@router.post("/auth/language")
def set_language(
    language: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if language not in ("en", "hi", "kn"):
        raise HTTPException(status_code=400, detail="Unsupported language")
    current_user.preferred_language = language
    db.commit()
    return {"preferred_language": language}


@router.post("/auth/consent")
def record_consent(
    payload: ConsentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.accepted:
        raise HTTPException(status_code=400, detail="Consent must be accepted to enable Freeze Shield processing.")
    purpose = payload.purpose.strip()
    if not purpose:
        raise HTTPException(status_code=400, detail="A purpose for data use is required.")
    if AI_PROVIDER_CONSENT_MARKER not in purpose:
        raise HTTPException(
            status_code=400,
            detail=(
                "Consent must disclose processing by configured Gemini and/or Groq providers, "
                "including fallback."
            ),
        )
    current_user.dpdp_consent_at = datetime.now(timezone.utc)
    current_user.dpdp_purpose = purpose
    db.commit()
    db.refresh(current_user)
    return {
        "dpdp_consent_at": current_user.dpdp_consent_at.isoformat(),
        "dpdp_purpose": current_user.dpdp_purpose,
    }


@router.post("/auth/withdraw-consent")
def withdraw_consent(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.dpdp_consent_at = None
    current_user.dpdp_purpose = None
    current_user.voice_consent_at = None
    current_user.voice_consent_purpose = None
    db.commit()
    return {
        "dpdp_consent_at": None,
        "dpdp_purpose": None,
        "voice_consent_at": None,
        "voice_consent_purpose": None,
    }


@router.post("/auth/voice-consent")
def record_voice_consent(
    payload: VoiceConsentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.dpdp_consent_at:
        raise HTTPException(status_code=403, detail="General case-processing consent is required first.")
    if not payload.accepted:
        raise HTTPException(status_code=400, detail="Voice consent was not accepted.")
    purpose = payload.purpose.strip()
    if not purpose:
        raise HTTPException(status_code=400, detail="A voice-processing purpose is required.")
    current_user.voice_consent_at = datetime.now(timezone.utc)
    current_user.voice_consent_purpose = purpose
    db.commit()
    db.refresh(current_user)
    return {
        "voice_consent_at": current_user.voice_consent_at.isoformat(),
        "voice_consent_purpose": current_user.voice_consent_purpose,
    }


@router.post("/demo/reset")
def reset_demo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Resets the database to the clean Meena Stores & Admin demo scenario."""
    seed_demo_data(db, force_reset=True)
    return {"status": "ok", "message": "Demo data reset to initial Meena Stores state."}
