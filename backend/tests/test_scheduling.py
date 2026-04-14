from datetime import date

from app.models.models import Reminder, TaskInstance, TaskStatus, TaskTemplate, TaskType, User
from app.services.scheduling_service import generate_tasks_for_user, schedule_retry_if_needed
from app.services.task_service import validate_recurrence


def test_daily_planner_generates_specific_day_task(db):
    user = User(email="planner@example.com", password_hash="x", timezone="Pacific/Auckland")
    db.add(user)
    db.flush()
    template = TaskTemplate(
        user_id=user.id,
        title="Buy groceries",
        task_type=TaskType.recurring,
        recurrence_rule_json={"type": "specific_days", "days": ["sat"], "time_window": "morning"},
        preferred_time_windows_json=["morning"],
        created_source="manual",
    )
    db.add(template)
    db.commit()
    created = generate_tasks_for_user(db, user, date(2026, 4, 18))
    assert len(created) == 1
    assert created[0].title == "Buy groceries"


def test_recurrence_validation_rejects_invalid_weekly_count():
    try:
        validate_recurrence(TaskType.recurring, {"type": "weekly_count"})
    except Exception as exc:
        assert "times_per_week" in str(exc.detail)
    else:
        raise AssertionError("Expected validation error")


def test_retry_logic_creates_follow_up_reminder(db):
    user = User(email="retry@example.com", password_hash="x", timezone="Pacific/Auckland")
    db.add(user)
    db.flush()
    task = TaskInstance(user_id=user.id, title="Read book", status=TaskStatus.pending)
    db.add(task)
    db.flush()
    reminder = Reminder(task_instance_id=task.id, planned_send_time=generate_tasks_for_user.__globals__["datetime"].now(generate_tasks_for_user.__globals__["UTC"]))
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    db.refresh(task)
    retry = schedule_retry_if_needed(db, reminder, 1)
    assert retry is not None
    assert retry.retry_count == 1
