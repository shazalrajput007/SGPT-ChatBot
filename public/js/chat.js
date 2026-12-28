import { renderMarkdown } from "./markdown.js";

const messagesEl = document.getElementById("messages");

function scrollToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function showEmptyState() {
  messagesEl.innerHTML = `
    <div class="empty-state" id="empty-state">
      <h2>Kya poochna chahte hain?</h2>
      <p>Neeche likhein aur Enter dabayein.</p>
    </div>
  `;
}

export function clearMessages() {
  showEmptyState();
}

export function addMessage(role, text, extraClass = "") {
  document.getElementById("empty-state")?.remove();

  const wrapper = document.createElement("div");
  wrapper.className = `message ${role} ${extraClass}`.trim();

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (role === "bot" && text && !extraClass.includes("error")) {
    bubble.classList.add("markdown");
    bubble.innerHTML = renderMarkdown(text);
  } else {
    bubble.textContent = text;
  }

  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  scrollToBottom();
  return wrapper;
}

export function loadMessages(messages) {
  messagesEl.innerHTML = "";
  if (!messages.length) {
    showEmptyState();
    return;
  }
  for (const msg of messages) {
    const role = msg.role === "assistant" ? "bot" : "user";
    addMessage(role, msg.content);
  }
}

export function createBotMessage() {
  const wrapper = addMessage("bot", "");
  const bubble = wrapper.querySelector(".bubble");
  bubble.classList.add("markdown");
  bubble.innerHTML = '<div class="typing"><span></span><span></span><span></span></div>';

  let latest = "";
  let scheduled = false;

  const paint = () => {
    scheduled = false;
    bubble.innerHTML = renderMarkdown(latest);
    scrollToBottom();
  };

  return {
    update(text) {
      latest = text;
      if (!scheduled) {
        scheduled = true;
        requestAnimationFrame(paint);
      }
    },
    finish(text) {
      latest = text;
      paint();
    },
    setStatus(message) {
      if (latest) return;
      bubble.innerHTML = "";
      const el = document.createElement("div");
      el.className = "tool-status";
      el.textContent = message;
      bubble.appendChild(el);
    },
    showError(message) {
      bubble.textContent = `Error: ${message}`;
      wrapper.classList.add("error");
    },
  };
}