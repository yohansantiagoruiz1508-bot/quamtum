const form = document.querySelector("#knowledgeForm");
const rows = document.querySelector("#knowledgeRows");
const statusText = document.querySelector("#formStatus");

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  }[char]));
}

async function loadUser() {
  const response = await fetch("/api/auth/status");
  const data = await response.json();
  if (!data.user) {
    window.location.href = "/login";
    return;
  }
  const accountName = document.querySelector("#accountName");
  if (accountName) accountName.textContent = data.user.name;
}

async function loadKnowledge() {
  const response = await fetch("/api/admin/knowledge");
  if (response.status === 401) {
    window.location.href = "/login";
    return;
  }
  const data = await response.json();
  rows.innerHTML = data.items.slice(0, 8).map((item) => `
    <article class="knowledge-item">
      <strong>${escapeHtml(item.question)}</strong>
      <span>${escapeHtml(item.topic)}</span>
      <button class="danger-button" data-delete="${item.id}">Eliminar</button>
    </article>
  `).join("") || '<p class="muted">Todavía no hay contenidos registrados.</p>';
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(form).entries());
  const response = await fetch("/api/admin/knowledge", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (response.status === 401) {
    window.location.href = "/login";
    return;
  }
  const data = await response.json();
  if (!data.ok) {
    statusText.textContent = data.error || "No se pudo guardar.";
    return;
  }
  form.reset();
  statusText.textContent = "Tema guardado correctamente.";
  loadKnowledge();
});

rows.addEventListener("click", async (event) => {
  const id = event.target.dataset.delete;
  if (!id) return;
  await fetch(`/api/admin/knowledge/${id}`, { method: "DELETE" });
  loadKnowledge();
});

document.querySelector("#logoutButton").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  window.location.href = "/login";
});

loadUser();
loadKnowledge();
