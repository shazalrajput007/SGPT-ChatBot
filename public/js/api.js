async function request(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const detail = typeof data.detail === "string" ? data.detail : `Server error (${res.status})`;
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

export function fetchConversations() {
  return request("/api/conversations");
}

export function fetchConversation(conversationId) {
  return request(`/api/conversations/${conversationId}`);
}

export function deleteConversation(conversationId) {
  return request(`/api/conversations/${conversationId}`, { method: "DELETE" });
}