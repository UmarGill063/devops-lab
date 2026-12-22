const $ = (selector) => document.querySelector(selector);
const form = $("#task-form");
const dialog = $("#task-dialog");
let editingId = null;
let latestLoad = 0;

async function api(path, method = "GET", body) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.error || `Request failed (${response.status})`);
  return data;
}

// textContent (never innerHTML) keeps user input from running as HTML.
function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function button(label, className, onclick) {
  const node = element("button", label, className);
  node.type = "button";
  node.onclick = onclick;
  return node;
}

function shortDate(iso) {
  return new Date(`${iso}T00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

function taskItem(task) {
  const item = element("li", "", task.done ? "done" : "");

  const priority = element("span", "", `priority ${task.priority}`);
  priority.title = `${task.priority} priority`;
  priority.append(element("i"), element("i"), element("i"), element("span", task.priority, "sr"));

  const box = element("input");
  box.type = "checkbox";
  box.checked = task.done;
  box.setAttribute("aria-label", `Done: ${task.title}`);
  box.onchange = () => run(() => api(`/tasks/${task.id}`, "PATCH", { done: box.checked }));

  const details = element("div", "", "details");
  details.append(element("span", task.title, "name"));
  if (task.description) details.append(element("span", task.description, "description"));

  item.append(priority, element("span", `LAB-${task.id}`, "key"), box, details);
  if (task.category) item.append(element("span", task.category, "label"));
  if (task.due_date) item.append(element("span", shortDate(task.due_date), "due"));
  item.append(
    button("Edit", "edit", () => openForm(task)),
    button("Delete", "delete", () => run(() => api(`/tasks/${task.id}`, "DELETE"))),
  );
  return item;
}

function renderTasks(tasks) {
  const groups = [["Todo", tasks.filter((t) => !t.done)], ["Done", tasks.filter((t) => t.done)]];
  const nodes = groups.filter(([, rows]) => rows.length).flatMap(([label, rows]) => {
    const heading = element("h3", label, "group");
    heading.append(element("span", rows.length));
    const list = element("ul");
    list.append(...rows.map(taskItem));
    return [heading, list];
  });
  $("#task-list").replaceChildren(...nodes);
}

function bars(container, rows) {
  const most = Math.max(1, ...rows.map((r) => r.count));
  container.replaceChildren(...rows.map((r) => {
    const line = element("div", "", "bar");
    const fill = element("i");
    fill.style.width = `${(r.count / most) * 60}%`;
    line.append(element("span", r.label), fill, element("b", r.count));
    return line;
  }));
}

function renderStats(stats) {
  for (const key of ["total", "open", "done", "overdue"]) $(`#stat-${key}`).textContent = stats[key];
  const priorities = Object.fromEntries(stats.by_priority.map((r) => [r.priority, r.count]));
  bars($("#chart-priority"), ["high", "medium", "low"].map((p) => ({ label: p, count: priorities[p] || 0 })));
  bars($("#chart-category"), stats.by_category.map((r) => ({ label: r.category, count: r.count })));
  $("#activity").replaceChildren(...stats.activity.map((a) => element("li", `${a.at} · ${a.message}`)));
}

function renderCategories(categories) {
  document.querySelectorAll("select.categories").forEach((select) => {
    const chosen = select.value;
    select.replaceChildren(new Option(select.dataset.empty, ""), ...categories.map((c) => new Option(c.name, c.id)));
    select.value = categories.some((c) => String(c.id) === chosen) ? chosen : "";
  });
  $("#category-list").replaceChildren(...categories.map((c) => {
    const item = element("li");
    item.append(
      element("span", c.name, "name"),
      element("span", `${c.tasks} tasks`, "meta"),
      button("Delete", "delete", () => run(() => api(`/categories/${c.id}`, "DELETE"))),
    );
    return item;
  }));
}

async function load() {
  const ticket = ++latestLoad;
  renderCategories(await api("/categories"));
  const filters = new URLSearchParams({
    q: $("#search").value,
    status: $("#filter-status").value,
    priority: $("#filter-priority").value,
    category: $("#filter-category").value,
  });
  const [tasks, stats] = await Promise.all([api(`/tasks?${filters}`), api("/stats")]);
  if (ticket !== latestLoad) return; // a newer request has replaced this one
  renderTasks(tasks);
  renderStats(stats);
  $("#summary").textContent = `Showing ${tasks.length} of ${stats.total} tasks, ${stats.open} open`;
}

async function run(action) {
  $("#message").textContent = "";
  $("#page-message").textContent = "";
  try {
    await action();
    await load();
  } catch (error) {
    $(dialog.open ? "#message" : "#page-message").textContent = error.message;
    await load().catch(() => {});
  }
}

function openForm(task) {
  form.reset();
  $("#message").textContent = "";
  editingId = task?.id ?? null;
  if (task) {
    for (const name of ["title", "description", "priority", "due_date", "category_id"]) {
      form.elements[name].value = task[name] ?? "";
    }
  }
  $("#form-heading").textContent = task ? `Edit LAB-${task.id}` : "New task";
  $("#add-button").textContent = task ? "Save changes" : "Create task";
  dialog.showModal();
  form.elements.title.focus();
}

form.onsubmit = (event) => {
  event.preventDefault();
  const task = Object.fromEntries(new FormData(form));
  if (!task.title.trim()) {
    $("#message").textContent = "Please enter a task title.";
    return;
  }
  task.category_id = task.category_id ? Number(task.category_id) : null;
  run(async () => {
    if (editingId) await api(`/tasks/${editingId}`, "PATCH", task);
    else await api("/tasks", "POST", task);
    dialog.close();
  });
};
$("#cancel-edit").onclick = () => dialog.close();
$("#new-task").onclick = () => openForm();
document.addEventListener("keydown", (event) => {
  const typing = event.target.closest("input, textarea, select");
  if (event.key === "c" && !event.ctrlKey && !event.metaKey && !typing && !dialog.open) {
    event.preventDefault();
    openForm();
  }
});

$("#category-form").onsubmit = (event) => {
  event.preventDefault();
  run(async () => {
    await api("/categories", "POST", { name: $("#category-input").value });
    $("#category-input").value = "";
  });
};

$("#search").oninput = () => run(async () => {});
document.querySelectorAll("#filters select").forEach((select) => {
  select.onchange = () => run(async () => {});
});

function showPage() {
  const page = ["dashboard", "categories"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "tasks";
  document.querySelectorAll(".page").forEach((s) => { s.hidden = s.id !== `page-${page}`; });
  document.querySelectorAll("#pages a").forEach((a) => a.classList.toggle("active", a.hash === `#${page}`));
}
window.onhashchange = showPage;

async function start() {
  showPage();
  try {
    await api("/health");
    $("#api-status").textContent = "Backend and database connected";
    const info = await api("/visits", "POST");
    $("#visits").textContent = info.visits;
    $("#host").textContent = info.host;
  } catch (error) {
    $("#api-status").textContent = "Backend unavailable";
  }
  await run(async () => {});
}

start();
