import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { NotificationPreferences } from "../../types/api";

export function SettingsScreen({ token }: { token: string | null }) {
  const queryClient = useQueryClient();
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

  if (!token) return <section className="empty">Log in with the demo account to update settings.</section>;
  if (query.isLoading) return <section className="empty">Loading settings…</section>;
  if (query.isError) return <section className="empty">{(query.error as Error).message}</section>;

  const prefs = query.data!;
  return (
    <section className="stack">
      <h2>Settings</h2>
      <article className="card">
        <p className="meta">Timezone</p>
        <h3>Pacific/Auckland</h3>
      </article>
      <article className="card">
        <p className="meta">Push Reminders</p>
        <h3>{prefs.push_enabled ? "Enabled" : "Disabled"}</h3>
        <button onClick={() => mutation.mutate(!prefs.push_enabled)}>
          Turn {prefs.push_enabled ? "off" : "on"}
        </button>
      </article>
      <article className="card">
        <p className="meta">Quiet Hours</p>
        <h3>{prefs.quiet_hours_start ?? "Not set"} to {prefs.quiet_hours_end ?? "Not set"}</h3>
      </article>
    </section>
  );
}
