const $ = (selector) => document.querySelector(selector);
let tasks = [];
let filter = "all";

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

function render() {
  const shown = tasks.filter((t) => filter === "all" || t.done === (filter === "done"));
  $("#task-list").replaceChildren(...shown.map((task) => {
    const item = document.createElement("li");
    item.className = task.done ? "done" : "";

    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = task.done;
    box.onchange = () => run(() => api(`/tasks/${task.id}`, "PATCH", { done: box.checked }));

    const text = document.createElement("span");
    text.textContent = task.title; // textContent keeps user input from running as HTML

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "delete";
    remove.textContent = "Delete";
    remove.onclick = () => run(() => api(`/tasks/${task.id}`, "DELETE"));

    item.append(box, text, remove);
    return item;
  }));
  $("#summary").textContent = `${tasks.filter((t) => !t.done).length} open of ${tasks.length} tasks`;
}

async function run(action) {
  $("#message").textContent = "";
  try {
    await action();
    tasks = await api("/tasks");
  } catch (error) {
    $("#message").textContent = error.message;
  }
  render();
}

$("#task-form").onsubmit = (event) => {
  event.preventDefault();
  const title = $("#task-input").value.trim();
  if (!title) {
    $("#message").textContent = "Please enter a task title.";
    return;
  }
  run(async () => {
    await api("/tasks", "POST", { title });
    $("#task-input").value = "";
  });
};

document.querySelectorAll("nav button").forEach((button) => {
  button.onclick = () => {
    filter = button.dataset.filter;
    document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b === button));
    render();
  };
});

async function start() {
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
