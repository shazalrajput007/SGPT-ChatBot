import { sendMessage } from "./api.js";
import { addMessage, addTypingIndicator } from "./chat.js";

const form = document.getElementById("chat-form");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");

function setLoading(isLoading) {
  sendBtn.disabled = isLoading;
  input.disabled = isLoading;
}

function autoResize() {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

async function handleSubmit(event) {
  event.preventDefault();

  const message = input.value.trim();
  if (!message) return;

  addMessage("user", message);
  input.value = "";
  autoResize();
  setLoading(true);

  const typing = addTypingIndicator();

  try {
    const data = await sendMessage(message);
    typing.remove();
    addMessage("bot", data.reply);
  } catch (err) {
    typing.remove();
    addMessage("bot", `Error: ${err.message}`, "error");
  } finally {
    setLoading(false);
    input.focus();
  }
}

form.addEventListener("submit", handleSubmit);

input.addEventListener("input", autoResize);

// Enter = send, Shift+Enter = nayi line
// isComposing check Urdu/IME typing ke dauran galat submit se bachata hai
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});