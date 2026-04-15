import { FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { Goal, TaskTemplate } from "../../types/api";

type Props = { token: string | null };
type GoalStatus = Goal["status"];
type Priority = TaskTemplate["priority"];
type TaskType = TaskTemplate["task_type"];
type WindowValue = "morning" | "afternoon" | "evening" | "anytime";
type RecurrenceMode = "weekly_count" | "specific_days";

type GoalFormState = {
  title: string;
  description: string;
  status: GoalStatus;
};

type TemplateFormState = {
  title: string;
  description: string;
  goal_id: string;
  task_type: TaskType;
  recurrence_mode: RecurrenceMode;
  times_per_week: string;
  specific_days: string[];
  preferred_window: WindowValue;
  estimated_duration_minutes: string;
  priority: Priority;
};

const weekdayOptions = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];

const emptyGoalForm: GoalFormState = {
  title: "",
  description: "",
  status: "active",
};

const emptyTemplateForm: TemplateFormState = {
  title: "",
  description: "",
  goal_id: "",
  task_type: "one_off",
  recurrence_mode: "weekly_count",
  times_per_week: "3",
  specific_days: ["mon", "wed", "fri"],
  preferred_window: "morning",
  estimated_duration_minutes: "30",
  priority: "medium",
};

function normalizeGoalCreatePayload(form: GoalFormState) {
  return {
    title: form.title.trim(),
    description: form.description.trim() || null,
  };
}

function normalizeGoalUpdatePayload(form: GoalFormState) {
  return {
    title: form.title.trim(),
    description: form.description.trim() || null,
    status: form.status,
  };
}

function recurrenceForForm(form: TemplateFormState) {
  if (form.task_type !== "recurring") {
    return null;
  }

  if (form.recurrence_mode === "specific_days") {
    return {
      type: "specific_days",
      days: form.specific_days,
    };
  }

  return {
    type: "weekly_count",
    times_per_week: Number(form.times_per_week || 0),
  };
}

function normalizeTemplateCreatePayload(form: TemplateFormState) {
  return {
    title: form.title.trim(),
    description: form.description.trim() || null,
    goal_id: form.goal_id || null,
    task_type: form.task_type,
    recurrence_rule_json: recurrenceForForm(form),
    preferred_time_windows_json: [form.preferred_window],
    estimated_duration_minutes: form.estimated_duration_minutes ? Number(form.estimated_duration_minutes) : null,
    priority: form.priority,
  };
}

function normalizeTemplateUpdatePayload(form: TemplateFormState) {
  return {
    title: form.title.trim(),
    description: form.description.trim() || null,
    goal_id: form.goal_id || null,
    recurrence_rule_json: recurrenceForForm(form),
    preferred_time_windows_json: [form.preferred_window],
    estimated_duration_minutes: form.estimated_duration_minutes ? Number(form.estimated_duration_minutes) : null,
    priority: form.priority,
  };
}

function templateToForm(template: TaskTemplate): TemplateFormState {
  const recurrence = template.recurrence_rule_json ?? {};
  const recurrenceType = recurrence.type === "specific_days" ? "specific_days" : "weekly_count";
  return {
    title: template.title,
    description: template.description ?? "",
    goal_id: template.goal_id ?? "",
    task_type: template.task_type,
    recurrence_mode: recurrenceType,
    times_per_week: String(typeof recurrence.times_per_week === "number" ? recurrence.times_per_week : 3),
    specific_days: Array.isArray(recurrence.days) ? recurrence.days.filter((value): value is string => typeof value === "string") : ["mon", "wed", "fri"],
    preferred_window: ((template.preferred_time_windows_json?.[0] ?? "morning") as WindowValue),
    estimated_duration_minutes: template.estimated_duration_minutes ? String(template.estimated_duration_minutes) : "",
    priority: template.priority,
  };
}

function GoalEditor({
  initialValue,
  submitLabel,
  onSubmit,
  isPending,
}: {
  initialValue: GoalFormState;
  submitLabel: string;
  onSubmit: (form: GoalFormState) => void;
  isPending: boolean;
}) {
  const [form, setForm] = useState<GoalFormState>(initialValue);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    onSubmit(form);
  }

  return (
    <form className="stack compact-stack" onSubmit={handleSubmit}>
      <label className="field">
        <span className="meta">Title</span>
        <input value={form.title} onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))} required />
      </label>
      <label className="field">
        <span className="meta">Description</span>
        <textarea value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} rows={3} />
      </label>
      <label className="field">
        <span className="meta">Status</span>
        <select value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value as GoalStatus }))}>
          <option value="active">Active</option>
          <option value="paused">Paused</option>
          <option value="completed">Completed</option>
        </select>
      </label>
      <button className="primary" type="submit" disabled={isPending}>
        {isPending ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}

function TemplateEditor({
  goals,
  initialValue,
  submitLabel,
  onSubmit,
  isPending,
  canEditType = true,
}: {
  goals: Goal[];
  initialValue: TemplateFormState;
  submitLabel: string;
  onSubmit: (form: TemplateFormState) => void;
  isPending: boolean;
  canEditType?: boolean;
}) {
  const [form, setForm] = useState<TemplateFormState>(initialValue);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    onSubmit(form);
  }

  function toggleDay(day: string) {
    setForm((current) => {
      const specific_days = current.specific_days.includes(day)
        ? current.specific_days.filter((value) => value !== day)
        : [...current.specific_days, day];
      return { ...current, specific_days };
    });
  }

  return (
    <form className="stack compact-stack" onSubmit={handleSubmit}>
      <label className="field">
        <span className="meta">Title</span>
        <input value={form.title} onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))} required />
      </label>
      <label className="field">
        <span className="meta">Description</span>
        <textarea value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} rows={3} />
      </label>
      <div className="grid-two">
        <label className="field">
          <span className="meta">Goal</span>
          <select value={form.goal_id} onChange={(event) => setForm((current) => ({ ...current, goal_id: event.target.value }))}>
            <option value="">No linked goal</option>
            {goals.map((goal) => (
              <option key={goal.id} value={goal.id}>
                {goal.title}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="meta">Priority</span>
          <select value={form.priority} onChange={(event) => setForm((current) => ({ ...current, priority: event.target.value as Priority }))}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
      </div>
      <div className="grid-two">
        <label className="field">
          <span className="meta">Type</span>
          <select value={form.task_type} onChange={(event) => setForm((current) => ({ ...current, task_type: event.target.value as TaskType }))} disabled={!canEditType}>
            <option value="one_off">One-Off</option>
            <option value="recurring">Recurring</option>
          </select>
        </label>
        <label className="field">
          <span className="meta">Time Window</span>
          <select value={form.preferred_window} onChange={(event) => setForm((current) => ({ ...current, preferred_window: event.target.value as WindowValue }))}>
            <option value="morning">Morning</option>
            <option value="afternoon">Afternoon</option>
            <option value="evening">Evening</option>
            <option value="anytime">Anytime</option>
          </select>
        </label>
      </div>
      <label className="field">
        <span className="meta">Estimated Minutes</span>
        <input type="number" min="1" value={form.estimated_duration_minutes} onChange={(event) => setForm((current) => ({ ...current, estimated_duration_minutes: event.target.value }))} />
      </label>
      {form.task_type === "recurring" ? (
        <article className="subpanel">
          <div className="grid-two">
            <label className="field">
              <span className="meta">Recurrence Mode</span>
              <select value={form.recurrence_mode} onChange={(event) => setForm((current) => ({ ...current, recurrence_mode: event.target.value as RecurrenceMode }))}>
                <option value="weekly_count">Times Per Week</option>
                <option value="specific_days">Specific Days</option>
              </select>
            </label>
            {form.recurrence_mode === "weekly_count" ? (
              <label className="field">
                <span className="meta">Times Per Week</span>
                <input type="number" min="1" value={form.times_per_week} onChange={(event) => setForm((current) => ({ ...current, times_per_week: event.target.value }))} />
              </label>
            ) : null}
          </div>
          {form.recurrence_mode === "specific_days" ? (
            <div className="day-picker">
              {weekdayOptions.map((day) => (
                <button key={day} type="button" className={form.specific_days.includes(day) ? "primary" : ""} onClick={() => toggleDay(day)}>
                  {day.toUpperCase()}
                </button>
              ))}
            </div>
          ) : null}
        </article>
      ) : null}
      <button className="primary" type="submit" disabled={isPending}>
        {isPending ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}

function TemplateListItem({
  template,
  linkedGoalTitle,
  onEdit,
  onToggleActive,
  isPending,
}: {
  template: TaskTemplate;
  linkedGoalTitle: string | null;
  onEdit: () => void;
  onToggleActive: () => void;
  isPending: boolean;
}) {
  return (
    <article className="subpanel">
      <p className="meta">
        {template.task_type} · {template.priority} · {template.active ? "active" : "paused"}
      </p>
      <h4>{template.title}</h4>
      {template.description ? <p>{template.description}</p> : null}
      {linkedGoalTitle ? <p className="empty">Linked to {linkedGoalTitle}</p> : null}
      <div className="actions">
        <button onClick={onEdit} disabled={isPending}>Edit</button>
        <button onClick={onToggleActive} disabled={isPending}>{template.active ? "Pause" : "Resume"}</button>
      </div>
    </article>
  );
}

function GoalStatusActions({
  goal,
  onChangeStatus,
  disabled,
}: {
  goal: Goal;
  onChangeStatus: (status: GoalStatus) => void;
  disabled: boolean;
}) {
  return (
    <div className="actions">
      {goal.status !== "active" ? (
        <button onClick={() => onChangeStatus("active")} disabled={disabled}>
          Mark Active
        </button>
      ) : null}
      {goal.status !== "paused" ? (
        <button onClick={() => onChangeStatus("paused")} disabled={disabled}>
          Pause Goal
        </button>
      ) : null}
      {goal.status !== "completed" ? (
        <button onClick={() => onChangeStatus("completed")} disabled={disabled}>
          Complete Goal
        </button>
      ) : null}
    </div>
  );
}

function GoalSection({
  title,
  description,
  goals,
  templatesByGoalId,
  allGoals,
  editingGoalId,
  editingTemplateId,
  setEditingGoalId,
  setEditingTemplateId,
  updateGoalMutation,
  updateTemplateMutation,
  toggleTemplateMutation,
}: {
  title: string;
  description: string;
  goals: Goal[];
  templatesByGoalId: Map<string, TaskTemplate[]>;
  allGoals: Goal[];
  editingGoalId: string | null;
  editingTemplateId: string | null;
  setEditingGoalId: (goalId: string | null) => void;
  setEditingTemplateId: (templateId: string | null) => void;
  updateGoalMutation: ReturnType<typeof useMutation<Goal, Error, { goalId: string; form: GoalFormState }>>;
  updateTemplateMutation: ReturnType<typeof useMutation<TaskTemplate, Error, { templateId: string; form: TemplateFormState }>>;
  toggleTemplateMutation: ReturnType<typeof useMutation<TaskTemplate, Error, { templateId: string; active: boolean }>>;
}) {
  return (
    <section className="stack">
      <div className="section-heading">
        <div>
          <h2>{title}</h2>
          <p className="empty">{description}</p>
        </div>
        <div className="summary-pill">{goals.length} goal{goals.length === 1 ? "" : "s"}</div>
      </div>
      {goals.length === 0 ? <article className="card empty-state-card"><p className="empty">Nothing in this section yet.</p></article> : null}
      {goals.map((goal) => {
        const linkedTemplates = templatesByGoalId.get(goal.id) ?? [];
        const activeLinkedTemplates = linkedTemplates.filter((template) => template.active);
        const pausedLinkedTemplates = linkedTemplates.filter((template) => !template.active);
        const isEditing = editingGoalId === goal.id;
        return (
          <article key={goal.id} className="card goal-card">
            {isEditing ? (
              <>
                <GoalEditor
                  initialValue={{ title: goal.title, description: goal.description ?? "", status: goal.status }}
                  submitLabel="Save Goal"
                  onSubmit={(form) => updateGoalMutation.mutate({ goalId: goal.id, form })}
                  isPending={updateGoalMutation.isPending}
                />
                <div className="actions">
                  <button onClick={() => setEditingGoalId(null)}>Cancel</button>
                </div>
              </>
            ) : (
              <>
                <div className="goal-header">
                  <div>
                    <p className="meta">{goal.status}</p>
                    <h3>{goal.title}</h3>
                  </div>
                  <div className="goal-summary">
                    <div className="summary-pill">{linkedTemplates.length} template{linkedTemplates.length === 1 ? "" : "s"}</div>
                    <div className="summary-pill subtle-pill">{activeLinkedTemplates.length} active</div>
                  </div>
                </div>
                {goal.description ? <p>{goal.description}</p> : <p className="empty">No description yet.</p>}
                <div className="actions">
                  <button onClick={() => setEditingGoalId(goal.id)}>Edit Goal</button>
                </div>
                <GoalStatusActions
                  goal={goal}
                  onChangeStatus={(status) =>
                    updateGoalMutation.mutate({
                      goalId: goal.id,
                      form: {
                        title: goal.title,
                        description: goal.description ?? "",
                        status,
                      },
                    })
                  }
                  disabled={updateGoalMutation.isPending}
                />
              </>
            )}
            <div className="goal-linked-panel">
              <div className="section-heading">
                <div>
                  <p className="meta">Linked Templates</p>
                  <p className="empty">Shows the recurring or one-off work attached to this goal.</p>
                </div>
              </div>
              {linkedTemplates.length === 0 ? <p className="empty">No templates linked to this goal yet.</p> : null}
              <div className="linked-template-summary">
                {activeLinkedTemplates.length > 0 ? (
                  <span className="summary-pill">{activeLinkedTemplates.length} active templates</span>
                ) : null}
                {pausedLinkedTemplates.length > 0 ? (
                  <span className="summary-pill subtle-pill">{pausedLinkedTemplates.length} paused templates</span>
                ) : null}
              </div>
              {linkedTemplates.map((template) => (
                <div key={template.id}>
                  {editingTemplateId === template.id ? (
                    <>
                      <TemplateEditor
                        goals={allGoals}
                        initialValue={templateToForm(template)}
                        submitLabel="Save Template"
                        onSubmit={(form) => updateTemplateMutation.mutate({ templateId: template.id, form })}
                        isPending={updateTemplateMutation.isPending}
                        canEditType={false}
                      />
                      <div className="actions">
                        <button onClick={() => setEditingTemplateId(null)}>Cancel</button>
                      </div>
                    </>
                  ) : (
                    <TemplateListItem
                      template={template}
                      linkedGoalTitle={goal.title}
                      onEdit={() => setEditingTemplateId(template.id)}
                      onToggleActive={() => toggleTemplateMutation.mutate({ templateId: template.id, active: template.active })}
                      isPending={toggleTemplateMutation.isPending || updateTemplateMutation.isPending}
                    />
                  )}
                </div>
              ))}
            </div>
          </article>
        );
      })}
    </section>
  );
}

export function GoalsScreen({ token }: Props) {
  const queryClient = useQueryClient();
  const [editingGoalId, setEditingGoalId] = useState<string | null>(null);
  const [editingTemplateId, setEditingTemplateId] = useState<string | null>(null);

  const goalsQuery = useQuery({
    queryKey: ["goals", token],
    queryFn: () => api<Goal[]>("/goals", { token }),
    enabled: Boolean(token),
  });
  const templatesQuery = useQuery({
    queryKey: ["task-templates", token],
    queryFn: () => api<TaskTemplate[]>("/task-templates", { token }),
    enabled: Boolean(token),
  });

  const createGoalMutation = useMutation({
    mutationFn: (form: GoalFormState) =>
      api<Goal>("/goals", {
        method: "POST",
        token: token!,
        body: JSON.stringify(normalizeGoalCreatePayload(form)),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["goals", token] }),
  });

  const updateGoalMutation = useMutation({
    mutationFn: ({ goalId, form }: { goalId: string; form: GoalFormState }) =>
      api<Goal>(`/goals/${goalId}`, {
        method: "PATCH",
        token: token!,
        body: JSON.stringify(normalizeGoalUpdatePayload(form)),
      }),
    onSuccess: () => {
      setEditingGoalId(null);
      queryClient.invalidateQueries({ queryKey: ["goals", token] });
    },
  });

  const createTemplateMutation = useMutation({
    mutationFn: (form: TemplateFormState) =>
      api<TaskTemplate>("/task-templates", {
        method: "POST",
        token: token!,
        body: JSON.stringify(normalizeTemplateCreatePayload(form)),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task-templates", token] }),
  });

  const updateTemplateMutation = useMutation({
    mutationFn: ({ templateId, form }: { templateId: string; form: TemplateFormState }) =>
      api<TaskTemplate>(`/task-templates/${templateId}`, {
        method: "PATCH",
        token: token!,
        body: JSON.stringify(normalizeTemplateUpdatePayload(form)),
      }),
    onSuccess: () => {
      setEditingTemplateId(null);
      queryClient.invalidateQueries({ queryKey: ["task-templates", token] });
    },
  });

  const toggleTemplateMutation = useMutation({
    mutationFn: ({ templateId, active }: { templateId: string; active: boolean }) =>
      api<TaskTemplate>(`/task-templates/${templateId}/${active ? "pause" : "resume"}`, {
        method: "POST",
        token: token!,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["task-templates", token] }),
  });

  const activeError =
    (goalsQuery.error as Error | undefined)?.message ||
    (templatesQuery.error as Error | undefined)?.message ||
    (createGoalMutation.error as Error | undefined)?.message ||
    (updateGoalMutation.error as Error | undefined)?.message ||
    (createTemplateMutation.error as Error | undefined)?.message ||
    (updateTemplateMutation.error as Error | undefined)?.message ||
    (toggleTemplateMutation.error as Error | undefined)?.message;

  const goals = goalsQuery.data ?? [];
  const templates = templatesQuery.data ?? [];

  const templatesByGoalId = useMemo(() => {
    const grouped = new Map<string, TaskTemplate[]>();
    for (const template of templates) {
      if (!template.goal_id) {
        continue;
      }
      const current = grouped.get(template.goal_id) ?? [];
      current.push(template);
      grouped.set(template.goal_id, current);
    }
    return grouped;
  }, [templates]);

  const standaloneTemplates = useMemo(
    () => templates.filter((template) => !template.goal_id),
    [templates],
  );
  const activeGoals = useMemo(() => goals.filter((goal) => goal.status === "active"), [goals]);
  const inactiveGoals = useMemo(() => goals.filter((goal) => goal.status !== "active"), [goals]);

  if (!token) return <section className="empty">Sign in to manage goals and templates.</section>;
  if (goalsQuery.isLoading || templatesQuery.isLoading) return <section className="empty">Loading goals and templates…</section>;

  return (
    <section className="stack">
      {activeError ? <p className="error-text">{activeError}</p> : null}

      <article className="card">
        <h2>Create Goal</h2>
        <GoalEditor initialValue={emptyGoalForm} submitLabel="Create Goal" onSubmit={(form) => createGoalMutation.mutate(form)} isPending={createGoalMutation.isPending} />
      </article>

      <article className="card">
        <h2>Create Task Template</h2>
        <TemplateEditor goals={goals} initialValue={emptyTemplateForm} submitLabel="Create Template" onSubmit={(form) => createTemplateMutation.mutate(form)} isPending={createTemplateMutation.isPending} />
      </article>

      {goals.length === 0 ? <article className="card empty-state-card"><p className="empty">No goals yet. Create one above to start grouping your templates into outcomes.</p></article> : null}

      <GoalSection
        title="Active Goals"
        description="Current goals with the work linked to them."
        goals={activeGoals}
        templatesByGoalId={templatesByGoalId}
        allGoals={goals}
        editingGoalId={editingGoalId}
        editingTemplateId={editingTemplateId}
        setEditingGoalId={setEditingGoalId}
        setEditingTemplateId={setEditingTemplateId}
        updateGoalMutation={updateGoalMutation}
        updateTemplateMutation={updateTemplateMutation}
        toggleTemplateMutation={toggleTemplateMutation}
      />

      <GoalSection
        title="Paused And Completed"
        description="Goals that are not currently active, kept visible for context and reactivation."
        goals={inactiveGoals}
        templatesByGoalId={templatesByGoalId}
        allGoals={goals}
        editingGoalId={editingGoalId}
        editingTemplateId={editingTemplateId}
        setEditingGoalId={setEditingGoalId}
        setEditingTemplateId={setEditingTemplateId}
        updateGoalMutation={updateGoalMutation}
        updateTemplateMutation={updateTemplateMutation}
        toggleTemplateMutation={toggleTemplateMutation}
      />

      <article className="card">
        <h2>Standalone Templates</h2>
        <p className="empty">Templates without a linked goal stay visible here so they do not get lost.</p>
        {standaloneTemplates.length === 0 ? <p className="empty">Every template is currently linked to a goal.</p> : null}
        {standaloneTemplates.map((template) => (
          <div key={template.id}>
            {editingTemplateId === template.id ? (
              <>
                <TemplateEditor
                  goals={goals}
                  initialValue={templateToForm(template)}
                  submitLabel="Save Template"
                  onSubmit={(form) => updateTemplateMutation.mutate({ templateId: template.id, form })}
                  isPending={updateTemplateMutation.isPending}
                  canEditType={false}
                />
                <div className="actions">
                  <button onClick={() => setEditingTemplateId(null)}>Cancel</button>
                </div>
              </>
            ) : (
              <TemplateListItem
                template={template}
                linkedGoalTitle={null}
                onEdit={() => setEditingTemplateId(template.id)}
                onToggleActive={() => toggleTemplateMutation.mutate({ templateId: template.id, active: template.active })}
                isPending={toggleTemplateMutation.isPending || updateTemplateMutation.isPending}
              />
            )}
          </div>
        ))}
      </article>
    </section>
  );
}
