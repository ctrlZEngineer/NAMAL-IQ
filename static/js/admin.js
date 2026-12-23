// Admin login, unanswered queue and knowledge base CRUD.
let editingId = null;     // record being edited
let answeringId = null;   // queued question being answered
let records = [];

$("login-form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    const result = await api("/api/login", "POST", { user_id: $("user-id").value, password: $("password").value });
    adminToken = result.token;
    $("password").value = "";
    $("login-message").textContent = "";
    showView(wantedView);
  } catch (error) {
    $("login-message").textContent = error.message;
  }
};

document.querySelectorAll(".logout").forEach((b) => b.onclick = async () => {
  await api("/api/logout", "POST");
  adminToken = null;
  $("records").replaceChildren();
  $("priority").replaceChildren();
  $("queue").replaceChildren();
  $("history").replaceChildren();
  clearForm();
  showView("help");
});

function row(values, buttons) {
  const tr = make("tr");
  values.forEach((value) => tr.append(make("td", value)));
  const actions = make("td");
  actions.append(...buttons);
  tr.append(actions);
  return tr;
}

async function loadAdmin() {
  const state = await api("/api/admin/state");
  records = state.records;
  const names = { 1: "Urgent", 2: "Important", 3: "Normal" };
  $("priority").replaceChildren(...state.priority.map((item) =>
    row([names[item.priority], item.question, item.times_asked + "x, first " + item.asked_at], [
      button("Answer", () => answerQueued(item)),
      button("Dismiss", async () => { await api("/api/admin/queue/" + item.id, "DELETE"); loadAdmin(); }),
    ])));
  $("queue").replaceChildren(...state.queue.map((item) => make("li", item.question)));
  $("history").replaceChildren(...state.history.map((a) => make("li", a.time + "  " + a.label)));
  showRecords();
}

function showRecords() {
  const text = $("filter").value.toLowerCase();
  const matching = records.filter((r) => (r.id + r.question + r.topic).toLowerCase().includes(text));
  $("records").replaceChildren(...matching.map((r) =>
    row([r.id, r.question, r.topic], [button("Edit", () => editRecord(r)), button("Delete", () => deleteRecord(r))])));
}
$("filter").oninput = showRecords;

function clearForm() {
  editingId = null;
  answeringId = null;
  $("record-form").reset();
  $("form-title").textContent = "Add Q&A";
}
$("clear-form").onclick = clearForm;

function answerQueued(item) {
  clearForm();
  answeringId = item.id;
  $("f-question").value = item.question;
  $("form-title").textContent = "Answer queued question";
  showView("kb");
  $("f-answer").focus();
}

function editRecord(record) {
  clearForm();
  editingId = record.id;
  $("form-title").textContent = "Edit " + record.id;
  for (const name of ["question", "answer", "topic", "node", "source"]) $("f-" + name).value = record[name];
  $("f-keywords").value = record.keywords.join(", ");
  window.scrollTo(0, 0);
}

async function deleteRecord(record) {
  if (!confirm("Delete " + record.id + "?")) return;
  await api("/api/admin/records/" + record.id, "DELETE");
  if (editingId === record.id) clearForm();
  loadAdmin();
  loadInfo();
}

$("record-form").onsubmit = async (event) => {
  event.preventDefault();
  const body = { keywords: $("f-keywords").value.split(",").filter((w) => w.trim()), queue_id: answeringId };
  for (const name of ["question", "answer", "topic", "node", "source"]) body[name] = $("f-" + name).value;
  if (editingId) await api("/api/admin/records/" + editingId, "PUT", body);
  else await api("/api/admin/records", "POST", body);
  toast("Saved");
  clearForm();
  loadAdmin();
  loadInfo();
};

async function undo() {
  const result = await api("/api/admin/undo", "POST");
  toast(result.undone ? "Undone: " + result.undone : "Nothing to undo");
  clearForm();
  loadAdmin();
  loadInfo();
}
$("undo").onclick = undo;
$("undo-kb").onclick = undo;
