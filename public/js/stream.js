export async function streamChat({ message, conversationId, model, webSearch, onMeta, onToken, onStatus }) {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      model,
      web_search: webSearch,
    }),
  });

  if (res.status === 401) {
    window.location.href = "/login.html";
    throw new Error("Unauthorized");
  }

  if (!res.ok || !res.body) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data.detail) msg = data.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(msg);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() ?? "";

    for (const rawEvent of parts) {
      let eventType = "";
      const dataLines = [];

      for (const line of rawEvent.split(/\r?\n/)) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }

      if (dataLines.length === 0) continue;
      const payload = JSON.parse(dataLines.join("\n"));
      const type = payload.type || eventType;

      if (type === "meta") {
        onMeta?.(payload);
      } else if (type === "status") {
        onStatus?.(payload.message);
      } else if (type === "token") {
        onToken?.(payload.content ?? payload.text ?? "");
      } else if (type === "error") {
        throw new Error(payload.message || payload.detail || "Streaming error");
      }
    }
  }
}
