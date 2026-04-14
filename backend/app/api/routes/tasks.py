from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import TaskEventType, TaskStatus, User
from app.schemas.common import SnoozeRequest, TaskInstanceRead, TodayTasksResponse
from app.services.scheduling_service import generate_tasks_for_user
from app.services.task_service import list_today_tasks, list_upcoming_tasks, mutate_task_status, snooze_task

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/today", response_model=TodayTasksResponse)
def get_today(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TodayTasksResponse:
    generate_tasks_for_user(db, user)
    today, overdue = list_today_tasks(db, user)
    return TodayTasksResponse(
        today=[TaskInstanceRead.model_validate(task) for task in today],
        overdue=[TaskInstanceRead.model_validate(task) for task in overdue],
    )


@router.get("/upcoming", response_model=list[TaskInstanceRead])
def get_upcoming(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[TaskInstanceRead]:
    generate_tasks_for_user(db, user)
    return [TaskInstanceRead.model_validate(task) for task in list_upcoming_tasks(db, user)]


@router.patch("/{task_id}/complete", response_model=TaskInstanceRead)
def complete_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskInstanceRead:
    return TaskInstanceRead.model_validate(mutate_task_status(db, user, task_id, TaskStatus.completed, TaskEventType.completed))


@router.patch("/{task_id}/skip", response_model=TaskInstanceRead)
def skip_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskInstanceRead:
    return TaskInstanceRead.model_validate(mutate_task_status(db, user, task_id, TaskStatus.skipped, TaskEventType.skipped))


@router.patch("/{task_id}/snooze", response_model=TaskInstanceRead)
def patch_snooze(task_id: str, payload: SnoozeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TaskInstanceRead:
    return TaskInstanceRead.model_validate(snooze_task(db, user, task_id, payload.until))
