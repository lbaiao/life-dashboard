from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.models import (
    ChatRole,
    CreatedSource,
    DeviceProvider,
    GoalStatus,
    Priority,
    ReminderStatus,
    TaskStatus,
    TaskType,
)


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(APIModel):
    id: str
    email: EmailStr
    timezone: str
    created_at: datetime


class UserAuthResponse(BaseModel):
    user: UserRead
    auth_token: str


class GoalBase(BaseModel):
    title: str
    description: str | None = None


class GoalCreate(GoalBase):
    pass


class GoalUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: GoalStatus | None = None


class GoalRead(APIModel):
    id: str
    title: str
    description: str | None
    status: GoalStatus
    created_at: datetime


class TaskTemplateBase(BaseModel):
    title: str
    description: str | None = None
    goal_id: str | None = None
    task_type: TaskType
    recurrence_rule_json: dict | None = None
    preferred_time_windows_json: list[str] | None = None
    estimated_duration_minutes: int | None = None
    priority: Priority = Priority.medium


class TaskTemplateCreate(TaskTemplateBase):
    created_source: str = "manual"


class TaskTemplateUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    goal_id: str | None = None
    recurrence_rule_json: dict | None = None
    preferred_time_windows_json: list[str] | None = None
    estimated_duration_minutes: int | None = None
    priority: Priority | None = None
    active: bool | None = None


class TaskTemplateRead(APIModel):
    id: str
    title: str
    description: str | None
    goal_id: str | None
    task_type: TaskType
    recurrence_rule_json: dict | None
    preferred_time_windows_json: list[str] | None
    estimated_duration_minutes: int | None
    priority: Priority
    active: bool
    created_source: CreatedSource
    created_at: datetime


class ReminderRead(APIModel):
    id: str
    planned_send_time: datetime
    actual_send_time: datetime | None
    status: ReminderStatus
    retry_count: int


class TaskInstanceRead(APIModel):
    id: str
    template_id: str | None
    goal_id: str | None
    title: str
    description: str | None
    scheduled_for: datetime | None
    due_by: datetime | None
    status: TaskStatus
    completion_time: datetime | None
    snoozed_until: datetime | None
    reminders: list[ReminderRead] = []


class TodayTasksResponse(BaseModel):
    today: list[TaskInstanceRead]
    overdue: list[TaskInstanceRead]


class SnoozeRequest(BaseModel):
    until: datetime


class NotificationPreferenceRead(APIModel):
    id: str
    push_enabled: bool
    quiet_hours_start: time | None
    quiet_hours_end: time | None
    retry_enabled: bool
    max_retries_per_task: int


class NotificationPreferenceUpdate(BaseModel):
    push_enabled: bool | None = None
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None
    retry_enabled: bool | None = None
    max_retries_per_task: int | None = None


class DeviceTokenCreate(BaseModel):
    provider: DeviceProvider = DeviceProvider.fcm
    token: str


class ChatMessageRead(APIModel):
    id: str
    role: ChatRole
    content: str
    structured_result_json: dict | None
    created_at: datetime
