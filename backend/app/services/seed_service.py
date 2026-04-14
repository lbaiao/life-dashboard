from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.models import Goal, Reminder, TaskInstance, TaskTemplate, TaskType, User, UserNotificationPreference


def seed_demo_data(db: Session) -> None:
    settings = get_settings()
    existing = db.scalar(select(User).where(User.email == settings.seed_demo_user_email))
    if existing:
        return
    user = User(email=settings.seed_demo_user_email, password_hash=hash_password(settings.seed_demo_user_password), timezone="Pacific/Auckland")
    db.add(user)
    db.flush()
    db.add(UserNotificationPreference(user_id=user.id))
    fit = Goal(user_id=user.id, title="Get fit")
    org = Goal(user_id=user.id, title="Stay organized")
    db.add_all([fit, org])
    db.flush()
    gym = TaskTemplate(
        user_id=user.id,
        goal_id=fit.id,
        title="Go to the gym",
        task_type=TaskType.recurring,
        recurrence_rule_json={"type": "weekly_count", "times_per_week": 3},
        preferred_time_windows_json=["evening"],
        created_source="manual",
    )
    groceries = TaskTemplate(
        user_id=user.id,
        goal_id=org.id,
        title="Buy groceries",
        task_type=TaskType.recurring,
        recurrence_rule_json={"type": "specific_days", "days": ["sat"], "time_window": "morning"},
        preferred_time_windows_json=["morning"],
        created_source="manual",
    )
    db.add_all([gym, groceries])
    db.flush()
    today_task = TaskInstance(user_id=user.id, template_id=gym.id, goal_id=fit.id, title="Go to the gym", scheduled_for=datetime.now(UTC) + timedelta(hours=2))
    overdue_task = TaskInstance(user_id=user.id, template_id=groceries.id, goal_id=org.id, title="Buy groceries", scheduled_for=datetime.now(UTC) - timedelta(days=1))
    db.add_all([today_task, overdue_task])
    db.flush()
    db.add_all(
        [
            Reminder(task_instance_id=today_task.id, planned_send_time=today_task.scheduled_for),
            Reminder(task_instance_id=overdue_task.id, planned_send_time=overdue_task.scheduled_for),
        ]
    )
    db.commit()
