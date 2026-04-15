import { FormEvent, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import { enablePushNotifications } from "../../lib/push";
import type { NotificationPreferences, User } from "../../types/api";

type Props = {
  token: string | null;
  user: User | null;
};

type PreferenceFormState = {
  push_enabled: boolean;
  quiet_hours_start: string;
  quiet_hours_end: string;
  retry_enabled: boolean;
  max_retries_per_task: string;
};

const emptyPreferences: PreferenceFormState = {
  push_enabled: false,
  quiet_hours_start: "",
  quiet_hours_end: "",
  retry_enabled: true,
  max_retries_per_task: "1",
};

function preferencesToForm(preferences: NotificationPreferences): PreferenceFormState {
  return {
    push_enabled: preferences.push_enabled,
    quiet_hours_start: preferences.quiet_hours_start ? preferences.quiet_hours_start.slice(0, 5) : "",
    quiet_hours_end: preferences.quiet_hours_end ? preferences.quiet_hours_end.slice(0, 5) : "",
    retry_enabled: preferences.retry_enabled,
    max_retries_per_task: String(preferences.max_retries_per_task),
  };
}

export function SettingsScreen({ token, user }: Props) {
  const queryClient = useQueryClient();
  const [timezone, setTimezone] = useState(user?.timezone ?? "");
  const [pushStatus, setPushStatus] = useState<string | null>(null);
  const [preferencesForm, setPreferencesForm] = useState<PreferenceFormState>(emptyPreferences);

  const preferencesQuery = useQuery({
    queryKey: ["prefs", token],
    queryFn: () => api<NotificationPreferences>("/notification-preferences", { token }),
    enabled: Boolean(token),
  });

  useEffect(() => {
    if (user?.timezone) {
      setTimezone(user.timezone);
    }
  }, [user?.timezone]);

  useEffect(() => {
    if (preferencesQuery.data) {
      setPreferencesForm(preferencesToForm(preferencesQuery.data));
    }
  }, [preferencesQuery.data]);

  const updateTimezoneMutation = useMutation({
    mutationFn: () =>
      api<User>("/auth/me", {
        method: "PATCH",
        token: token!,
        body: JSON.stringify({ timezone }),
      }),
    onSuccess: (updatedUser) => {
      queryClient.setQueryData(["session-user", token], updatedUser);
    },
  });

  const updatePreferencesMutation = useMutation({
    mutationFn: () =>
      api<NotificationPreferences>("/notification-preferences", {
        method: "PATCH",
        token: token!,
        body: JSON.stringify({
          push_enabled: preferencesForm.push_enabled,
          quiet_hours_start: preferencesForm.quiet_hours_start ? `${preferencesForm.quiet_hours_start}:00` : null,
          quiet_hours_end: preferencesForm.quiet_hours_end ? `${preferencesForm.quiet_hours_end}:00` : null,
          retry_enabled: preferencesForm.retry_enabled,
          max_retries_per_task: Number(preferencesForm.max_retries_per_task || 0),
        }),
      }),
    onSuccess: (preferences) => {
      queryClient.setQueryData(["prefs", token], preferences);
      setPreferencesForm(preferencesToForm(preferences));
    },
  });

  const registerPushMutation = useMutation({
    mutationFn: async () => {
      const deviceToken = await enablePushNotifications(token!);
      const preferences = await api<NotificationPreferences>("/notification-preferences", {
        method: "PATCH",
        token: token!,
        body: JSON.stringify({ push_enabled: true }),
      });
      return { deviceToken, preferences };
    },
    onSuccess: ({ preferences }) => {
      setPushStatus("Browser push is configured for this device.");
      queryClient.setQueryData(["prefs", token], preferences);
      setPreferencesForm(preferencesToForm(preferences));
    },
    onError: (error) => {
      setPushStatus((error as Error).message);
    },
  });

  function submitTimezone(event: FormEvent) {
    event.preventDefault();
    updateTimezoneMutation.mutate();
  }

  function submitPreferences(event: FormEvent) {
    event.preventDefault();
    updatePreferencesMutation.mutate();
  }

  function resetPreferences() {
    if (preferencesQuery.data) {
      setPreferencesForm(preferencesToForm(preferencesQuery.data));
    }
  }

  if (!token) return <section className="empty">Sign in to update settings.</section>;
  if (preferencesQuery.isLoading) return <section className="empty">Loading settings…</section>;
  if (preferencesQuery.isError) return <section className="empty">{(preferencesQuery.error as Error).message}</section>;

  return (
    <section className="stack">
      <h2>Settings</h2>

      <article className="card">
        <h3>Profile</h3>
        <form className="stack compact-stack" onSubmit={submitTimezone}>
          <label className="field">
            <span className="meta">Timezone</span>
            <input value={timezone} onChange={(event) => setTimezone(event.target.value)} placeholder="Pacific/Auckland" required />
          </label>
          {updateTimezoneMutation.isError ? <p className="error-text">{(updateTimezoneMutation.error as Error).message}</p> : null}
          <div className="actions">
            <button className="primary" type="submit" disabled={updateTimezoneMutation.isPending}>
              {updateTimezoneMutation.isPending ? "Saving…" : "Save Timezone"}
            </button>
          </div>
        </form>
      </article>

      <article className="card">
        <h3>Notifications</h3>
        <form className="stack compact-stack" onSubmit={submitPreferences}>
          <label className="toggle-row">
            <span>
              <strong>Push Reminders</strong>
              <span className="empty">Enable or disable reminder delivery for this account.</span>
            </span>
            <input
              type="checkbox"
              checked={preferencesForm.push_enabled}
              onChange={(event) => setPreferencesForm((current) => ({ ...current, push_enabled: event.target.checked }))}
            />
          </label>

          <div className="grid-two">
            <label className="field">
              <span className="meta">Quiet Hours Start</span>
              <input
                type="time"
                value={preferencesForm.quiet_hours_start}
                onChange={(event) => setPreferencesForm((current) => ({ ...current, quiet_hours_start: event.target.value }))}
              />
            </label>
            <label className="field">
              <span className="meta">Quiet Hours End</span>
              <input
                type="time"
                value={preferencesForm.quiet_hours_end}
                onChange={(event) => setPreferencesForm((current) => ({ ...current, quiet_hours_end: event.target.value }))}
              />
            </label>
          </div>

          <label className="toggle-row">
            <span>
              <strong>Retry Failed Reminders</strong>
              <span className="empty">If a reminder send fails, allow the system to retry later.</span>
            </span>
            <input
              type="checkbox"
              checked={preferencesForm.retry_enabled}
              onChange={(event) => setPreferencesForm((current) => ({ ...current, retry_enabled: event.target.checked }))}
            />
          </label>

          <label className="field">
            <span className="meta">Max Retries Per Task</span>
            <input
              type="number"
              min="0"
              value={preferencesForm.max_retries_per_task}
              onChange={(event) => setPreferencesForm((current) => ({ ...current, max_retries_per_task: event.target.value }))}
              disabled={!preferencesForm.retry_enabled}
            />
          </label>

          {updatePreferencesMutation.isError ? <p className="error-text">{(updatePreferencesMutation.error as Error).message}</p> : null}

          <div className="actions">
            <button className="primary" type="submit" disabled={updatePreferencesMutation.isPending}>
              {updatePreferencesMutation.isPending ? "Saving…" : "Save Preferences"}
            </button>
            <button type="button" onClick={resetPreferences} disabled={updatePreferencesMutation.isPending}>
              Reset
            </button>
            <button type="button" onClick={() => registerPushMutation.mutate()} disabled={registerPushMutation.isPending}>
              {registerPushMutation.isPending ? "Connecting…" : "Enable Browser Push"}
            </button>
          </div>
        </form>

        {pushStatus ? <p className="empty">{pushStatus}</p> : null}
        <p className="empty">
          Browser push still requires Firebase web config, a VAPID public key, notification permission, and HTTPS outside local development.
        </p>
      </article>
    </section>
  );
}
