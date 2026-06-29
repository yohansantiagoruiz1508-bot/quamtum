const state = {
  conversationId: localStorage.getItem("fisicabot_conversation_id") || null,
  lastAnswer: "",
  user: null,
};

const messages = document.querySelector("#messages");
const form = document.querySelector("#chatForm");
const input = document.querySelector("#messageInput");
const fileInput = document.querySelector("#fileInput");
const attachmentStrip = document.querySelector("#attachmentStrip");
const welcomeCard = document.querySelector("#welcomeCard");
const historyList = document.querySelector("#historyList");
const favoritesList = document.querySelector("#favoritesList");
const examplesList = document.querySelector("#examplesList");
const accountModal = document.querySelector("#accountModal");

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  }[char]));
}

function formatText(value) {
  return escapeHtml(value).replace(/\n/g, "<br>");
}

function scrollChatToBottom() {
  requestAnimationFrame(() => {
    messages.scrollTop = messages.scrollHeight;
  });
}

function addMessage(role, content, meta = {}) {
  welcomeCard.style.display = "none";
  const bubble = document.createElement("article");
  bubble.className = `message ${role}`;
  bubble.innerHTML = formatText(content);

  if (role === "assistant") {
    state.lastAnswer = content;
    const metaLine = document.createElement("div");
    metaLine.className = "message-meta";
    metaLine.innerHTML = `<span>Tema: ${escapeHtml(meta.topic || "Física")}</span>`;
    bubble.appendChild(metaLine);

    const actions = document.createElement("div");
    actions.className = "feedback-buttons";
    actions.innerHTML = `
      <button type="button" data-action="favorite">Guardar favorito</button>
      <button type="button" data-rating="positive">Útil</button>
      <button type="button" data-rating="negative">Revisar</button>
    `;
    actions.addEventListener("click", async (event) => {
      const action = event.target.dataset.action;
      const rating = event.target.dataset.rating;
      if (action === "favorite") {
        saveFavorite(content, meta.topic || "Física");
        event.target.textContent = "Guardado";
        event.target.classList.add("selected");
      }
      if (rating === "positive") {
        await sendFeedback("positive", "Respuesta marcada como util.");
        event.target.textContent = "Marcado útil";
        event.target.classList.add("selected");
      }
      if (rating === "negative") {
        showReviewBox(bubble, event.target);
      }
    });
    bubble.appendChild(actions);

    if (meta.graph) {
      const graphCard = document.createElement("div");
      graphCard.className = "graph-card";
      graphCard.innerHTML = `
        <div>
          <strong>${escapeHtml(meta.graph.title)}</strong>
          <small>${escapeHtml(meta.graph.yLabel)} / ${escapeHtml(meta.graph.xLabel)}</small>
        </div>
        <canvas width="640" height="260"></canvas>
      `;
      bubble.appendChild(graphCard);
      drawGraph(graphCard.querySelector("canvas"), meta.graph);
    }
  }

  messages.appendChild(bubble);
  scrollChatToBottom();
}

function setLoading(isLoading) {
  const button = form.querySelector(".send-button");
  button.disabled = isLoading;
  button.textContent = isLoading ? "Resolviendo..." : "Enviar";
}

async function askQuestion(question) {
  addMessage("user", question);
  setLoading(true);

  try {
    const files = Array.from(fileInput.files || []);
    let response;
    if (files.length) {
      const formData = new FormData();
      formData.append("message", question);
      if (state.conversationId) formData.append("conversation_id", state.conversationId);
      files.forEach((file) => formData.append("files", file));
      response = await fetch("/api/chat", { method: "POST", body: formData });
    } else {
      response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: question,
          conversation_id: state.conversationId,
        }),
      });
    }
    const data = await response.json();
    if (!data.ok) throw new Error(data.error || "No se pudo responder.");

    state.conversationId = data.conversation_id;
    localStorage.setItem("fisicabot_conversation_id", state.conversationId);

    addMessage("assistant", data.answer, { topic: data.topic, graph: data.graph });
    renderExamples(data.examples || []);
    fileInput.value = "";
    renderAttachments();
    loadHistory();
    scrollChatToBottom();
  } catch (error) {
    addMessage("assistant", `Hubo un problema: ${error.message}`, { topic: "Sistema" });
  } finally {
    setLoading(false);
  }
}

function drawGraph(canvas, graph) {
  const ctx = canvas.getContext("2d");
  const points = graph.points || [];
  const width = canvas.width;
  const height = canvas.height;
  const pad = 38;
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  const minX = Math.min(...xs, 0);
  const maxX = Math.max(...xs, 1);
  const minY = Math.min(...ys, 0);
  const maxY = Math.max(...ys, 1);
  const sx = (x) => pad + ((x - minX) / (maxX - minX || 1)) * (width - pad * 2);
  const sy = (y) => height - pad - ((y - minY) / (maxY - minY || 1)) * (height - pad * 2);

  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = "#0b1018";
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "#243044";
  ctx.lineWidth = 1;
  for (let i = 0; i <= 5; i += 1) {
    const x = pad + i * ((width - pad * 2) / 5);
    const y = pad + i * ((height - pad * 2) / 5);
    ctx.beginPath();
    ctx.moveTo(x, pad);
    ctx.lineTo(x, height - pad);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(pad, y);
    ctx.lineTo(width - pad, y);
    ctx.stroke();
  }
  ctx.strokeStyle = "#8aa4c8";
  ctx.beginPath();
  ctx.moveTo(pad, height - pad);
  ctx.lineTo(width - pad, height - pad);
  ctx.moveTo(pad, pad);
  ctx.lineTo(pad, height - pad);
  ctx.stroke();

  ctx.strokeStyle = "#06b6d4";
  ctx.lineWidth = 3;
  ctx.beginPath();
  points.forEach((point, index) => {
    const x = sx(point.x);
    const y = sy(point.y);
    if (index === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  ctx.fillStyle = "#f4f7fb";
  ctx.font = "13px system-ui";
  ctx.fillText(graph.xLabel || "x", width - 120, height - 10);
  ctx.save();
  ctx.translate(14, 130);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(graph.yLabel || "y", 0, 0);
  ctx.restore();
}

function renderExamples(items) {
  if (!items.length) {
    examplesList.innerHTML = '<p class="muted">Aún no hay ejemplos relacionados para esta consulta.</p>';
    return;
  }
  examplesList.innerHTML = items.slice(0, 4).map((item) => `
    <button class="example-item" data-question="${escapeHtml(item.question)}">
      <strong>${escapeHtml(item.question)}</strong>
      <small>${escapeHtml(item.formula || item.topic || "")}</small>
    </button>
  `).join("");
}

async function loadAuth() {
  const response = await fetch("/api/auth/status");
  const data = await response.json();
  state.user = data.user || null;
  const addTopicLink = document.querySelector("#addTopicLink");
  const accountName = document.querySelector("#accountName");
  const accountAction = document.querySelector("#accountAction");
  const profileLoginLink = document.querySelector("#profileLoginLink");
  const profileAdminLink = document.querySelector("#profileAdminLink");
  const profileLogoutButton = document.querySelector("#profileLogoutButton");

  if (state.user) {
    addTopicLink.href = "/admin";
    accountName.textContent = state.user.name;
    accountAction.textContent = "Cuenta registrada";
    document.querySelector("#profileName").textContent = state.user.name;
    document.querySelector("#profileEmail").textContent = state.user.email;
    profileLoginLink.hidden = true;
    profileAdminLink.hidden = false;
    profileLogoutButton.hidden = false;
  } else {
    addTopicLink.href = "/login";
    accountName.textContent = "Invitado";
    accountAction.textContent = "Iniciar sesión";
    document.querySelector("#profileName").textContent = "Invitado";
    document.querySelector("#profileEmail").textContent = "No has iniciado sesión.";
    profileLoginLink.hidden = false;
    profileAdminLink.hidden = true;
    profileLogoutButton.hidden = true;
  }
}

async function loadTopics() {
  const response = await fetch("/api/topics");
  const data = await response.json();
  const topicList = document.querySelector("#topicList");
  topicList.innerHTML = data.topics.map((topic) => `
    <button class="topic-pill" data-topic="${escapeHtml(topic.name)}">
      <span>${escapeHtml(topic.name)}</span>
      <small>${topic.items}</small>
    </button>
  `).join("");
}

async function loadHistory() {
  const response = await fetch("/api/history");
  const data = await response.json();
  const conversations = data.conversations || [];
  historyList.innerHTML = conversations.map((item) => `
    <button class="history-item" data-id="${escapeHtml(item.conversation_id)}">
      <strong>${item.message_count} mensajes</strong>
      <small>${escapeHtml(item.last_message_at)}</small>
    </button>
  `).join("") || '<p class="muted">Sin conversaciones todavía.</p>';
}

async function clearHistory() {
  const ok = window.confirm("¿Quieres borrar todo el historial de conversaciones?");
  if (!ok) return;
  await fetch("/api/history", { method: "DELETE" });
  state.conversationId = null;
  localStorage.removeItem("fisicabot_conversation_id");
  messages.innerHTML = "";
  welcomeCard.style.display = "block";
  await loadHistory();
}

async function openHistory(conversationId) {
  const response = await fetch(`/api/history?conversation_id=${encodeURIComponent(conversationId)}`);
  const data = await response.json();
  if (!data.ok) return;
  state.conversationId = conversationId;
  localStorage.setItem("fisicabot_conversation_id", conversationId);
  messages.innerHTML = "";
  welcomeCard.style.display = "none";
  data.messages.forEach((message) => {
    addMessage(message.role, message.content, { topic: message.topic });
  });
  scrollChatToBottom();
}

function getFavorites() {
  return JSON.parse(localStorage.getItem("fisicabot_favorites") || "[]");
}

function saveFavorite(content, topic) {
  const favorites = getFavorites();
  favorites.unshift({ content, topic, createdAt: new Date().toLocaleString("es-PE") });
  localStorage.setItem("fisicabot_favorites", JSON.stringify(favorites.slice(0, 20)));
  renderFavorites();
}

function renderFavorites() {
  const favorites = getFavorites();
  favoritesList.innerHTML = favorites.map((item, index) => `
    <button class="history-item" data-favorite="${index}">
      <strong>${escapeHtml(item.topic)}</strong>
      <small>${escapeHtml(item.createdAt)}</small>
    </button>
  `).join("") || '<p class="muted">No hay favoritos guardados.</p>';
}

function showReviewBox(bubble, triggerButton) {
  const existing = bubble.querySelector(".review-box");
  if (existing) {
    existing.querySelector("textarea").focus();
    return;
  }

  const reviewBox = document.createElement("div");
  reviewBox.className = "review-box";
  reviewBox.innerHTML = `
    <label>
      <span>¿Qué debería revisarse?</span>
      <textarea rows="3" placeholder="Ejemplo: la fórmula no era esa, faltó explicar el procedimiento..."></textarea>
    </label>
    <div class="review-actions">
      <button type="button" data-review-save>Guardar revisión</button>
      <button type="button" data-review-cancel>Cancelar</button>
    </div>
  `;

  reviewBox.querySelector("[data-review-save]").addEventListener("click", async () => {
    const comment = reviewBox.querySelector("textarea").value.trim();
    if (!comment) {
      reviewBox.querySelector("textarea").focus();
      return;
    }
    await sendFeedback("negative", comment);
    triggerButton.textContent = "Revisión guardada";
    triggerButton.classList.add("selected");
    reviewBox.innerHTML = '<p class="muted">Observación guardada para revisar esta respuesta.</p>';
  });

  reviewBox.querySelector("[data-review-cancel]").addEventListener("click", () => {
    reviewBox.remove();
  });

  bubble.appendChild(reviewBox);
  reviewBox.querySelector("textarea").focus();
  scrollChatToBottom();
}

async function sendFeedback(rating, comment = "") {
  if (!state.conversationId) return false;
  const response = await fetch("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      rating,
      conversation_id: state.conversationId,
      comment,
    }),
  });
  return response.ok;
}

function renderAttachments() {
  const files = Array.from(fileInput.files || []);
  attachmentStrip.innerHTML = files.map((file) => `
    <span>${escapeHtml(file.name)}</span>
  `).join("");
}

function setupVoice() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const button = document.querySelector("#voiceButton");
  if (!SpeechRecognition) {
    button.disabled = true;
    button.title = "Tu navegador no soporta dictado.";
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "es-PE";
  recognition.interimResults = false;
  recognition.addEventListener("result", (event) => {
    input.value = event.results[0][0].transcript;
    input.focus();
  });
  button.addEventListener("click", () => recognition.start());
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  const hasFiles = (fileInput.files || []).length > 0;
  if (!question && !hasFiles) return;
  input.value = "";
  input.style.height = "auto";
  askQuestion(question || "Analiza este material de física.");
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
});

document.querySelector("#newChatButton").addEventListener("click", () => {
  state.conversationId = null;
  localStorage.removeItem("fisicabot_conversation_id");
  messages.innerHTML = "";
  examplesList.innerHTML = '<p class="muted">Los ejemplos aparecerán cuando hagas una consulta.</p>';
  welcomeCard.style.display = "block";
});

fileInput.addEventListener("change", renderAttachments);

document.querySelector("#topicList").addEventListener("click", (event) => {
  const button = event.target.closest("[data-topic]");
  if (!button) return;
  askQuestion(`Explícame el tema de ${button.dataset.topic} en física`);
});

document.querySelector("#historyList").addEventListener("click", (event) => {
  const button = event.target.closest("[data-id]");
  if (button) openHistory(button.dataset.id);
});

document.querySelector("#historyButton").addEventListener("click", () => {
  document.querySelector("#historyPanel").scrollIntoView({ behavior: "smooth", block: "start" });
});

document.querySelector("#clearHistoryButton").addEventListener("click", clearHistory);

document.querySelector("#clearFavoritesButton").addEventListener("click", () => {
  localStorage.removeItem("fisicabot_favorites");
  renderFavorites();
});

document.querySelector("#favoritesList").addEventListener("click", (event) => {
  const button = event.target.closest("[data-favorite]");
  if (!button) return;
  const favorite = getFavorites()[Number(button.dataset.favorite)];
  if (favorite) addMessage("assistant", favorite.content, { topic: favorite.topic });
});

document.querySelector("#examplesList").addEventListener("click", (event) => {
  const button = event.target.closest("[data-question]");
  if (button) askQuestion(button.dataset.question);
});

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => askQuestion(button.dataset.prompt));
});

document.querySelector("#accountBox").addEventListener("click", () => {
  accountModal.hidden = false;
});

document.querySelector("#closeAccountModal").addEventListener("click", () => {
  accountModal.hidden = true;
});

accountModal.addEventListener("click", (event) => {
  if (event.target === accountModal) accountModal.hidden = true;
});

document.querySelector("#profileLogoutButton").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  window.location.reload();
});

loadAuth();
loadTopics();
loadHistory();
renderFavorites();
setupVoice();
