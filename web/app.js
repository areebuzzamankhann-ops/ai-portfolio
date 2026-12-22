const thread = document.querySelector("#thread");
const empty = document.querySelector("#empty");
const form = document.querySelector("#composer");
const input = document.querySelector("#question");
const send = document.querySelector("#send");
const pages = document.querySelector("#pages");
const previewTitle = document.querySelector("#preview-title");
const previewBody = document.querySelector("#preview-body");
const status = document.querySelector("#status");

const handbook = new Map();

function showPage(docName) {
  const page = handbook.get(docName);
  if (!page) return;
  previewTitle.textContent = page.title;
  previewBody.textContent = page.body;
  for (const button of pages.querySelectorAll("button")) {
    button.classList.toggle("cited", button.dataset.doc === docName);
  }
}

function addMessage(role, node) {
  const row = document.createElement("div");
  row.className = `message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.append(node);
  row.append(bubble);
  thread.append(row);
  thread.scrollTop = thread.scrollHeight;
  return row;
}

function userMessage(text) {
  const p = document.createElement("p");
  p.className = "answer";
  p.textContent = text;
  addMessage("user", p);
}

function assistantMessage(data) {
  const wrap = document.createElement("div");
  const answer = document.createElement("p");
  answer.className = "answer";
  answer.textContent = data.answer;
  wrap.append(answer);

  if (data.refused || !data.sources?.length) {
    const note = document.createElement("p");
    note.className = "refusal-note";
    note.textContent = "No handbook page was close enough to answer this.";
    wrap.append(note);
    const row = addMessage("assistant refused", wrap);
    row.classList.add("refused");
    return;
  }

  const cited = data.sources[0];
  const card = document.createElement("figure");
  card.className = "source-card";
  const caption = document.createElement("figcaption");
  caption.textContent = `${cited.doc_name} · closest page`;
  const quote = document.createElement("blockquote");
  quote.textContent = cited.body;
  card.append(caption, quote);
  wrap.append(card);
  addMessage("assistant", wrap);
  showPage(cited.doc_name);
}

function waitingRow() {
  const p = document.createElement("p");
  p.className = "waiting";
  p.innerHTML = `Looking through the handbook<span></span><span></span><span></span>`;
  return addMessage("assistant", p);
}

async function ask(question) {
  empty.hidden = true;
  userMessage(question);
  input.value = "";
  send.disabled = true;
  status.textContent = "Looking through the handbook";
  const pending = waitingRow();
  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (!response.ok) throw new Error("The handbook could not be reached.");
    const data = await response.json();
    pending.remove();
    assistantMessage(data);
    status.textContent = data.refused ? "No matching page" : "Answered from the handbook";
  } catch (error) {
    pending.remove();
    const p = document.createElement("p");
    p.className = "answer";
    p.textContent = error.message;
    addMessage("assistant refused", p);
    status.textContent = "Could not reach the handbook";
  } finally {
    send.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question) ask(question);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

thread.addEventListener("click", (event) => {
  const button = event.target.closest("[data-question]");
  if (!button) return;
  ask(button.dataset.question);
});

pages.addEventListener("click", (event) => {
  const button = event.target.closest("[data-doc]");
  if (button) showPage(button.dataset.doc);
});

fetch("/handbook")
  .then((response) => response.json())
  .then((items) => {
    for (const page of items) {
      handbook.set(page.doc_name, page);
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.doc = page.doc_name;
      button.innerHTML = `<span class="page-title"></span><span class="page-file"></span>`;
      button.querySelector(".page-title").textContent = page.doc_name === "sla.md" ? "SLA" : page.title;
      button.querySelector(".page-file").textContent = page.doc_name;
      item.append(button);
      pages.append(item);
    }
  })
  .catch(() => {
    status.textContent = "Handbook list did not load";
  });
