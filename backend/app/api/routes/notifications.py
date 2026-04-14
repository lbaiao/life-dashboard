from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import DeviceToken, User, UserNotificationPreference
from app.schemas.common import (
    DeviceTokenCreate,
    NotificationPreferenceRead,
    NotificationPreferenceUpdate,
)

router = APIRouter(tags=["notifications"])


@router.post("/devices/register-push-token")
def register_push_token(payload: DeviceTokenCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    token = db.scalar(select(DeviceToken).where(DeviceToken.token == payload.token))
    if token:
        token.user_id = user.id
        token.active = True
    else:
        db.add(DeviceToken(user_id=user.id, provider=payload.provider, token=payload.token))
    db.commit()
    return {"status": "ok"}


@router.get("/notification-preferences", response_model=NotificationPreferenceRead)
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> NotificationPreferenceRead:
    prefs = db.scalar(select(UserNotificationPreference).where(UserNotificationPreference.user_id == user.id))
    return NotificationPreferenceRead.model_validate(prefs)


@router.patch("/notification-preferences", response_model=NotificationPreferenceRead)
def patch_preferences(
    payload: NotificationPreferenceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationPreferenceRead:
    prefs = db.scalar(select(UserNotificationPreference).where(UserNotificationPreference.user_id == user.id))
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, key, value)
    db.commit()
    db.refresh(prefs)
    return NotificationPreferenceRead.model_validate(prefs)
