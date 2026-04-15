import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.models import (
    CreatedSource,
    Goal,
    GoalStatus,
    Reminder,
    ReminderStatus,
    TaskEvent,
    TaskEventType,
    TaskInstance,
    TaskStatus,
    TaskTemplate,
    TaskType,
    User,
)

WINDOWS = {
    "morning": (8, 0),
    "afternoon": (13, 0),
    "evening": (18, 0),
    "anytime": (10, 0),
}


def validate_recurrence(task_type: TaskType, recurrence_rule: dict | None) -> None:
    if task_type == TaskType.recurring and not recurrence_rule:
        raise HTTPException(status_code=400, detail="Recurring templates require recurrence_rule_json")
    if not recurrence_rule:
        return
    rule_type = recurrence_rule.get("type")
    if rule_type == "weekly_count" and not isinstance(recurrence_rule.get("times_per_week"), int):
        raise HTTPException(status_code=400, detail="weekly_count recurrence requires times_per_week")
    if rule_type == "specific_days" and not recurrence_rule.get("days"):
        raise HTTPException(status_code=400, detail="specific_days recurrence requires days")


def _normalize_reference(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", value.lower())
    return " ".join(cleaned.split())


def _reference_score(reference: str, candidate: str) -> tuple[int, int]:
    normalized_ref = _normalize_reference(reference)
    normalized_candidate = _normalize_reference(candidate)
    if normalized_ref == normalized_candidate:
        return (3, len(normalized_candidate))
    ref_tokens = set(normalized_ref.split())
    candidate_tokens = set(normalized_candidate.split())
    overlap = len(ref_tokens & candidate_tokens)
    if overlap == len(ref_tokens) and overlap > 0:
        return (2, overlap)
    if overlap > 0:
        return (1, overlap)
    return (0, 0)


def create_goal(db: Session, user: User, title: str, description: str | None = None) -> Goal:
    goal = Goal(user_id=user.id, title=title, description=description, status=GoalStatus.active)
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def list_goals(db: Session, user: User) -> list[Goal]:
    return list(db.scalars(select(Goal).where(Goal.user_id == user.id).order_by(Goal.created_at.desc())))


def update_goal(db: Session, user: User, goal_id: str, updates: dict) -> Goal:
    goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.user_id == user.id))
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    for key, value in updates.items():
        if value is not None:
            setattr(goal, key, value)
    db.commit()
    db.refresh(goal)
    return goal


def create_template(db: Session, user: User, payload: dict) -> TaskTemplate:
    validate_recurrence(payload["task_type"], payload.get("recurrence_rule_json"))
    template = TaskTemplate(
        user_id=user.id,
        title=payload["title"],
        description=payload.get("description"),
        goal_id=payload.get("goal_id"),
        task_type=payload["task_type"],
        recurrence_rule_json=payload.get("recurrence_rule_json"),
        preferred_time_windows_json=payload.get("preferred_time_windows_json"),
        estimated_duration_minutes=payload.get("estimated_duration_minutes"),
        priority=payload.get("priority"),
        created_source=CreatedSource(payload.get("created_source", "manual")),
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


def list_templates(db: Session, user: User) -> list[TaskTemplate]:
    return list(db.scalars(select(TaskTemplate).where(TaskTemplate.user_id == user.id).order_by(TaskTemplate.created_at.desc())))


def update_template(db: Session, user: User, template_id: str, updates: dict) -> TaskTemplate:
    template = db.scalar(select(TaskTemplate).where(TaskTemplate.id == template_id, TaskTemplate.user_id == user.id))
    if not template:
        raise HTTPException(status_code=404, detail="Task template not found")
    merged_recurrence = updates["recurrence_rule_json"] if "recurrence_rule_json" in updates and updates["recurrence_rule_json"] is not None else template.recurrence_rule_json
    validate_recurrence(template.task_type, merged_recurrence)
    for key, value in updates.items():
        if value is not None:
            setattr(template, key, value)
    db.commit()
    db.refresh(template)
    return template


def resolve_task_template(db: Session, user: User, reference: str) -> TaskTemplate | None:
    templates = list(db.scalars(select(TaskTemplate).where(TaskTemplate.user_id == user.id).order_by(TaskTemplate.updated_at.desc())))
    ranked = sorted(
        ((template, _reference_score(reference, template.title)) for template in templates),
        key=lambda item: (item[1][0], item[1][1], item[0].updated_at),
        reverse=True,
    )
    return ranked[0][0] if ranked and ranked[0][1][0] > 0 else None


def create_task_instance(
    db: Session,
    user: User,
    title: str,
    description: str | None = None,
    template_id: str | None = None,
    goal_id: str | None = None,
    scheduled_for: datetime | None = None,
    due_by: datetime | None = None,
) -> TaskInstance:
    task = TaskInstance(
        user_id=user.id,
        template_id=template_id,
        goal_id=goal_id,
        title=title,
        description=description,
        scheduled_for=scheduled_for,
        due_by=due_by,
    )
    db.add(task)
    db.flush()
    db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.created))
    db.commit()
    db.refresh(task)
    return task


def resolve_task_instance(db: Session, user: User, reference: str) -> TaskInstance | None:
    tasks = list(
        db.scalars(
            select(TaskInstance)
            .options(selectinload(TaskInstance.reminders))
            .where(TaskInstance.user_id == user.id, TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed, TaskStatus.completed, TaskStatus.skipped]))
            .order_by(TaskInstance.updated_at.desc())
        )
    )
    ranked = sorted(
        ((task, _reference_score(reference, task.title)) for task in tasks),
        key=lambda item: (item[1][0], item[1][1], item[0].updated_at),
        reverse=True,
    )
    return ranked[0][0] if ranked and ranked[0][1][0] > 0 else None


def reschedule_task_instance_to_tomorrow(db: Session, user: User, task_id: str) -> TaskInstance:
    task = db.scalar(
        select(TaskInstance)
        .options(selectinload(TaskInstance.reminders))
        .where(TaskInstance.id == task_id, TaskInstance.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    tomorrow_local = datetime.now(UTC).astimezone(ZoneInfo(user.timezone)).date() + timedelta(days=1)
    scheduled_for = datetime.combine(tomorrow_local, datetime.min.time(), tzinfo=ZoneInfo(user.timezone)).replace(hour=10).astimezone(UTC)
    cancel_pending_reminders(db, task)
    task.scheduled_for = scheduled_for
    task.status = TaskStatus.pending
    task.snoozed_until = None
    task.reminders.append(Reminder(task_instance_id=task.id, planned_send_time=scheduled_for))
    db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.snoozed, metadata_json={"until": scheduled_for.isoformat(), "source": "chat_reschedule"}))
    db.commit()
    db.refresh(task)
    return task


def list_today_tasks(db: Session, user: User) -> tuple[list[TaskInstance], list[TaskInstance]]:
    now_utc = datetime.now(UTC)
    user_tz = ZoneInfo(user.timezone)
    local_today = now_utc.astimezone(user_tz).date()
    day_start = datetime.combine(local_today, datetime.min.time(), tzinfo=user_tz).astimezone(UTC)
    day_end = datetime.combine(local_today, datetime.max.time(), tzinfo=user_tz).astimezone(UTC)

    base_query = select(TaskInstance).options(selectinload(TaskInstance.reminders)).where(TaskInstance.user_id == user.id)
    today = list(
        db.scalars(
            base_query.where(
                and_(
                    TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed]),
                    or_(
                        and_(TaskInstance.scheduled_for.is_not(None), TaskInstance.scheduled_for >= day_start, TaskInstance.scheduled_for <= day_end),
                        and_(TaskInstance.scheduled_for.is_(None), TaskInstance.created_at >= day_start, TaskInstance.created_at <= day_end),
                    ),
                )
            ).order_by(TaskInstance.scheduled_for.asc().nulls_last(), TaskInstance.created_at.asc())
        )
    )
    overdue = list(
        db.scalars(
            base_query.where(
                and_(
                    TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed]),
                    TaskInstance.scheduled_for.is_not(None),
                    TaskInstance.scheduled_for < day_start,
                )
            ).order_by(TaskInstance.scheduled_for.asc())
        )
    )
    return today, overdue


def list_upcoming_tasks(db: Session, user: User) -> list[TaskInstance]:
    return list(
        db.scalars(
            select(TaskInstance)
            .options(selectinload(TaskInstance.reminders))
            .where(TaskInstance.user_id == user.id, TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed]))
            .order_by(TaskInstance.scheduled_for.asc().nulls_last(), TaskInstance.created_at.asc())
        )
    )


def cancel_pending_reminders(db: Session, task: TaskInstance) -> None:
    for reminder in task.reminders:
        if reminder.status == ReminderStatus.pending:
            reminder.status = ReminderStatus.cancelled


def mutate_task_status(db: Session, user: User, task_id: str, status_value: TaskStatus, event_type: TaskEventType) -> TaskInstance:
    task = db.scalar(
        select(TaskInstance)
        .options(selectinload(TaskInstance.reminders))
        .where(TaskInstance.id == task_id, TaskInstance.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = status_value
    if status_value == TaskStatus.completed:
        task.completion_time = datetime.now(UTC)
    cancel_pending_reminders(db, task)
    db.add(TaskEvent(task_instance_id=task.id, event_type=event_type))
    db.commit()
    db.refresh(task)
    return task


def snooze_task(db: Session, user: User, task_id: str, until: datetime) -> TaskInstance:
    task = db.scalar(
        select(TaskInstance)
        .options(selectinload(TaskInstance.reminders))
        .where(TaskInstance.id == task_id, TaskInstance.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = TaskStatus.snoozed
    task.snoozed_until = until.astimezone(UTC)
    task.scheduled_for = until.astimezone(UTC)
    cancel_pending_reminders(db, task)
    task.reminders.append(Reminder(task_instance_id=task.id, planned_send_time=task.scheduled_for))
    db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.snoozed, metadata_json={"until": until.isoformat()}))
    db.commit()
    db.refresh(task)
    return task
