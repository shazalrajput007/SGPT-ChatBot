import { streamChat } from "./stream.js";
import { addMessage, createBotMessage } from "./chat.js";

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

  const bot = createBotMessage();
  let full = "";

  try {
    await streamChat(message, (token) => {
      full += token;
      bot.update(full);
    });
    bot.finish(full);
  } catch (err) {
    if (full) {
      // jawab adhoora aa chuka tha to wo rehne dein, error alag dikhayein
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

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});