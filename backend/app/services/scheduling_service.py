from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import Reminder, ReminderStatus, TaskInstance, TaskStatus, TaskTemplate, TaskType, User
from app.services.task_service import WINDOWS, create_task_instance

WEEKDAY_MAP = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def _combine_local(day: date, hour: int, minute: int, tz: ZoneInfo) -> datetime:
    return datetime.combine(day, time(hour=hour, minute=minute), tzinfo=tz).astimezone(UTC)


def choose_window_time(task_template: TaskTemplate, target_day: date, tz_name: str) -> datetime:
    tz = ZoneInfo(tz_name)
    window = (task_template.preferred_time_windows_json or ["anytime"])[0]
    hour, minute = WINDOWS.get(window, WINDOWS["anytime"])
    return _combine_local(target_day, hour, minute, tz)


def task_exists_for_day(db: Session, user: User, task_template: TaskTemplate, local_day: date) -> bool:
    tz = ZoneInfo(user.timezone)
    day_start = datetime.combine(local_day, time.min, tzinfo=tz).astimezone(UTC)
    day_end = datetime.combine(local_day, time.max, tzinfo=tz).astimezone(UTC)
    existing = db.scalar(
        select(func.count(TaskInstance.id)).where(
            TaskInstance.user_id == user.id,
            TaskInstance.template_id == task_template.id,
            TaskInstance.scheduled_for >= day_start,
            TaskInstance.scheduled_for <= day_end,
            TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed, TaskStatus.completed]),
        )
    ) or 0
    return existing > 0


def should_schedule_specific_day(task_template: TaskTemplate, local_day: date) -> bool:
    recurrence = task_template.recurrence_rule_json or {}
    day_tokens = recurrence.get("days", [])
    return local_day.weekday() in {WEEKDAY_MAP[token] for token in day_tokens if token in WEEKDAY_MAP}


def should_schedule_weekly_count(db: Session, user: User, task_template: TaskTemplate, local_day: date) -> bool:
    recurrence = task_template.recurrence_rule_json or {}
    target_count = recurrence.get("times_per_week", 0)
    if target_count <= 0:
        return False
    tz = ZoneInfo(user.timezone)
    week_start = local_day - timedelta(days=local_day.weekday())
    week_start_dt = datetime.combine(week_start, time.min, tzinfo=tz).astimezone(UTC)
    week_end_dt = datetime.combine(week_start + timedelta(days=6), time.max, tzinfo=tz).astimezone(UTC)
    completed_or_pending = db.scalar(
        select(func.count(TaskInstance.id)).where(
            TaskInstance.user_id == user.id,
            TaskInstance.template_id == task_template.id,
            TaskInstance.scheduled_for >= week_start_dt,
            TaskInstance.scheduled_for <= week_end_dt,
            TaskInstance.status.in_([TaskStatus.pending, TaskStatus.snoozed, TaskStatus.completed]),
        )
    ) or 0
    if completed_or_pending == 0:
        return True
    if task_exists_for_day(db, user, task_template, local_day):
        return False
    days_remaining = max(1, 7 - local_day.weekday())
    tasks_remaining = max(0, target_count - completed_or_pending)
    if tasks_remaining == 0:
        return False
    return tasks_remaining >= days_remaining or local_day.weekday() % max(1, 7 // target_count) == 0


def create_reminder_for_task(db: Session, task: TaskInstance, planned_send_time: datetime) -> Reminder:
    reminder = Reminder(task_instance_id=task.id, planned_send_time=planned_send_time)
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def generate_tasks_for_user(db: Session, user: User, target_day: date | None = None) -> list[TaskInstance]:
    local_day = target_day or datetime.now(UTC).astimezone(ZoneInfo(user.timezone)).date()
    templates = list(db.scalars(select(TaskTemplate).where(TaskTemplate.user_id == user.id, TaskTemplate.active.is_(True))))
    created: list[TaskInstance] = []
    for task_template in templates:
        should_schedule = False
        if task_template.task_type == TaskType.one_off:
            should_schedule = False
        elif (task_template.recurrence_rule_json or {}).get("type") == "specific_days":
            should_schedule = should_schedule_specific_day(task_template, local_day) and not task_exists_for_day(db, user, task_template, local_day)
        elif (task_template.recurrence_rule_json or {}).get("type") == "weekly_count":
            should_schedule = should_schedule_weekly_count(db, user, task_template, local_day)
        if not should_schedule:
            continue
        scheduled_for = choose_window_time(task_template, local_day, user.timezone)
        task = create_task_instance(
            db,
            user=user,
            title=task_template.title,
            description=task_template.description,
            template_id=task_template.id,
            goal_id=task_template.goal_id,
            scheduled_for=scheduled_for,
        )
        create_reminder_for_task(db, task, scheduled_for)
        created.append(task)
    return created


def schedule_retry_if_needed(db: Session, reminder: Reminder, max_retries_per_task: int = 1) -> Reminder | None:
    if reminder.retry_count >= max_retries_per_task:
        return None
    timezone_name = reminder.task_instance.user.timezone if reminder.task_instance and reminder.task_instance.user else "UTC"
    local_retry = (reminder.planned_send_time + timedelta(hours=2)).astimezone(ZoneInfo(timezone_name))
    if local_retry.hour >= 21:
        local_retry = local_retry.replace(hour=20, minute=0, second=0, microsecond=0)
    retry_time = local_retry.astimezone(UTC)
    retry = Reminder(task_instance_id=reminder.task_instance_id, planned_send_time=retry_time, retry_count=reminder.retry_count + 1)
    db.add(retry)
    db.commit()
    db.refresh(retry)
    return retry


def cleanup_reminders(db: Session) -> int:
    tasks = list(
        db.scalars(
            select(TaskInstance).where(TaskInstance.status.in_([TaskStatus.completed, TaskStatus.skipped]))
        )
    )
    count = 0
    for task in tasks:
        reminders = list(db.scalars(select(Reminder).where(Reminder.task_instance_id == task.id, Reminder.status == ReminderStatus.pending)))
        for reminder in reminders:
            reminder.status = ReminderStatus.cancelled
            count += 1
    db.commit()
    return count
