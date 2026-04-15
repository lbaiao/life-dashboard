import { FormEvent, useMemo, useState } from "react";
import { useMutation } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { AuthResponse } from "../../types/api";

type Mode = "login" | "register";

type Props = {
  onAuthenticated: (response: AuthResponse) => void;
};

const detectedTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

export function AuthPanel({ onAuthenticated }: Props) {
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [timezone, setTimezone] = useState(detectedTimezone);

  const submitLabel = useMemo(() => {
    if (mode === "login") {
      return "Log In";
    }
    return "Create Account";
  }, [mode]);

  const mutation = useMutation({
    mutationFn: () => {
      if (mode === "login") {
        return api<AuthResponse>("/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });
      }

      return api<AuthResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, password, timezone }),
      });
    },
    onSuccess: (response) => {
      onAuthenticated(response);
      setPassword("");
    },
  });

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    mutation.mutate();
  }

  return (
    <section className="card auth-panel">
      <div className="segmented">
        <button className={mode === "login" ? "primary" : ""} type="button" onClick={() => setMode("login")}>
          Log In
        </button>
        <button className={mode === "register" ? "primary" : ""} type="button" onClick={() => setMode("register")}>
          Register
        </button>
      </div>
      <form className="stack compact-stack" onSubmit={onSubmit}>
        <label className="field">
          <span className="meta">Email</span>
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" required />
        </label>
        <label className="field">
          <span className="meta">Password</span>
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 8 characters" required minLength={8} />
        </label>
        {mode === "register" ? (
          <label className="field">
            <span className="meta">Timezone</span>
            <input type="text" value={timezone} onChange={(event) => setTimezone(event.target.value)} placeholder="Pacific/Auckland" required />
          </label>
        ) : null}
        {mutation.isError ? <p className="error-text">{(mutation.error as Error).message}</p> : null}
        <button className="primary" type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? "Submitting…" : submitLabel}
        </button>
      </form>
      <p className="empty">
        {mode === "login"
          ? "Use your existing account to access Today, Goals, Chat, and Settings."
          : "Create a new account with your timezone so scheduling lines up correctly."}
      </p>
    </section>
  );
}
