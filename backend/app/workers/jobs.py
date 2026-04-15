import logging

from app.db.session import SessionLocal
from app.models.models import User
from app.services.notification_service import dispatch_due_reminders
from app.services.scheduling_service import cleanup_reminders, generate_tasks_for_user

logger = logging.getLogger(__name__)


def run_daily_planner_job() -> int:
    created = 0
    with SessionLocal() as db:
        for user in db.query(User).all():
            created += len(generate_tasks_for_user(db, user))
    logger.info("daily_planner_job_completed", extra={"created_task_count": created})
    return created


def run_reminder_dispatcher_job() -> int:
    with SessionLocal() as db:
        sent = dispatch_due_reminders(db)
    logger.info("reminder_dispatcher_job_completed", extra={"sent_reminder_count": sent})
    return sent


def run_reminder_cleanup_job() -> int:
    with SessionLocal() as db:
        cancelled = cleanup_reminders(db)
    logger.info("reminder_cleanup_job_completed", extra={"cancelled_reminder_count": cancelled})
    return cancelled
