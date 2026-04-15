import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.integrations.fcm import FCMConfigurationError, get_fcm_client
from app.models.models import DeviceToken, Reminder, ReminderStatus, TaskEvent, TaskEventType, UserNotificationPreference
from app.services.scheduling_service import schedule_retry_if_needed

logger = logging.getLogger(__name__)


def get_active_device_tokens(db: Session, user_id: str) -> list[DeviceToken]:
    return list(
        db.scalars(
            select(DeviceToken).where(DeviceToken.user_id == user_id, DeviceToken.active.is_(True))
        )
    )


def deliver_task_notification(db: Session, reminder: Reminder) -> tuple[bool, dict]:
    task = reminder.task_instance
    client = get_fcm_client()
    payload = {
        "taskId": task.id,
        "reminderId": reminder.id,
        "status": task.status.value if hasattr(task.status, "value") else str(task.status),
    }
    if client.is_noop:
        logger.info("push_notification_noop", extra={"task_id": task.id, "reminder_id": reminder.id})
        return True, {"mode": "noop"}

    tokens = get_active_device_tokens(db, task.user_id)
    if not tokens:
        return False, {"errors": ["No active FCM device tokens registered for user"]}

    sent_ids: list[str] = []
    errors: list[str] = []
    for device_token in tokens:
        try:
            message_id = client.send_notification(
                token=device_token.token,
                title=f"Reminder: {task.title}",
                body=task.description or "Task due now",
                data=payload,
            )
            sent_ids.append(message_id)
        except Exception as exc:  # pragma: no cover
            errors.append(f"{device_token.id}: {exc}")
    if sent_ids:
        return True, {"message_ids": sent_ids, "token_count": len(tokens), "failures": errors}
    return False, {"errors": errors}


def dispatch_due_reminders(db: Session) -> int:
    try:
        fcm_client = get_fcm_client()
    except FCMConfigurationError as exc:
        logger.error("invalid_fcm_configuration", exc_info=True)
        fcm_client = None

    due = list(db.scalars(select(Reminder).options(joinedload(Reminder.task_instance)).where(Reminder.status == ReminderStatus.pending, Reminder.planned_send_time <= datetime.now(UTC))))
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
            if fcm_client is None:
                raise FCMConfigurationError("FCM credentials are partially configured or invalid")
            delivered, metadata = deliver_task_notification(db, reminder)
            if delivered:
                reminder.status = ReminderStatus.sent
                reminder.actual_send_time = datetime.now(UTC)
                db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.reminder_sent, metadata_json=metadata))
                sent += 1
                if prefs and prefs.retry_enabled:
                    schedule_retry_if_needed(db, reminder, prefs.max_retries_per_task)
            else:
                reminder.status = ReminderStatus.failed
                reminder.error_message = "; ".join(metadata.get("errors", []))
                db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.reminder_failed, metadata_json=metadata))
        except Exception as exc:  # pragma: no cover
            reminder.status = ReminderStatus.failed
            reminder.error_message = str(exc)
            db.add(TaskEvent(task_instance_id=task.id, event_type=TaskEventType.reminder_failed, metadata_json={"error": str(exc)}))
    db.commit()
    return sent
