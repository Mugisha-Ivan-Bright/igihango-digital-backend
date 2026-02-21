from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import hash_password, verify_password, create_access_token, get_current_user
from ..database import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=schemas.TokenResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.national_id == payload.national_id,
        models.User.is_active == True
    ).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.id, "role": user.role.value})

    return schemas.TokenResponse(
        access_token=token,
        user=schemas.UserOut(
            id=user.id,
            national_id=user.national_id,
            full_name=user.full_name,
            role=user.role,
            sector_id=user.sector_id,
            sector_name=user.sector.name if user.sector else None,
            phone=user.phone,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
        )
    )


@router.post("/biometric/register")
def register_biometric(
    payload: schemas.BiometricRegisterRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Store biometric token for the authenticated user (device-side fingerprint)."""
    current_user.biometric_token = payload.biometric_token
    db.commit()
    return {"message": "Biometric registered successfully"}


@router.post("/biometric/login", response_model=schemas.TokenResponse)
def biometric_login(payload: schemas.BiometricLoginRequest, db: Session = Depends(get_db)):
    """Login using national_id + device biometric token."""
    user = db.query(models.User).filter(
        models.User.national_id == payload.national_id,
        models.User.is_active == True
    ).first()

    if not user or user.biometric_token != payload.biometric_token:
        raise HTTPException(status_code=401, detail="Biometric verification failed")

    token = create_access_token({"sub": user.id, "role": user.role.value})

    return schemas.TokenResponse(
        access_token=token,
        user=schemas.UserOut(
            id=user.id,
            national_id=user.national_id,
            full_name=user.full_name,
            role=user.role,
            sector_id=user.sector_id,
            sector_name=user.sector.name if user.sector else None,
            phone=user.phone,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
        )
    )


@router.get("/me", response_model=schemas.UserOut)
def get_me(current_user: models.User = Depends(get_current_user)):
    return schemas.UserOut(
        id=current_user.id,
        national_id=current_user.national_id,
        full_name=current_user.full_name,
        role=current_user.role,
        sector_id=current_user.sector_id,
        sector_name=current_user.sector.name if current_user.sector else None,
        phone=current_user.phone,
        avatar_url=current_user.avatar_url,
        is_active=current_user.is_active,
    )
