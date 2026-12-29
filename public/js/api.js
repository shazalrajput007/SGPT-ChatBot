export function redirectToLogin() {
  window.location.href = "/login.html";
}

async function request(url, options = {}) {
  const res = await fetch(url, { cache: "no-store", ...options });

  if (res.status === 401) {
    redirectToLogin();
    throw new Error("Login zaroori hai");
  }

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const detail = typeof data.detail === "string" ? data.detail : `Server error (${res.status})`;
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

export function fetchMe() {
  return request("/api/auth/me");
}

export async function logout() {
  await request("/api/auth/logout", { method: "POST" });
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

export function fetchModels() {
  return request("/api/models");
}

export function fetchMemories() {
  return request("/api/memories");
}

export function deleteMemory(id) {
  return request(`/api/memories/${id}`, { method: "DELETE" });
}

export function deleteAllMemories() {
  return request("/api/memories", { method: "DELETE" });
}