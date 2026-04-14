import { NavLink, Route, Routes } from "react-router-dom";
import { useState } from "react";

import { ChatScreen } from "./features/chat/ChatScreen";
import { GoalsScreen } from "./features/goals/GoalsScreen";
import { SettingsScreen } from "./features/settings/SettingsScreen";
import { TodayScreen } from "./features/today/TodayScreen";

export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem("token"));

  async function handleDemoLogin() {
    const response = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "demo@example.com", password: "password123" }),
    });
    const data = await response.json();
    localStorage.setItem("token", data.auth_token);
    setToken(data.auth_token);
  }

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Life Dashboard</p>
          <h1>Today first. Chat when it helps.</h1>
        </div>
        <button className="primary" onClick={handleDemoLogin}>
          {token ? "Refresh Demo Session" : "Use Demo Account"}
        </button>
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
          <Route path="/settings" element={<SettingsScreen token={token} />} />
        </Routes>
      </main>
    </div>
  );
}
