from pydantic import BaseModel, Field

from app.models.models import Priority, TaskType


class ParsedGoal(BaseModel):
    title: str
    description: str | None = None


class ParsedTaskTemplate(BaseModel):
    title: str
    description: str | None = None
    task_type: TaskType
    recurrence_rule: dict | None = None
    preferred_time_windows: list[str] | None = None
    estimated_duration_minutes: int | None = None
    priority: Priority = Priority.medium


class ParsedTaskInstance(BaseModel):
    title: str
    scheduled_for: str | None = None


class ChatParseResult(BaseModel):
    intent: str
    goal: ParsedGoal | None = None
    task_template: ParsedTaskTemplate | None = None
    task_instance: ParsedTaskInstance | None = None
    target_reference: str | None = None
    assistant_confirmation: str = Field(default="")
    needs_clarification: bool = False
    clarification_question: str | None = None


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
