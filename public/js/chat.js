import { renderMarkdown } from "./markdown.js";

const messagesEl = document.getElementById("messages");
const emptyStateEl = document.getElementById("empty-state");

function scrollToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

export function addMessage(role, text, extraClass = "") {
  emptyStateEl?.remove();

  const wrapper = document.createElement("div");
  wrapper.className = `message ${role} ${extraClass}`.trim();

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text; // user ka text plain rakhte hain (XSS safe)

  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  scrollToBottom();
  return wrapper;
}

// Bot ka message: pehle typing dots, phir stream hote hue Markdown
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
    // har token par render karne ke bajaye frame mein ek baar render hota hai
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
    showError(message) {
      bubble.textContent = `Error: ${message}`;
      wrapper.classList.add("error");
    },
  };
}