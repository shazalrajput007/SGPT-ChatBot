import {
  deleteConversation,
  fetchConversation,
  fetchConversations,
  fetchMe,
  fetchModels,
  logout,
  redirectToLogin,
} from "./api.js";
import { addMessage, clearMessages, createBotMessage, loadMessages } from "./chat.js";
import { renderSidebar, renderUserFooter } from "./sidebar.js";
import { streamChat } from "./stream.js";

const form = document.getElementById("chat-form");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const newChatBtn = document.getElementById("new-chat-btn");
const chatTitleEl = document.getElementById("chat-title");
const sidebar = document.getElementById("sidebar");
const menuBtn = document.getElementById("menu-btn");
const backdrop = document.getElementById("sidebar-backdrop");
const modelSelect = document.getElementById("model-select");
const searchToggle = document.getElementById("search-toggle");

let activeConversationId = null;
let conversations = [];
let isBusy = false;
let selectedModel = null;

function setLoading(loading) {
  isBusy = loading;
  sendBtn.disabled = loading;
  input.disabled = loading;
}

function autoResize() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

function closeMobileSidebar() {
  sidebar.classList.remove("open");
  backdrop.classList.remove("open");
}

function syncUrl(conversationId) {
  const url = new URL(window.location.href);
  if (conversationId) url.searchParams.set("c", conversationId);
  else url.searchParams.delete("c");
  window.history.replaceState({}, "", url);
}

function drawSidebar() {
  renderSidebar(conversations, activeConversationId, {
    onSelect: selectConversation,
    onDelete: removeConversation,
  });
}

async function refreshSidebar() {
  try {
    conversations = await fetchConversations();
    drawSidebar();
  } catch (err) {
    console.error("Sidebar load failed:", err);
  }
}

async function selectConversation(conversationId) {
  if (isBusy) return;
  closeMobileSidebar();

  try {
    const conv = await fetchConversation(conversationId);
    activeConversationId = conv.id;
    chatTitleEl.textContent = conv.title;
    syncUrl(conv.id);
    loadMessages(conv.messages);
    drawSidebar();
  } catch (err) {
    startNewChat();
    addMessage("bot", `Error: ${err.message}`, "error");
  }
}

async function removeConversation(conversationId) {
  if (isBusy) return;
  try {
    await deleteConversation(conversationId);
    if (activeConversationId === conversationId) {
      startNewChat();
    }
    await refreshSidebar();
  } catch (err) {
    addMessage("bot", `Error: ${err.message}`, "error");
  }
}

function startNewChat() {
  if (isBusy) return;
  activeConversationId = null;
  chatTitleEl.textContent = "SGPT ChatBot";
  syncUrl(null);
  clearMessages();
  drawSidebar();
  closeMobileSidebar();
  input.focus();
}

async function initModels() {
  try {
    const data = await fetchModels();
    modelSelect.innerHTML = "";
    for (const m of data.models) {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = m.label;
      modelSelect.appendChild(opt);
    }
    const saved = localStorage.getItem("model");
    selectedModel = data.models.some((m) => m.id === saved) ? saved : data.default;
    modelSelect.value = selectedModel;
  } catch (err) {
    console.error("Models load failed:", err);
  }
}

modelSelect.addEventListener("change", () => {
  selectedModel = modelSelect.value;
  localStorage.setItem("model", selectedModel);
});

async function handleLogout() {
  try {
    await logout();
  } finally {
    redirectToLogin();
  }
}

async function handleSubmit(event) {
  event.preventDefault();

  const message = input.value.trim();
  if (!message || isBusy) return;

  addMessage("user", message);
  input.value = "";
  autoResize();
  setLoading(true);

  const bot = createBotMessage();
  let full = "";

  try {
    await streamChat({
      message,
      conversationId: activeConversationId,
      model: selectedModel,
      webSearch: searchToggle.checked,
      onStatus: (msg) => bot.setStatus(msg),
      onMeta: (meta) => {
        activeConversationId = meta.conversation_id;
        chatTitleEl.textContent = meta.title;
        syncUrl(meta.conversation_id);
      },
      onToken: (token) => {
        full += token;
        bot.update(full);
      },
    });
    bot.finish(full);
    await refreshSidebar();
  } catch (err) {
    if (full) {
      bot.finish(full);
      addMessage("bot", `Error: ${err.message}`, "error");
    } else {
      bot.showError(err.message);
    }
  } finally {
    setLoading(false);
    input.focus();
  }
}

form.addEventListener("submit", handleSubmit);
input.addEventListener("input", autoResize);
newChatBtn.addEventListener("click", startNewChat);

menuBtn.addEventListener("click", () => {
  sidebar.classList.toggle("open");
  backdrop.classList.toggle("open");
});
backdrop.addEventListener("click", closeMobileSidebar);

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});

// Page load par user, models, sidebar aur URL wala chat load karein
(async function init() {
  let user;
  try {
    user = await fetchMe();
  } catch {
    return; // 401 par api.js khud login page par bhej deta hai
  }
  renderUserFooter(user, handleLogout);

  await Promise.all([initModels(), refreshSidebar()]);
  const initialId = new URLSearchParams(window.location.search).get("c");
  if (initialId) {
    await selectConversation(initialId);
  }
})();
