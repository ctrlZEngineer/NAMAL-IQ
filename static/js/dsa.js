// Live DSA view and benchmark, then page start-up.
async function loadStates() {
  const states = await api(`/api/dsa?session_id=${sessionId}`);
  $("states").replaceChildren(...Object.entries(states).map(([name, value]) => {
    const box = make("div", undefined, "state");
    box.append(make("h3", name), make("pre", JSON.stringify(value, null, 1)));
    return box;
  }));
}
$("refresh-dsa").onclick = loadStates;

$("run-benchmark").onclick = async () => {
  $("run-benchmark").disabled = true;
  $("benchmark").textContent = "Running...";
  try {
    const result = await api("/api/benchmark", "POST");
    const table = make("table");
    const header = make("tr");
    header.append(make("th", "Operation"), ...result.sizes.map((s) => make("th", s + " records")));
    table.append(header);
    result.rows.forEach((item) => {
      const line = make("tr");
      line.append(make("td", item.operation), ...item.times.map((t) => make("td", t + " ms")));
      table.append(line);
    });
    $("benchmark").replaceChildren(table);
  } finally {
    $("run-benchmark").disabled = false;
  }
};

document.querySelectorAll("nav button").forEach((b) => b.onclick = () => showView(b.dataset.view));
loadInfo().then((info) => rotateBackgrounds(info.backgrounds));
