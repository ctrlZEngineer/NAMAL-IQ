// Shared helpers: server calls, page switching, background photos.
// Text from the server is always added with textContent (never innerHTML).
let adminToken = null;      // kept in memory only: refreshing logs you out
let wantedView = "admin";
let places = {};
const sessionId = Math.random().toString(36).slice(2) + Date.now();
const $ = (id) => document.getElementById(id);

function make(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function button(text, onClick, className) {
  const element = make("button", text, className);
  element.type = "button";
  element.onclick = onClick;
  return element;
}

function toast(text) {
  $("toast").textContent = text;
  $("toast").hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { $("toast").hidden = true; }, 3500);
}

async function api(path, method = "GET", body) {
  const headers = { "Content-Type": "application/json" };
  if (adminToken) headers.Authorization = "Bearer " + adminToken;
  const response = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && path !== "/api/login") {
      adminToken = null;
      showView(wantedView);
    }
    const message = typeof data.detail === "string" ? data.detail : "Please check the fields (some are too short or long).";
    toast(message);
    throw new Error(message);
  }
  return data;
}

function showView(name) {
  const needsLogin = (name === "admin" || name === "kb") && !adminToken;
  if (needsLogin) wantedView = name;
  document.querySelectorAll(".view").forEach((view) => {
    view.hidden = view.id !== (needsLogin ? "login" : name);
  });
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
  if (!needsLogin && (name === "admin" || name === "kb")) loadAdmin();
  if (name === "dsa") loadStates();
}

function fillSelect(select) {
  select.replaceChildren();
  for (const [id, name] of Object.entries(places)) {
    const option = make("option", name);
    option.value = id;
    select.append(option);
  }
}

function rotateBackgrounds(images) {
  if (images.length === 0) return;
  let index = 0;
  const show = () => {
    const url = encodeURI(images[index % images.length]);
    $("background").style.backgroundImage = `url("${url}")`;
    index++;
  };
  show();
  if (images.length > 1) {
    setInterval(show, 9000);
  }
}
