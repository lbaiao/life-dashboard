from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserUpdateRequest
from app.schemas.common import UserAuthResponse, UserRead
from app.services.auth_service import login_user, register_user, update_user_profile

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserAuthResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserAuthResponse:
    user, token = register_user(db, payload)
    return UserAuthResponse(user=UserRead.model_validate(user), auth_token=token)


@router.post("/login", response_model=UserAuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> UserAuthResponse:
    user, token = login_user(db, payload)
    return UserAuthResponse(user=UserRead.model_validate(user), auth_token=token)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(user)


@router.patch("/me", response_model=UserRead)
def patch_me(payload: UserUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserRead:
    return UserRead.model_validate(update_user_profile(db, user, payload))
