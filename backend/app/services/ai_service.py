import re

from app.core.config import get_settings
from app.models.models import Priority, TaskType
from app.schemas.chat import ChatParseResult, ParsedGoal, ParsedTaskTemplate

try:
    from anthropic import Anthropic
except ImportError:  # pragma: no cover
    Anthropic = None


PARSER_SYSTEM_PROMPT = """
You are an intent parser for a productivity app.
Return structured output only using the provided schema.
Allowed intents:
- create_goal
- create_one_off_task
- create_recurring_task
- update_task_template
- reschedule_task_instance
- get_today_tasks
- mark_task_complete
- mark_task_skipped
- unknown

Prefer making reasonable structured assumptions over asking unnecessary clarifying questions.
Do not include any text outside the structured response.
""".strip()


class AIService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.anthropic_model
        self.client = Anthropic(api_key=settings.anthropic_api_key) if settings.anthropic_api_key and Anthropic else None

    def parse_message(self, message: str) -> ChatParseResult:
        if self.client:
            parsed = self._parse_with_anthropic(message)
            if parsed:
                return parsed
        return self._parse_with_rules(message)

    def _parse_with_anthropic(self, message: str) -> ChatParseResult | None:
        try:
            response = self.client.messages.parse(
                model=self.model,
                max_tokens=700,
                system=PARSER_SYSTEM_PROMPT,
                output_format=ChatParseResult,
                messages=[{"role": "user", "content": message}],
            )
        except Exception:
            return None
        return response.parsed_output

    def _parse_with_rules(self, message: str) -> ChatParseResult:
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
