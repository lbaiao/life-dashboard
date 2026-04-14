from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import ChatMessage, ChatRole, Goal, TaskInstance, User
from app.schemas.chat import ChatActionResult, ChatMessageResponse
from app.services.ai_service import AIService
from app.services.scheduling_service import create_reminder_for_task, generate_tasks_for_user
from app.services.task_service import create_goal, create_task_instance, create_template, list_today_tasks, mutate_task_status
from app.models.models import TaskEventType, TaskStatus


class ChatService:
    def __init__(self, ai_service: AIService | None = None) -> None:
        self.ai_service = ai_service or AIService()

    def handle_message(self, db: Session, user: User, message: str) -> ChatMessageResponse:
        user_message = ChatMessage(user_id=user.id, role=ChatRole.user, content=message)
        db.add(user_message)
        db.commit()

        parsed = self.ai_service.parse_message(message)
        action = ChatActionResult(intent=parsed.intent)
        assistant_text = parsed.assistant_confirmation

        if parsed.intent == "create_recurring_task" and parsed.task_template:
            goal_id = None
            if parsed.goal:
                existing_goal = db.scalar(select(Goal).where(Goal.user_id == user.id, Goal.title == parsed.goal.title))
                if existing_goal:
                    goal_id = existing_goal.id
                else:
                    created_goal = create_goal(db, user, parsed.goal.title, parsed.goal.description)
                    goal_id = created_goal.id
                    action.created_goal_id = created_goal.id
            template = create_template(
                db,
                user,
                {
                    "title": parsed.task_template.title,
                    "description": parsed.task_template.description,
                    "goal_id": goal_id,
                    "task_type": parsed.task_template.task_type,
                    "recurrence_rule_json": parsed.task_template.recurrence_rule,
                    "preferred_time_windows_json": parsed.task_template.preferred_time_windows,
                    "estimated_duration_minutes": parsed.task_template.estimated_duration_minutes,
                    "priority": parsed.task_template.priority,
                    "created_source": "chat",
                },
            )
            action.created_template_id = template.id
            generated = generate_tasks_for_user(db, user)
            if generated:
                action.created_task_instance_id = generated[0].id
        elif parsed.intent == "create_one_off_task" and parsed.task_instance:
            scheduled_for = datetime.now(UTC).astimezone(ZoneInfo(user.timezone)).replace(hour=10, minute=0, second=0, microsecond=0).astimezone(UTC)
            task = create_task_instance(db, user, parsed.task_instance.title, scheduled_for=scheduled_for)
            create_reminder_for_task(db, task, scheduled_for)
            action.created_task_instance_id = task.id
        elif parsed.intent == "get_today_tasks":
            today, overdue = list_today_tasks(db, user)
            lines = [f"{task.title} at {task.scheduled_for.astimezone(ZoneInfo(user.timezone)).strftime('%H:%M')}" for task in today]
            if overdue:
                lines.append(f"{len(overdue)} overdue task(s)")
            assistant_text = "Today: " + (", ".join(lines) if lines else "nothing scheduled yet.")
        elif parsed.intent == "reschedule_task_instance" and parsed.target_reference:
            task = db.scalar(
                select(TaskInstance)
                .where(TaskInstance.user_id == user.id, TaskInstance.title.ilike(f"%{parsed.target_reference}%"))
                .order_by(TaskInstance.created_at.desc())
            )
            if task:
                tomorrow_local = datetime.now(UTC).astimezone(ZoneInfo(user.timezone)).date() + timedelta(days=1)
                task.scheduled_for = datetime.combine(tomorrow_local, datetime.min.time(), tzinfo=ZoneInfo(user.timezone)).replace(hour=10).astimezone(UTC)
                create_reminder_for_task(db, task, task.scheduled_for)
                db.commit()
                action.created_task_instance_id = task.id
            else:
                assistant_text = f"I couldn’t find a task matching {parsed.target_reference}."
        elif parsed.intent in {"mark_task_complete", "mark_task_skipped"} and parsed.target_reference:
            task = db.scalar(
                select(TaskInstance)
                .where(TaskInstance.user_id == user.id, TaskInstance.title.ilike(f"%{parsed.target_reference}%"))
                .order_by(TaskInstance.created_at.desc())
            )
            if task:
                updated = mutate_task_status(
                    db,
                    user,
                    task.id,
                    TaskStatus.completed if parsed.intent == "mark_task_complete" else TaskStatus.skipped,
                    TaskEventType.completed if parsed.intent == "mark_task_complete" else TaskEventType.skipped,
                )
                action.created_task_instance_id = updated.id
                assistant_text = f"{updated.title} is now {updated.status.value}."
            else:
                assistant_text = f"I couldn’t find a task matching {parsed.target_reference}."

        assistant_message = ChatMessage(
            user_id=user.id,
            role=ChatRole.assistant,
            content=assistant_text,
            structured_result_json=parsed.model_dump(mode="json"),
        )
        db.add(assistant_message)
        db.commit()

        history = list(
            db.scalars(select(ChatMessage).where(ChatMessage.user_id == user.id).order_by(ChatMessage.created_at.asc()))
        )
        return ChatMessageResponse(
            assistant_message=assistant_text,
            action_result=action,
            messages=[
                {
                    "id": item.id,
                    "role": item.role.value,
                    "content": item.content,
                    "structured_result_json": item.structured_result_json,
                    "created_at": item.created_at.isoformat(),
                }
                for item in history
            ],
        )
