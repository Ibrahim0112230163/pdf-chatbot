const STORAGE_KEY = "bookwise-conversations-v1";
const messages = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const form = document.querySelector("#chat-form");
const input = document.querySelector("#question");
const sendButton = document.querySelector("#send");
const historyList = document.querySelector("#history");
const modeLabel = document.querySelector("#mode-label");

let conversations = loadConversations();
let activeId = null;
let sending = false;

function loadConversations() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(stored) ? stored.filter((chat) => chat && chat.id && Array.isArray(chat.messages)) : [];
  } catch {
    modeLabel.textContent = "History storage unavailable";
    return [];
  }
}

function saveConversations() {
  try {
    conversations = conversations.slice(0, 20);
    for (const chat of conversations) chat.messages = chat.messages.slice(-50);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
  } catch {
    showNotice("Could not save chat history in this browser.");
  }
}

function showNotice(text) {
  const notice = document.createElement("p");
  notice.className = "privacy-note";
  notice.textContent = text;
  messages.append(notice);
}

function renderHistory() {
  historyList.replaceChildren();
  for (const chat of conversations) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `history-item${chat.id === activeId ? " active" : ""}`;
    button.textContent = chat.title || "New chat";
    button.title = button.textContent;
    button.addEventListener("click", () => openConversation(chat.id));
    historyList.append(button);
  }
}

function addMessage(role, text, details = {}) {
  const wrapper = document.createElement("article");
  wrapper.className = `message ${role}`;
  const avatar = document.createElement("span");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "Y" : "B";
  const body = document.createElement("div");
  body.className = "message-body";
  const label = document.createElement("p");
  label.className = "message-role";
  label.textContent = role === "user" ? "You" : "Bookwise";
  body.append(label);
  if (details.typing) {
    const textNode = document.createElement("div");
    textNode.className = "typing";
    textNode.textContent = "Searching the book";
    body.append(textNode);
    wrapper.dataset.pending = "true";
  } else {
    const layout = document.createElement("div");
    const figureSources = (details.sources || []).filter((source) => source.type === "figure" && /^Figure \d+(?:\.\d+)+$/.test(source.label));
    layout.className = `answer-layout${figureSources.length ? "" : " no-figure"}`;
    const answer = document.createElement("div");
    answer.className = "message-text";
    answer.textContent = text;
    layout.append(answer);
    for (const source of figureSources) {
      const figure = document.createElement("figure");
      figure.className = "figure-card";
      const image = document.createElement("img");
      image.src = `/figures/${encodeURIComponent(source.label.replaceAll(" ", "_") + ".png")}`;
      image.alt = source.label;
      const caption = document.createElement("figcaption");
      caption.textContent = source.label;
      figure.append(image, caption);
      layout.append(figure);
    }
    body.append(layout);
    if (details.sources?.length) {
      const citations = document.createElement("div");
      citations.className = "sources";
      for (const source of details.sources) {
        const chip = document.createElement("span");
        chip.className = "source-chip";
        chip.textContent = `${source.label || source.section} · p. ${source.page}`;
        citations.append(chip);
      }
      body.append(citations);
    }
    if (details.metrics?.latency_ms !== undefined) {
      const meta = document.createElement("div");
      meta.className = "answer-meta";
      const seconds = (details.metrics.latency_ms / 1000).toFixed(2);
      const cost = details.metrics.estimated_cost_usd;
      meta.textContent = cost === null
        ? `Answered in ${seconds}s`
        : `Answered in ${seconds}s · estimated $${Number(cost).toFixed(6)}`;
      body.append(meta);
    }
  }
  wrapper.append(avatar, body);
  messages.append(wrapper);
  messages.scrollTop = messages.scrollHeight;
  return wrapper;
}

function openConversation(id) {
  activeId = id;
  const chat = conversations.find((entry) => entry.id === id);
  messages.replaceChildren();
  if (chat) {
    conversations = [chat, ...conversations.filter((entry) => entry.id !== id)];
    for (const message of chat.messages) {
      addMessage(message.role, message.text, message);
    }
  }
  renderHistory();
}

function newConversation() {
  activeId = null;
  messages.replaceChildren(welcome);
  renderHistory();
  input.focus();
}

function currentConversation() {
  let chat = conversations.find((entry) => entry.id === activeId);
  if (!chat) {
    chat = { id: crypto.randomUUID(), title: "New chat", messages: [] };
    activeId = chat.id;
    conversations.unshift(chat);
  }
  return chat;
}

async function submitQuestion(question) {
  if (sending || !question.trim()) return;
  sending = true;
  sendButton.disabled = true;
  welcome.remove();
  const chat = currentConversation();
  chat.title = chat.messages.length ? chat.title : question.trim().slice(0, 48);
  chat.messages.push({ role: "user", text: question.trim() });
  addMessage("user", question.trim());
  const pending = addMessage("assistant", "", { typing: true });
  const answerNode = pending.querySelector(".typing");
  let answer = "";
  let metadata = {};
  try {
    const response = await fetch("/ask/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question.trim() }),
    });
    if (!response.ok || !response.body) {
      throw new Error(`Request failed (${response.status}).`);
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";
      for (const event of events) {
        const line = event.split("\n").find((part) => part.startsWith("data: "));
        if (!line) continue;
        const data = JSON.parse(line.slice(6));
        if (data.type === "chunk") {
          answer += data.text;
          answerNode.textContent = answer;
        } else if (data.type === "done") {
          metadata = data;
        } else if (data.type === "error") {
          throw new Error(data.message);
        }
      }
      if (done) break;
    }
    if (metadata.type !== "done") throw new Error("The answer stream ended unexpectedly.");
    pending.remove();
    addMessage("assistant", answer, metadata);
    chat.messages.push({ role: "assistant", text: answer, ...metadata });
    saveConversations();
    renderHistory();
  } catch (error) {
    pending.remove();
    const message = error instanceof Error ? error.message : "The request failed.";
    addMessage("assistant", message);
    chat.messages.push({ role: "assistant", text: message });
    saveConversations();
  } finally {
    sending = false;
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value;
  input.value = "";
  input.style.height = "auto";
  submitQuestion(question);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 150)}px`;
});

document.querySelector("#new-chat").addEventListener("click", newConversation);
document.querySelectorAll(".suggestions button").forEach((button) => {
  button.addEventListener("click", () => submitQuestion(button.textContent));
});

renderHistory();
fetch("/health")
  .then((response) => response.ok ? response.json() : Promise.reject(new Error("Service unavailable")))
  .then((health) => { modeLabel.textContent = health.answer_mode === "openai" ? "Live model connected" : "Offline preview"; })
  .catch(() => { modeLabel.textContent = "Service unavailable"; });
