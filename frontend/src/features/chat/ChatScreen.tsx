import { FormEvent, useState } from "react";
import { useMutation } from "@tanstack/react-query";

import { api } from "../../api/client";
import type { ChatMessage } from "../../types/api";

type ChatResponse = {
  assistant_message: string;
  messages: ChatMessage[];
};

export function ChatScreen({ token }: { token: string | null }) {
  const [message, setMessage] = useState("Remind me to buy groceries every Saturday morning");
  const mutation = useMutation({
    mutationFn: (body: string) => api<ChatResponse>("/chat/message", { method: "POST", body: JSON.stringify({ message: body }), token: token! }),
  });

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    mutation.mutate(message);
  }

  if (!token) return <section className="empty">Sign in to use chat.</section>;

  return (
    <section className="stack">
      <h2>Chat</h2>
      <div className="chat-log">
        {(mutation.data?.messages ?? []).map((item) => (
          <article key={item.id} className={`chat-bubble ${item.role}`}>
            <p className="meta">{item.role}</p>
            <p>{item.content}</p>
          </article>
        ))}
      </div>
      <form className="composer" onSubmit={onSubmit}>
        <textarea value={message} onChange={(event) => setMessage(event.target.value)} rows={4} />
        {mutation.isError ? <p className="error-text">{(mutation.error as Error).message}</p> : null}
        <button className="primary" type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? "Sending…" : "Send"}
        </button>
      </form>
    </section>
  );
}
