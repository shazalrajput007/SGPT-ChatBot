import { redirectToLogin } from "./api.js";

export async function streamChat({ message, conversationId, onMeta, onToken }) {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId || null,
    }),
  });

  if (res.status === 401) {
    redirectToLogin();
    throw new Error("Login zaroori hai");
  }

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const detail = typeof data.detail === "string" ? data.detail : `Server error (${res.status})`;
    throw new Error(detail);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop();

    for (const raw of events) {
      const line = raw.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;

      const evt = JSON.parse(line.slice(6));
      if (evt.type === "meta") onMeta?.(evt);
      else if (evt.type === "token") onToken?.(evt.content);
      else if (evt.type === "error") throw new Error(evt.message);
      else if (evt.type === "done") return;
    }
  }
}