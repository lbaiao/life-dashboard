import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { Task, TodayResponse } from "../../types/api";

type Props = { token: string | null };
type TaskAction = "complete" | "skip" | "snooze";

async function updateTask(token: string, taskId: string, action: TaskAction) {
  const body =
    action === "snooze"
      ? JSON.stringify({ until: new Date(Date.now() + 60 * 60 * 1000).toISOString() })
      : undefined;
  return api<Task>(`/tasks/${taskId}/${action}`, { method: "PATCH", body, token });
}

function removeTask(data: TodayResponse | undefined, taskId: string): TodayResponse | undefined {
  if (!data) {
    return data;
  }
  return {
    today: data.today.filter((task) => task.id !== taskId),
    overdue: data.overdue.filter((task) => task.id !== taskId),
  };
}

function replaceTask(data: TodayResponse | undefined, nextTask: Task): TodayResponse | undefined {
  if (!data) {
    return data;
  }
  return {
    today: data.today.map((task) => (task.id === nextTask.id ? nextTask : task)),
    overdue: data.overdue.map((task) => (task.id === nextTask.id ? nextTask : task)),
  };
}

function TaskCard({ task, onAction, disabled }: { task: Task; onAction: (taskId: string, action: TaskAction) => void; disabled: boolean }) {
  return (
    <article className="card">
      <div>
        <p className="meta">{task.scheduled_for ? new Date(task.scheduled_for).toLocaleString() : "Unscheduled"}</p>
        <h3>{task.title}</h3>
        {task.description ? <p>{task.description}</p> : null}
      </div>
      <div className="actions">
        <button onClick={() => onAction(task.id, "complete")} disabled={disabled}>Complete</button>
        <button onClick={() => onAction(task.id, "snooze")} disabled={disabled}>Snooze 1h</button>
        <button onClick={() => onAction(task.id, "skip")} disabled={disabled}>Skip</button>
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
    mutationFn: ({ taskId, action }: { taskId: string; action: TaskAction }) => updateTask(token!, taskId, action),
    onMutate: async ({ taskId, action }) => {
      await queryClient.cancelQueries({ queryKey: ["today", token] });
      const previous = queryClient.getQueryData<TodayResponse>(["today", token]);
      queryClient.setQueryData<TodayResponse | undefined>(["today", token], (current) => {
        if (action === "snooze") {
          return current;
        }
        return removeTask(current, taskId);
      });
      return { previous, taskId };
    },
    onError: (_error, _variables, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["today", token], context.previous);
      }
    },
    onSuccess: (task, variables) => {
      queryClient.setQueryData<TodayResponse | undefined>(["today", token], (current) => {
        if (variables.action === "snooze") {
          return replaceTask(current, task);
        }
        return removeTask(current, task.id);
      });
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["today", token] }),
  });

  if (!token) return <section className="empty">Sign in to see today’s tasks.</section>;
  if (todayQuery.isLoading) return <section className="empty">Loading today’s queue…</section>;
  if (todayQuery.isError) return <section className="empty">{(todayQuery.error as Error).message}</section>;

  const data = todayQuery.data!;
  return (
    <section className="stack">
      {mutation.isError ? <p className="error-text">{(mutation.error as Error).message}</p> : null}
      <div>
        <h2>Today</h2>
        {data.today.length === 0 ? (
          <p className="empty">Nothing scheduled today.</p>
        ) : (
          data.today.map((task) => (
            <TaskCard key={task.id} task={task} onAction={(taskId, action) => mutation.mutate({ taskId, action })} disabled={mutation.isPending} />
          ))
        )}
      </div>
      <div>
        <h2>Overdue</h2>
        {data.overdue.length === 0 ? (
          <p className="empty">No overdue tasks.</p>
        ) : (
          data.overdue.map((task) => (
            <TaskCard key={task.id} task={task} onAction={(taskId, action) => mutation.mutate({ taskId, action })} disabled={mutation.isPending} />
          ))
        )}
      </div>
    </section>
  );
}
