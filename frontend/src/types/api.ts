export type Goal = {
  id: string;
  title: string;
  description: string | null;
  status: "active" | "paused" | "completed";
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
