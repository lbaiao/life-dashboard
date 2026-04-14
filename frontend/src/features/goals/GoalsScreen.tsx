import { useQuery } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { Goal } from "../../types/api";

export function GoalsScreen({ token }: { token: string | null }) {
  const query = useQuery({
    queryKey: ["goals", token],
    queryFn: () => api<Goal[]>("/goals", { token }),
    enabled: Boolean(token),
  });

  if (!token) return <section className="empty">Log in with the demo account to inspect goals.</section>;
  if (query.isLoading) return <section className="empty">Loading goals…</section>;
  if (query.isError) return <section className="empty">{(query.error as Error).message}</section>;

  return (
    <section className="stack">
      <h2>Goals</h2>
      {query.data!.map((goal) => (
        <article key={goal.id} className="card">
          <p className="meta">{goal.status}</p>
          <h3>{goal.title}</h3>
          {goal.description ? <p>{goal.description}</p> : null}
        </article>
      ))}
    </section>
  );
}
