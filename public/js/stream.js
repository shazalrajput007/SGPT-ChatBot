export async function streamChat(message, onToken) {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });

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

    // network chunk adhoore event par bhi toot sakta hai, isliye buffer use hota hai
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop(); // aakhri adhoora hissa agle chunk ke liye bacha lo

    for (const raw of events) {
      const line = raw.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;

      const evt = JSON.parse(line.slice(6));
      if (evt.type === "token") onToken(evt.content);
      else if (evt.type === "error") throw new Error(evt.message);
      else if (evt.type === "done") return;
    }
  }
}