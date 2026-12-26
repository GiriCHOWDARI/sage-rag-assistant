// Shared helpers for RAG v2's admin/chat pages.

async function api(path, opts = {}) {
  const res = await fetch(path, { ...opts, headers: { "Content-Type": "application/json", ...(opts.headers || {}) } });
  if (res.status === 401) {
    window.location.href = "/index.html";
    throw new Error("not logged in");
  }
  if (res.status === 403) {
    document.body.innerHTML = '<div class="page narrow"><div class="card card-pad"><h3>Access denied</h3><p class="muted">You don\'t have permission to view this page.</p></div></div>';
    throw new Error("forbidden");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function formatDate(value) {
  if (!value) return "";
  const d = new Date(value);
  if (isNaN(d.getTime())) return String(value);
  return d.toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function renderUserPill(me) {
  const pill = document.getElementById("user-pill");
  if (!pill || !me) return;
  const initial = (me.email || "?").trim()[0].toUpperCase();
  pill.innerHTML = `<span class="avatar">${escapeHtml(initial)}</span><span>${escapeHtml(me.email)}</span>`;
}

async function logout() {
  await fetch("/api/auth/logout", { method: "POST" });
  window.location.href = "/index.html";
}

function openChangePasswordModal() {
  document.getElementById("cp-current").value = "";
  document.getElementById("cp-new").value = "";
  document.getElementById("cp-error").textContent = "";
  document.getElementById("cp-success").classList.add("hidden");
  document.getElementById("change-password-modal").classList.remove("hidden");
}
function closeChangePasswordModal() {
  document.getElementById("change-password-modal").classList.add("hidden");
}
async function submitChangePassword() {
  const current_password = document.getElementById("cp-current").value;
  const new_password = document.getElementById("cp-new").value;
  const errBox = document.getElementById("cp-error");
  errBox.textContent = "";
  try {
    await api("/api/auth/change-password", { method: "POST", body: JSON.stringify({ current_password, new_password }) });
    document.getElementById("cp-success").classList.remove("hidden");
    document.getElementById("cp-current").value = "";
    document.getElementById("cp-new").value = "";
  } catch (e) {
    errBox.textContent = e.message;
  }
}
