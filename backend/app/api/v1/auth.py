from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_token, get_password_hash, verify_password
from app.db import get_db
from app.models import User, UserRole, UserStatus
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.username == payload.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="Username already exists")

    user = User(
        username=payload.username,
        password_hash=get_password_hash(payload.password),
        role=UserRole.USER,
        status=UserStatus.PENDING,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if user.status != UserStatus.APPROVED:
        raise HTTPException(status_code=403, detail=f"User status is {user.status.value}")

    subject = str(user.id)
    return TokenResponse(
        access_token=create_token(subject, settings.access_token_expire_minutes),
        refresh_token=create_token(subject, settings.refresh_token_expire_minutes),
    )


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/refresh", response_model=TokenResponse)
def refresh(current_user: User = Depends(get_current_user)):
    subject = str(current_user.id)
    return TokenResponse(
        access_token=create_token(subject, settings.access_token_expire_minutes),
        refresh_token=create_token(subject, settings.refresh_token_expire_minutes),
    )


@router.post("/logout")
def logout():
    return {"ok": True}
