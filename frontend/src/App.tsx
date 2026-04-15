import { useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./api/client";
import { AuthPanel } from "./features/auth/AuthPanel";
import { ChatScreen } from "./features/chat/ChatScreen";
import { GoalsScreen } from "./features/goals/GoalsScreen";
import { SettingsScreen } from "./features/settings/SettingsScreen";
import { TodayScreen } from "./features/today/TodayScreen";
import type { AuthResponse, User } from "./types/api";

export default function App() {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(localStorage.getItem("token"));

  const meQuery = useQuery({
    queryKey: ["session-user", token],
    queryFn: () => api<User>("/auth/me", { token }),
    enabled: Boolean(token),
    retry: false,
  });

  useEffect(() => {
    if (!token) {
      return;
    }
    if (meQuery.isError) {
      localStorage.removeItem("token");
      setToken(null);
      queryClient.clear();
    }
  }, [meQuery.isError, queryClient, token]);

  function handleAuthenticated(response: AuthResponse) {
    localStorage.setItem("token", response.auth_token);
    setToken(response.auth_token);
    queryClient.setQueryData(["session-user", response.auth_token], response.user);
  }

  function handleLogout() {
    localStorage.removeItem("token");
    setToken(null);
    queryClient.clear();
  }

  const user = meQuery.data ?? null;

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Life Dashboard</p>
          <h1>Today first. Chat when it helps.</h1>
          {user ? <p className="empty">Signed in as {user.email}</p> : <p className="empty">Sign in or create an account to manage goals, templates, and today’s queue.</p>}
        </div>
        {user ? (
          <div className="stack compact-stack session-panel">
            <article className="card compact-card">
              <p className="meta">Session</p>
              <strong>{user.timezone}</strong>
            </article>
            <button onClick={handleLogout}>Log Out</button>
          </div>
        ) : (
          <AuthPanel onAuthenticated={handleAuthenticated} />
        )}
      </header>
      <nav className="tabs">
        <NavLink to="/">Today</NavLink>
        <NavLink to="/goals">Goals</NavLink>
        <NavLink to="/chat">Chat</NavLink>
        <NavLink to="/settings">Settings</NavLink>
      </nav>
      <main className="content">
        <Routes>
          <Route path="/" element={<TodayScreen token={token} />} />
          <Route path="/goals" element={<GoalsScreen token={token} />} />
          <Route path="/chat" element={<ChatScreen token={token} />} />
          <Route path="/settings" element={<SettingsScreen token={token} user={user} />} />
        </Routes>
      </main>
    </div>
  );
}
