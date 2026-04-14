import re

from app.models.models import Priority, TaskType
from app.schemas.chat import ChatParseResult, ParsedGoal, ParsedTaskTemplate


class AIService:
    def parse_message(self, message: str) -> ChatParseResult:
        lower = message.lower().strip()
        if "what do i need to do today" in lower or "today" == lower:
            return ChatParseResult(
                intent="get_today_tasks",
                assistant_confirmation="Here’s what’s on your plate today.",
            )
        if lower.startswith("remind me to ") and " every " not in lower:
            title = message.removeprefix("Remind me to ").strip().rstrip(".")
            return ChatParseResult(
                intent="create_one_off_task",
                task_instance={"title": title},
                assistant_confirmation=f"Done. I added {title} for today.",
            )
        if match := re.search(r"buy groceries every (\w+) (morning|afternoon|evening)", lower):
            day, window = match.groups()
            formatted_day = day.capitalize()
            return ChatParseResult(
                intent="create_recurring_task",
                task_template=ParsedTaskTemplate(
                    title="Buy groceries",
                    task_type=TaskType.recurring,
                    recurrence_rule={"type": "specific_days", "days": [day[:3]], "time_window": window},
                    preferred_time_windows=[window],
                    priority=Priority.medium,
                ),
                assistant_confirmation=f"Done. I’ll remind you on {formatted_day} {window}s.",
            )
        if match := re.search(r"(exercise|gym).*(\d+)\s+times?\s+a\s+week.*(after work|evening)", lower):
            _, count, _ = match.groups()
            return ChatParseResult(
                intent="create_recurring_task",
                goal=ParsedGoal(title="Get fit"),
                task_template=ParsedTaskTemplate(
                    title="Go to the gym",
                    task_type=TaskType.recurring,
                    recurrence_rule={"type": "weekly_count", "times_per_week": int(count)},
                    preferred_time_windows=["evening"],
                    estimated_duration_minutes=60,
                    priority=Priority.medium,
                ),
                assistant_confirmation="Done. I’ll schedule gym sessions through the week after work.",
            )
        if lower.startswith("move ") and " to tomorrow" in lower:
            task_name = lower.replace("move ", "").replace(" to tomorrow", "").strip()
            return ChatParseResult(
                intent="reschedule_task_instance",
                target_reference=task_name,
                assistant_confirmation=f"I’ll move {task_name} to tomorrow.",
            )
        if lower.startswith("complete "):
            return ChatParseResult(intent="mark_task_complete", target_reference=lower.replace("complete ", "").strip(), assistant_confirmation="I’ll mark that task complete.")
        if lower.startswith("skip "):
            return ChatParseResult(intent="mark_task_skipped", target_reference=lower.replace("skip ", "").strip(), assistant_confirmation="I’ll skip that task.")
        return ChatParseResult(
            intent="unknown",
            needs_clarification=True,
            clarification_question="I couldn't map that to an MVP action yet. Try asking to create, reschedule, or summarize tasks.",
            assistant_confirmation="I need a little more detail to do that.",
        )
