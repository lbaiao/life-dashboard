export type Goal = {
  id: string;
  title: string;
  description: string | null;
  status: "active" | "paused" | "completed";
  created_at: string;
};

export type User = {
  id: string;
  email: string;
  timezone: string;
  created_at: string;
};

export type AuthResponse = {
  user: User;
  auth_token: string;
};

export type TaskTemplate = {
  id: string;
  title: string;
  description: string | null;
  goal_id: string | null;
  task_type: "one_off" | "recurring";
  recurrence_rule_json: Record<string, unknown> | null;
  preferred_time_windows_json: string[] | null;
  estimated_duration_minutes: number | null;
  priority: "low" | "medium" | "high";
  active: boolean;
  created_source: "chat" | "manual";
  created_at: string;
};

export type Reminder = {
  id: string;
  planned_send_time: string;
  status: "pending" | "sent" | "failed" | "cancelled";
  retry_count: number;
};

export type Task = {
  id: string;
  title: string;
  description: string | null;
  status: "pending" | "completed" | "skipped" | "snoozed" | "expired";
  scheduled_for: string | null;
  snoozed_until: string | null;
  reminders: Reminder[];
};

export type TodayResponse = {
  today: Task[];
  overdue: Task[];
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  created_at: string;
};

export type NotificationPreferences = {
  id: string;
  push_enabled: boolean;
  quiet_hours_start: string | null;
  quiet_hours_end: string | null;
  retry_enabled: boolean;
  max_retries_per_task: number;
};
