// Student helpdesk: chat, suggestions and topics.
function addMessage(text, who) {
  const message = make("div", text, "message " + who);
  $("chat").append(message);
  $("chat").scrollTop = $("chat").scrollHeight;
  return message;
}

async function ask(question) {
  addMessage(question, "mine");
  const result = await api("/api/ask", "POST", { session_id: sessionId, question });
  const message = addMessage(result.answer, "bot");
  if (result.record) {
    if (result.office) message.append(make("small", "Contact point: " + result.office));
    if (result.record.source && result.record.source.startsWith("https://")) {
      const link = make("a", "Official source");
      link.href = result.record.source;
      link.target = "_blank";
      link.rel = "noopener";
      message.append(make("small"));
      message.lastChild.append(link);
    }
  }
  if (result.related.length) message.append(make("small", "Related questions:"));
  result.related.forEach((q) => message.append(button(q, () => ask(q), "link")));
  $("chat").scrollTop = $("chat").scrollHeight;
}

$("ask-form").onsubmit = (event) => {
  event.preventDefault();
  const question = $("question").value.trim();
  if (question.length < 2) return;
  $("question").value = "";
  ask(question);
};

$("question").oninput = async () => {
  const list = await api("/api/suggest?text=" + encodeURIComponent($("question").value));
  $("suggestions").replaceChildren(...list.map((q) => {
    const option = make("option");
    option.value = q;
    return option;
  }));
};

async function loadInfo() {
  const info = await api("/api/info");
  places = info.places;
  if ($("f-node")) fillSelect($("f-node"));
  $("topics").replaceChildren(...info.topics.map((topic) => button(topic, () => {
    const matching = info.questions.filter((item) => item.topic === topic);
    $("topic-questions").replaceChildren(...matching.map((item) => button(item.question, () => ask(item.question), "link")));
  })));
  return info;
}

addMessage("Assalam o Alaikum! Ask me about admissions, fees, scholarships, hostels, transport, library, academics or IT.", "bot");
