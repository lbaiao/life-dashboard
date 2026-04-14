import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.models import Reminder, ReminderStatus, TaskEvent, TaskEventType, UserNotificationPreference
from app.services.scheduling_service import schedule_retry_if_needed

logger = logging.getLogger(__name__)


def send_push_notification(token: str, title: str, body: str) -> None:
    logger.info("push_notification_simulated", extra={"token": token, "title": title, "body": body})


def dispatch_due_reminders(db: Session) -> int:
    due = list(
        db.scalars(
            select(Reminder)
            .options(joinedload(Reminder.task_instance))
            .where(Reminder.status == ReminderStatus.pending, Reminder.planned_send_time <= datetime.now(UTC))
        )
    )
    sent = 0
    for reminder in due:
        task = reminder.task_instance
        if task.status not in {"pending", "snoozed"}:
            reminder.status = ReminderStatus.cancelled
            continue
        prefs = db.scalar(select(UserNotificationPreference).where(UserNotificationPreference.user_id == task.user_id))
        if prefs and not prefs.push_enabled:
            reminder.status = ReminderStatus.cancelled
            continue
        try:
            send_push_notification(task.user_id, f"Reminder: {task.title}", task.description or "Task due now")
            reminder.status = ReminderStatus.sent
            reminder.actual_send_time = datetime.now(UTC)
            db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.reminder_sent))
            sent += 1
            if prefs and prefs.retry_enabled:
                schedule_retry_if_needed(db, reminder, prefs.max_retries_per_task)
        except Exception as exc:  # pragma: no cover
            reminder.status = ReminderStatus.failed
            reminder.error_message = str(exc)
            db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.reminder_failed, metadata_json={"error": str(exc)}))
    db.commit()
    return sent
