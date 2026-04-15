import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import { enablePushNotifications } from "../../lib/push";
import type { NotificationPreferences, User } from "../../types/api";

export function SettingsScreen({ token, user }: { token: string | null; user: User | null }) {
  const queryClient = useQueryClient();
  const [pushStatus, setPushStatus] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["prefs", token],
    queryFn: () => api<NotificationPreferences>("/notification-preferences", { token }),
    enabled: Boolean(token),
  });
  const mutation = useMutation({
    mutationFn: (pushEnabled: boolean) =>
      api<NotificationPreferences>("/notification-preferences", {
        method: "PATCH",
        token: token!,
        body: JSON.stringify({ push_enabled: pushEnabled }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["prefs", token] }),
  });
  const registerPushMutation = useMutation({
    mutationFn: async () => {
      const deviceToken = await enablePushNotifications(token!);
      await api<NotificationPreferences>("/notification-preferences", {
        method: "PATCH",
        token: token!,
        body: JSON.stringify({ push_enabled: true }),
      });
      return deviceToken;
    },
    onSuccess: () => {
      setPushStatus("Browser push is configured for this device.");
      queryClient.invalidateQueries({ queryKey: ["prefs", token] });
    },
    onError: (error) => {
      setPushStatus((error as Error).message);
    },
  });

  if (!token) return <section className="empty">Sign in to update settings.</section>;
  if (query.isLoading) return <section className="empty">Loading settings…</section>;
  if (query.isError) return <section className="empty">{(query.error as Error).message}</section>;

  const prefs = query.data!;
  return (
    <section className="stack">
      <h2>Settings</h2>
      <article className="card">
        <p className="meta">Timezone</p>
        <h3>{user?.timezone ?? "Unknown"}</h3>
        <p className="empty">Timezone is currently set at registration time.</p>
      </article>
      <article className="card">
        <p className="meta">Push Reminders</p>
        <h3>{prefs.push_enabled ? "Enabled" : "Disabled"}</h3>
        <div className="actions">
          <button onClick={() => mutation.mutate(!prefs.push_enabled)} disabled={mutation.isPending}>
            Turn {prefs.push_enabled ? "off" : "on"}
          </button>
          <button onClick={() => registerPushMutation.mutate()} disabled={registerPushMutation.isPending}>
            {registerPushMutation.isPending ? "Connecting…" : "Enable Browser Push"}
          </button>
        </div>
        {mutation.isError ? <p className="error-text">{(mutation.error as Error).message}</p> : null}
        {pushStatus ? <p className="empty">{pushStatus}</p> : null}
        <p className="empty">
          Requires Firebase web config, a VAPID public key, notification permission, and HTTPS outside local development.
        </p>
      </article>
      <article className="card">
        <p className="meta">Quiet Hours</p>
        <h3>
          {prefs.quiet_hours_start ?? "Not set"} to {prefs.quiet_hours_end ?? "Not set"}
        </h3>
      </article>
    </section>
  );
}
