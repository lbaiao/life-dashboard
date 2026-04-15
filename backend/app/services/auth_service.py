from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.models import User, UserNotificationPreference
from app.schemas.auth import LoginRequest, RegisterRequest, UserUpdateRequest


def _validate_timezone(timezone_name: str) -> str:
    try:
        ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid timezone") from exc
    return timezone_name


def register_user(db: Session, payload: RegisterRequest) -> tuple[User, str]:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(email=payload.email, password_hash=hash_password(payload.password), timezone=_validate_timezone(payload.timezone))
    db.add(user)
    db.flush()
    db.add(UserNotificationPreference(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user, create_access_token(user.id)


def login_user(db: Session, payload: LoginRequest) -> tuple[User, str]:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return user, create_access_token(user.id)


def update_user_profile(db: Session, user: User, payload: UserUpdateRequest) -> User:
    user.timezone = _validate_timezone(payload.timezone)
    db.commit()
    db.refresh(user)
    return user
