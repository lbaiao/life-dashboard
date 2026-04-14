import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { Task, TodayResponse } from "../../types/api";

type Props = { token: string | null };

async function updateTask(token: string, taskId: string, action: "complete" | "skip" | "snooze") {
  const body =
    action === "snooze"
      ? JSON.stringify({ until: new Date(Date.now() + 60 * 60 * 1000).toISOString() })
      : undefined;
  return api<Task>(`/tasks/${taskId}/${action}`, { method: "PATCH", body, token });
}

function TaskCard({ task, onAction }: { task: Task; onAction: (taskId: string, action: "complete" | "skip" | "snooze") => void }) {
  return (
    <article className="card">
      <div>
        <p className="meta">{task.scheduled_for ? new Date(task.scheduled_for).toLocaleString() : "Unscheduled"}</p>
        <h3>{task.title}</h3>
        {task.description ? <p>{task.description}</p> : null}
      </div>
      <div className="actions">
        <button onClick={() => onAction(task.id, "complete")}>Complete</button>
        <button onClick={() => onAction(task.id, "snooze")}>Snooze</button>
        <button onClick={() => onAction(task.id, "skip")}>Skip</button>
      </div>
    </article>
  );
}

export function TodayScreen({ token }: Props) {
  const queryClient = useQueryClient();
  const todayQuery = useQuery({
    queryKey: ["today", token],
    queryFn: () => api<TodayResponse>("/tasks/today", { token }),
    enabled: Boolean(token),
  });
  const mutation = useMutation({
    mutationFn: ({ taskId, action }: { taskId: string; action: "complete" | "skip" | "snooze" }) => updateTask(token!, taskId, action),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["today", token] }),
  });

  if (!token) return <section className="empty">Log in with the demo account to see today’s tasks.</section>;
  if (todayQuery.isLoading) return <section className="empty">Loading today’s queue…</section>;
  if (todayQuery.isError) return <section className="empty">{(todayQuery.error as Error).message}</section>;

  const data = todayQuery.data!;
  return (
    <section className="stack">
      <div>
        <h2>Today</h2>
        {data.today.length === 0 ? <p className="empty">Nothing scheduled today.</p> : data.today.map((task) => <TaskCard key={task.id} task={task} onAction={(taskId, action) => mutation.mutate({ taskId, action })} />)}
      </div>
      <div>
        <h2>Overdue</h2>
        {data.overdue.length === 0 ? <p className="empty">No overdue tasks.</p> : data.overdue.map((task) => <TaskCard key={task.id} task={task} onAction={(taskId, action) => mutation.mutate({ taskId, action })} />)}
      </div>
    </section>
  );
}
