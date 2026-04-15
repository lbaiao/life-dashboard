from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.models.models import Priority, TaskType

AllowedIntent = Literal[
    "create_goal",
    "create_one_off_task",
    "create_recurring_task",
    "update_task_template",
    "reschedule_task_instance",
    "get_today_tasks",
    "mark_task_complete",
    "mark_task_skipped",
    "unknown",
]


class ParsedGoal(BaseModel):
    title: str
    description: str | None = None


class ParsedTaskTemplate(BaseModel):
    title: str | None = None
    description: str | None = None
    task_type: TaskType | None = None
    recurrence_rule: dict | None = None
    preferred_time_windows: list[str] | None = None
    estimated_duration_minutes: int | None = None
    priority: Priority | None = None
    active: bool | None = None


class ParsedTaskInstance(BaseModel):
    title: str | None = None
    description: str | None = None
    scheduled_for: str | None = None


class ChatParseResult(BaseModel):
    intent: AllowedIntent
    goal: ParsedGoal | None = None
    task_template: ParsedTaskTemplate | None = None
    task_instance: ParsedTaskInstance | None = None
    target_reference: str | None = None
    assistant_confirmation: str = Field(default="")
    needs_clarification: bool = False
    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_consistency(self) -> "ChatParseResult":
        if self.needs_clarification and not self.clarification_question:
            raise ValueError("clarification_question is required when needs_clarification is true")
        return self


class ChatMessageRequest(BaseModel):
    message: str


class ChatActionResult(BaseModel):
    intent: str
    created_goal_id: str | None = None
    created_template_id: str | None = None
    created_task_instance_id: str | None = None


class ChatMessageResponse(BaseModel):
    assistant_message: str
    action_result: ChatActionResult
    messages: list[dict]
