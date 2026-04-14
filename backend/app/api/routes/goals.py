from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import User
from app.schemas.common import GoalCreate, GoalRead, GoalUpdate
from app.services.task_service import create_goal, list_goals, update_goal

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalRead])
def get_goals(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[GoalRead]:
    return [GoalRead.model_validate(goal) for goal in list_goals(db, user)]


@router.post("", response_model=GoalRead)
def post_goal(payload: GoalCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> GoalRead:
    return GoalRead.model_validate(create_goal(db, user, payload.title, payload.description))


@router.patch("/{goal_id}", response_model=GoalRead)
def patch_goal(goal_id: str, payload: GoalUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> GoalRead:
    return GoalRead.model_validate(update_goal(db, user, goal_id, payload.model_dump(exclude_unset=True)))
