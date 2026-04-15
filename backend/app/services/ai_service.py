import re

from app.core.config import get_settings
from app.models.models import Priority, TaskType
from app.schemas.chat import ChatParseResult, ParsedGoal, ParsedTaskInstance, ParsedTaskTemplate

try:
    from anthropic import Anthropic
except ImportError:  # pragma: no cover
    Anthropic = None


WINDOW_TERMS = {"morning", "afternoon", "evening", "anytime"}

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

Rules:
- Prefer structured assumptions over unnecessary clarification.
- Only set needs_clarification=true when the request is not safe to execute.
- For update_task_template, put the referenced template title in target_reference and only include changed fields in task_template.
- Do not include any text outside the structured response.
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
            return response.parsed_output
        except Exception:
            return None

    def _parse_with_rules(self, message: str) -> ChatParseResult:
        lower = message.lower().strip()

        if "what do i need to do today" in lower or lower == "today":
            return ChatParseResult(intent="get_today_tasks", assistant_confirmation="Here’s what’s on your plate today.")

        if match := re.match(r"(create goal|add goal|my goal is|i want to focus on)\s+(?P<title>.+)", lower):
            title = self._clean_reference(match.group("title"))
            return ChatParseResult(
                intent="create_goal",
                goal=ParsedGoal(title=self._title_case_preserving_words(title)),
                assistant_confirmation=f"Done. I created the goal {self._title_case_preserving_words(title)}.",
            )

        if match := re.match(r"remind me to (?P<title>.+) every (?P<day>\w+)(?: (?P<window>morning|afternoon|evening|anytime))?$", lower):
            task_title = self._clean_reference(match.group("title"))
            day = match.group("day")
            window = match.group("window") or "anytime"
            return ChatParseResult(
                intent="create_recurring_task",
                task_template=ParsedTaskTemplate(
                    title=self._title_case_preserving_words(task_title),
                    task_type=TaskType.recurring,
                    recurrence_rule={"type": "specific_days", "days": [day[:3]], "time_window": window},
                    preferred_time_windows=[window],
                    priority=Priority.medium,
                ),
                assistant_confirmation=f"Done. I’ll remind you on {day.capitalize()} {window}s.",
            )

        if lower.startswith("remind me to ") and " every " not in lower:
            title = self._title_case_preserving_words(message.removeprefix("Remind me to ").strip().rstrip("."))
            return ChatParseResult(
                intent="create_one_off_task",
                task_instance=ParsedTaskInstance(title=title),
                assistant_confirmation=f"Done. I added {title} for today.",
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

        if match := re.match(r"(pause|resume)\s+(?P<title>.+)", lower):
            action = match.group(1)
            title = self._clean_reference(match.group("title"))
            return ChatParseResult(
                intent="update_task_template",
                target_reference=title,
                task_template=ParsedTaskTemplate(active=(action == "resume")),
                assistant_confirmation=f"I’ll {action} {title}.",
            )

        if match := re.match(r"(set|change)\s+(?P<title>.+?)\s+to\s+(?P<priority>low|medium|high)\s+priority$", lower):
            title = self._clean_reference(match.group("title"))
            priority = Priority(match.group("priority"))
            return ChatParseResult(
                intent="update_task_template",
                target_reference=title,
                task_template=ParsedTaskTemplate(priority=priority),
                assistant_confirmation=f"I’ll set {title} to {priority.value} priority.",
            )

        if match := re.match(r"(move|reschedule)\s+(?P<title>.+?)\s+to\s+tomorrow$", lower):
            task_name = self._clean_reference(match.group("title"))
            return ChatParseResult(
                intent="reschedule_task_instance",
                target_reference=task_name,
                assistant_confirmation=f"I’ll move {task_name} to tomorrow.",
            )

        if lower.startswith("complete "):
            title = self._clean_reference(lower.replace("complete ", "", 1))
            return ChatParseResult(intent="mark_task_complete", target_reference=title, assistant_confirmation="I’ll mark that task complete.")

        if lower.startswith("skip "):
            title = self._clean_reference(lower.replace("skip ", "", 1))
            return ChatParseResult(intent="mark_task_skipped", target_reference=title, assistant_confirmation="I’ll skip that task.")

        if any(token in lower for token in ["pause", "resume", "priority", "complete", "skip", "move", "reschedule"]) and len(lower.split()) <= 2:
            return ChatParseResult(
                intent="unknown",
                needs_clarification=True,
                clarification_question="Which task or template do you want to change?",
                assistant_confirmation="I need the task or template name before I can do that.",
            )

        return ChatParseResult(
            intent="unknown",
            needs_clarification=True,
            clarification_question="I couldn't map that to an MVP action yet. Try asking to create a goal, add a task, update a routine, or summarize today.",
            assistant_confirmation="I need a little more detail to do that.",
        )

    def _clean_reference(self, value: str) -> str:
        return " ".join(value.strip().strip(".?!").split())

    def _title_case_preserving_words(self, value: str) -> str:
        return " ".join(word.capitalize() if word.lower() not in WINDOW_TERMS else word.lower() for word in value.split())
