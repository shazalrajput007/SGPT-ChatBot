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
  // textContent use kiya hai taake user ka text HTML ki tarah execute na ho (XSS se bachao)
  bubble.textContent = text;

  wrapper.appendChild(bubble);
  messagesEl.appendChild(wrapper);
  scrollToBottom();

  return wrapper;
}

export function addTypingIndicator() {
  const wrapper = addMessage("bot", "", "typing-wrapper");
  wrapper.querySelector(".bubble").innerHTML =
    '<div class="typing"><span></span><span></span><span></span></div>';
  return wrapper;
}