from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import ChatMessage, ChatRole, Goal, Priority, TaskEventType, TaskStatus, User
from app.schemas.chat import ChatActionResult, ChatMessageResponse
from app.services.ai_service import AIService
from app.services.scheduling_service import create_reminder_for_task, generate_tasks_for_user
from app.services.task_service import (
    create_goal,
    create_task_instance,
    create_template,
    list_today_tasks,
    mutate_task_status,
    reschedule_task_instance_to_tomorrow,
    resolve_task_instance,
    resolve_task_template,
    update_template,
)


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
        if parsed.needs_clarification:
            assistant_text = parsed.clarification_question or assistant_text
        elif parsed.intent == "create_goal" and parsed.goal:
            existing_goal = db.query(Goal).filter(Goal.user_id == user.id, Goal.title == parsed.goal.title).first()
            goal = existing_goal or create_goal(db, user, parsed.goal.title, parsed.goal.description)
            action.created_goal_id = goal.id
            assistant_text = parsed.assistant_confirmation or f"Done. I created the goal {goal.title}."
        elif parsed.intent == "create_recurring_task" and parsed.task_template:
            if not parsed.task_template.task_type or not parsed.task_template.title:
                parsed.needs_clarification = True
                assistant_text = "I need the recurring task details before creating that template."
            else:
                goal_id = None
                if parsed.goal:
                    existing_goal = db.query(Goal).filter(Goal.user_id == user.id, Goal.title == parsed.goal.title).first()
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
                        "priority": parsed.task_template.priority or Priority.medium,
                        "created_source": "chat",
                    },
                )
                action.created_template_id = template.id
                generated = generate_tasks_for_user(db, user)
                if generated:
                    action.created_task_instance_id = generated[0].id
        elif parsed.intent == "create_one_off_task" and parsed.task_instance and parsed.task_instance.title:
            scheduled_for = datetime.now(UTC).astimezone(ZoneInfo(user.timezone)).replace(hour=10, minute=0, second=0, microsecond=0).astimezone(UTC)
            task = create_task_instance(
                db,
                user,
                parsed.task_instance.title,
                description=parsed.task_instance.description,
                scheduled_for=scheduled_for,
            )
            create_reminder_for_task(db, task, scheduled_for)
            action.created_task_instance_id = task.id
        elif parsed.intent == "update_task_template" and parsed.target_reference and parsed.task_template:
            template = resolve_task_template(db, user, parsed.target_reference)
            if template:
                updates = {
                    "title": parsed.task_template.title,
                    "description": parsed.task_template.description,
                    "recurrence_rule_json": parsed.task_template.recurrence_rule,
                    "preferred_time_windows_json": parsed.task_template.preferred_time_windows,
                    "estimated_duration_minutes": parsed.task_template.estimated_duration_minutes,
                    "priority": parsed.task_template.priority,
                    "active": parsed.task_template.active,
                }
                updated = update_template(db, user, template.id, updates)
                action.created_template_id = updated.id
                assistant_text = parsed.assistant_confirmation or f"Updated {updated.title}."
            else:
                assistant_text = f"I couldn’t find a template matching {parsed.target_reference}."
        elif parsed.intent == "get_today_tasks":
            today, overdue = list_today_tasks(db, user)
            lines = [f"{task.title} at {task.scheduled_for.astimezone(ZoneInfo(user.timezone)).strftime('%H:%M')}" for task in today if task.scheduled_for]
            if overdue:
                lines.append(f"{len(overdue)} overdue task(s)")
            assistant_text = "Today: " + (", ".join(lines) if lines else "nothing scheduled yet.")
        elif parsed.intent == "reschedule_task_instance" and parsed.target_reference:
            task = resolve_task_instance(db, user, parsed.target_reference)
            if task:
                updated = reschedule_task_instance_to_tomorrow(db, user, task.id)
                action.created_task_instance_id = updated.id
            else:
                assistant_text = f"I couldn’t find a task matching {parsed.target_reference}."
        elif parsed.intent in {"mark_task_complete", "mark_task_skipped"} and parsed.target_reference:
            task = resolve_task_instance(db, user, parsed.target_reference)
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
        elif parsed.intent == "unknown":
            assistant_text = parsed.clarification_question or assistant_text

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
