const API = "/api";
let currentView = "clients";
let cache = { clients: [], deals: [], tasks: [] };

const $ = (sel) => document.querySelector(sel);
const viewRoot = $("#view-root");
const modalBackdrop = $("#modal-backdrop");
const modalForm = $("#modal-form");
const modalTitle = $("#modal-title");
const toast = $("#toast");

function showToast(html, ms = 6000) {
  toast.innerHTML = html;
  toast.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toast.classList.add("hidden"), ms);
}

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || res.statusText);
  }
  return res.status === 204 ? null : res.json();
}

// ---------------- navigation -------------------------------------

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function switchView(view) {
  currentView = view;
  document.querySelectorAll(".nav-item").forEach((b) =>
    b.classList.toggle("is-active", b.dataset.view === view)
  );
  $("#export-btn").style.display = view === "settings" ? "none" : "inline-block";
  $("#add-btn").style.display = view === "settings" ? "none" : "inline-block";
  $("#search").style.display = view === "settings" ? "none" : "inline-block";
  render();
}

$("#search").addEventListener("input", render);

// ---------------- data loading -------------------------------------

async function loadAll() {
  const [clients, deals, tasks] = await Promise.all([
    api("/clients"),
    api("/deals"),
    api("/tasks"),
  ]);
  cache = { clients, deals, tasks };
}

async function refreshGoogleIndicator() {
  try {
    const status = await api("/google/status");
    $("#google-indicator").textContent = status.authorized
      ? "Google: авторизован"
      : "Google: не настроен";
  } catch {
    $("#google-indicator").textContent = "Google: недоступен";
  }
}

// ---------------- rendering ------------------------------------------

function stamp(text, cls) {
  return `<span class="stamp stamp-${cls}">${text}</span>`;
}

function clientName(id) {
  const c = cache.clients.find((c) => c.id === id);
  return c ? c.name : "—";
}

function render() {
  const q = ($("#search").value || "").toLowerCase();
  if (currentView === "clients") renderClients(q);
  else if (currentView === "deals") renderDeals(q);
  else if (currentView === "tasks") renderTasks(q);
  else renderSettings();
}

function renderClients(q) {
  const rows = cache.clients.filter((c) =>
    [c.name, c.company, c.email].some((v) => (v || "").toLowerCase().includes(q))
  );
  if (!rows.length) {
    viewRoot.innerHTML = `<div class="empty-state">Клиентов пока нет — добавьте первого.</div>`;
    return;
  }
  viewRoot.innerHTML = `
    <table class="ledger">
      <thead><tr><th></th><th>Имя</th><th>Компания</th><th>Контакты</th><th>Статус</th><th></th></tr></thead>
      <tbody>
        ${rows.map((c, i) => `
          <tr>
            <td class="row-index">${String(i + 1).padStart(2, "0")}</td>
            <td>${c.name}</td>
            <td>${c.company || "—"}</td>
            <td>${[c.email, c.phone].filter(Boolean).join(" · ") || "—"}</td>
            <td>${stamp(c.status === "active" ? "Активен" : "Архив", c.status)}</td>
            <td><button class="btn btn-ghost" data-archive="${c.id}">${c.status === "active" ? "В архив" : "—"}</button></td>
          </tr>
        `).join("")}
      </tbody>
    </table>`;
  viewRoot.querySelectorAll("[data-archive]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      if (btn.textContent.trim() === "—") return;
      await api(`/clients/${btn.dataset.archive}/archive`, { method: "POST" });
      await loadAll();
      render();
    })
  );
}

function renderDeals(q) {
  const rows = cache.deals.filter((d) => d.title.toLowerCase().includes(q));
  if (!rows.length) {
    viewRoot.innerHTML = `<div class="empty-state">Сделок пока нет — добавьте первую.</div>`;
    return;
  }
  const statusLabel = { open: "Открыта", won: "Выиграна", lost: "Проиграна" };
  viewRoot.innerHTML = `
    <table class="ledger">
      <thead><tr><th></th><th>Название</th><th>Клиент</th><th>Сумма</th><th>Статус</th><th>Закрытие</th></tr></thead>
      <tbody>
        ${rows.map((d, i) => `
          <tr>
            <td class="row-index">${String(i + 1).padStart(2, "0")}</td>
            <td>${d.title}</td>
            <td>${d.client_id ? clientName(d.client_id) : "—"}</td>
            <td class="amount">${Number(d.amount).toLocaleString("ru-RU")} ₽</td>
            <td>${stamp(statusLabel[d.status], d.status)}</td>
            <td>${d.close_date || "—"}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>`;
}

function renderTasks(q) {
  const rows = cache.tasks.filter((t) => t.title.toLowerCase().includes(q));
  if (!rows.length) {
    viewRoot.innerHTML = `<div class="empty-state">Задач пока нет — добавьте первую.</div>`;
    return;
  }
  viewRoot.innerHTML = rows.map((t) => `
    <div class="task-row ${t.done ? "done" : ""}">
      <input type="checkbox" data-task="${t.id}" ${t.done ? "checked" : ""} />
      <div style="flex:1">
        <div>${t.title}</div>
        <div style="font-size:11px;color:var(--ink-soft)">
          ${t.due_date ? "срок: " + t.due_date : "без срока"}
          ${t.client_id ? " · " + clientName(t.client_id) : ""}
        </div>
      </div>
    </div>
  `).join("");
  viewRoot.querySelectorAll("[data-task]").forEach((cb) =>
    cb.addEventListener("change", async () => {
      await api(`/tasks/${cb.dataset.task}`, {
        method: "PATCH",
        body: JSON.stringify({ done: cb.checked }),
      });
      await loadAll();
      render();
    })
  );
}

function renderSettings() {
  viewRoot.innerHTML = `
    <div style="max-width:480px;display:flex;flex-direction:column;gap:14px">
      <p style="color:var(--ink-soft)">
        Отчёты выгружаются в ваш личный Google Drive — авторизация происходит
        в браузере при первой выгрузке, а не на сервере.
      </p>
      <label style="font-size:12px;color:var(--ink-soft)">Файл client_secret.json (OAuth)
        <input id="set-secret" type="text" placeholder="/путь/к/client_secret.json"
          style="width:100%;padding:8px;border:1px solid var(--line);border-radius:6px;margin-top:4px" />
      </label>
      <label style="font-size:12px;color:var(--ink-soft)">ID папки на Google Drive
        <div style="display:flex;gap:6px;margin-top:4px">
          <input id="set-folder" type="text" placeholder="ID папки"
            style="flex:1;padding:8px;border:1px solid var(--line);border-radius:6px" />
          <button id="paste-folder" class="btn">Вставить</button>
        </div>
      </label>
      <button id="save-settings" class="btn btn-primary" style="align-self:flex-start">Сохранить</button>
    </div>`;

  api("/google/status").then((status) => {
    $("#set-secret").value = status.config.oauth_client_secret_path || "";
    $("#set-folder").value = status.config.drive_folder_id || "";
  });

  $("#paste-folder").addEventListener("click", async () => {
    const text = await navigator.clipboard.readText().catch(() => "");
    if (text) $("#set-folder").value = text.trim();
  });

  $("#save-settings").addEventListener("click", async () => {
    await api("/google/settings", {
      method: "POST",
      body: JSON.stringify({
        oauth_client_secret_path: $("#set-secret").value.trim(),
        drive_folder_id: $("#set-folder").value.trim(),
      }),
    });
    showToast("Настройки сохранены", 3000);
    refreshGoogleIndicator();
  });
}

// ---------------- add modal ------------------------------------------

const FORM_FIELDS = {
  clients: [
    { name: "name", label: "Имя", required: true },
    { name: "company", label: "Компания" },
    { name: "email", label: "Email" },
    { name: "phone", label: "Телефон" },
  ],
  deals: [
    { name: "title", label: "Название", required: true },
    { name: "amount", label: "Сумма", type: "number" },
    { name: "client_id", label: "ID клиента", type: "number" },
    { name: "status", label: "Статус", type: "select", options: ["open", "won", "lost"] },
    { name: "close_date", label: "Дата закрытия (ГГГГ-ММ-ДД)" },
  ],
  tasks: [
    { name: "title", label: "Название", required: true },
    { name: "client_id", label: "ID клиента", type: "number" },
    { name: "deal_id", label: "ID сделки", type: "number" },
    { name: "due_date", label: "Срок (ГГГГ-ММ-ДД)" },
  ],
};

$("#add-btn").addEventListener("click", () => {
  if (currentView === "settings") return;
  modalTitle.textContent = { clients: "Новый клиент", deals: "Новая сделка", tasks: "Новая задача" }[currentView];
  modalForm.innerHTML = FORM_FIELDS[currentView].map((f) => `
    <label>${f.label}
      ${f.type === "select"
        ? `<select name="${f.name}">${f.options.map((o) => `<option value="${o}">${o}</option>`).join("")}</select>`
        : `<input name="${f.name}" type="${f.type || "text"}" ${f.required ? "required" : ""} />`}
    </label>
  `).join("") + `<button type="submit" class="btn btn-primary">Сохранить</button>`;
  modalBackdrop.classList.remove("hidden");
});

$("#modal-close").addEventListener("click", () => modalBackdrop.classList.add("hidden"));

modalForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(modalForm).entries());
  Object.keys(data).forEach((k) => {
    if (data[k] === "") delete data[k];
    else if (["amount", "client_id", "deal_id"].includes(k)) data[k] = Number(data[k]);
  });
  await api(`/${currentView}`, { method: "POST", body: JSON.stringify(data) });
  modalBackdrop.classList.add("hidden");
  await loadAll();
  render();
});

// ---------------- export ------------------------------------------

$("#export-btn").addEventListener("click", async () => {
  if (currentView === "settings") return;
  $("#export-btn").disabled = true;
  $("#export-btn").textContent = "Выгружаем…";
  try {
    const result = await api(`/reports/${currentView}`, { method: "POST" });
    showToast(`Отчёт готов — <a href="${result.url}" target="_blank">открыть таблицу</a>`);
  } catch (err) {
    showToast(err.message);
  } finally {
    $("#export-btn").disabled = false;
    $("#export-btn").textContent = "Выгрузить отчёт";
  }
});

// ---------------- boot ------------------------------------------

(async function boot() {
  await loadAll();
  refreshGoogleIndicator();
  render();
})();
