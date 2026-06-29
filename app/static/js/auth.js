const statusText = document.querySelector("#authStatus");

async function submitAuth(path, form) {
  const payload = Object.fromEntries(new FormData(form).entries());
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!data.ok) {
    statusText.textContent = data.error || "No se pudo completar la acción.";
    return;
  }
  window.location.href = "/admin";
}

document.querySelector("#loginForm").addEventListener("submit", (event) => {
  event.preventDefault();
  submitAuth("/api/auth/login", event.currentTarget);
});

document.querySelector("#registerForm").addEventListener("submit", (event) => {
  event.preventDefault();
  submitAuth("/api/auth/register", event.currentTarget);
});
