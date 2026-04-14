from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import User
from app.schemas.common import TaskTemplateCreate, TaskTemplateRead, TaskTemplateUpdate
from app.services.task_service import create_template, list_templates, update_template

router = APIRouter(prefix="/task-templates", tags=["task-templates"])


@router.get("", response_model=list[TaskTemplateRead])
def get_templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[TaskTemplateRead]:
    return [TaskTemplateRead.model_validate(item) for item in list_templates(db, user)]


@router.post("", response_model=TaskTemplateRead)
def post_template(payload: TaskTemplateCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskTemplateRead:
    return TaskTemplateRead.model_validate(create_template(db, user, payload.model_dump()))


@router.patch("/{template_id}", response_model=TaskTemplateRead)
def patch_template(template_id: str, payload: TaskTemplateUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskTemplateRead:
    return TaskTemplateRead.model_validate(update_template(db, user, template_id, payload.model_dump(exclude_unset=True)))


@router.post("/{template_id}/pause", response_model=TaskTemplateRead)
def pause_template(template_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskTemplateRead:
    return TaskTemplateRead.model_validate(update_template(db, user, template_id, {"active": False}))


@router.post("/{template_id}/resume", response_model=TaskTemplateRead)
def resume_template(template_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskTemplateRead:
    return TaskTemplateRead.model_validate(update_template(db, user, template_id, {"active": True}))
