const messagesEl = document.getElementById("messages");
const emptyStateEl = document.getElementById("empty-state");
const askForm = document.getElementById("ask-form");
const questionInput = document.getElementById("question-input");
const submitBtn = document.getElementById("submit-btn");
const clearBtn = document.getElementById("clear-btn");
const runAllBtn = document.getElementById("run-all-btn");
const questionListEl = document.getElementById("question-list");

function hideEmptyState() {
  if (emptyStateEl) {
    emptyStateEl.hidden = true;
  }
}

function appendUserMessage(text, label = "") {
  hideEmptyState();
  const card = document.createElement("div");
  card.className = "msg msg-user";
  const body = document.createElement("p");
  body.className = "msg-body";
  body.textContent = label ? `${label}: ${text}` : text;
  card.appendChild(body);
  messagesEl.appendChild(card);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function appendBotMessage(data) {
  hideEmptyState();
  const card = document.createElement("div");
  card.className = "msg msg-bot";

  const label = document.createElement("div");
  label.className = "msg-label";
  label.textContent = "NovaPay RAG Assistant";
  card.appendChild(label);

  if (data.error) {
    const errP = document.createElement("p");
    errP.className = "msg-body";
    errP.textContent = `Error: ${data.error}`;
    card.appendChild(errP);
  } else if (data.answer === "[not found]") {
    const badge = document.createElement("span");
    badge.className = "not-found-badge";
    badge.textContent = "[not found]";
    card.appendChild(badge);
  } else {
    const body = document.createElement("p");
    body.className = "msg-body";
    body.textContent = data.answer;
    card.appendChild(body);

    if (Array.isArray(data.sources) && data.sources.length > 0) {
      const sourcesRow = document.createElement("div");
      sourcesRow.className = "sources-row";

      const srcLabel = document.createElement("span");
      srcLabel.className = "sources-label";
      srcLabel.textContent = "Sources:";
      sourcesRow.appendChild(srcLabel);

      for (const src of data.sources) {
        const pill = document.createElement("span");
        pill.className = "source-pill";
        pill.textContent = src;
        sourcesRow.appendChild(pill);
      }
      card.appendChild(sourcesRow);
    }
  }

  messagesEl.appendChild(card);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setLoading(isLoading) {
  submitBtn.disabled = isLoading;
  runAllBtn.disabled = isLoading;
  submitBtn.querySelector(".btn-label").textContent = isLoading ? "Thinking..." : "Ask";
}

async function askQuestion(question, label = "") {
  const trimmed = question.trim();
  if (!trimmed) return;

  appendUserMessage(trimmed, label);
  setLoading(true);

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmed }),
    });
    const data = await res.json();
    appendBotMessage(data);
  } catch (err) {
    appendBotMessage({ error: err.message || "Request failed." });
  } finally {
    setLoading(false);
    questionInput.focus();
  }
}

async function runAllAssessment() {
  setLoading(true);
  try {
    const res = await fetch("/api/eval", { method: "POST" });
    const data = await res.json();
    if (data.error) {
      appendBotMessage({ error: data.error });
      return;
    }
    for (const item of data.results || []) {
      appendUserMessage(item.question, item.id);
      appendBotMessage(item);
    }
  } catch (err) {
    appendBotMessage({ error: err.message || "Batch evaluation failed." });
  } finally {
    setLoading(false);
  }
}

async function loadInfo() {
  try {
    const res = await fetch("/api/info");
    const info = await res.json();
    document.getElementById("status-text").textContent =
      info.chunk_count > 0 ? "ChromaDB Ready" : "Index Empty";
    document.getElementById("meta-pdf").textContent = info.pdf_name || "—";
    document.getElementById("meta-chunks").textContent = `${info.chunk_count} chunks`;
    document.getElementById("meta-model").textContent = info.model || "—";

    questionListEl.replaceChildren();
    for (const item of info.questions || []) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "question-chip";

      const qid = document.createElement("span");
      qid.className = "qid";
      qid.textContent = item.id;

      const text = document.createTextNode(item.question);
      btn.appendChild(qid);
      btn.appendChild(text);

      btn.addEventListener("click", () => {
        askQuestion(item.question, item.id);
      });
      questionListEl.appendChild(btn);
    }
  } catch {
    document.getElementById("status-text").textContent = "Server Offline";
  }
}

askForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = questionInput.value;
  questionInput.value = "";
  askQuestion(q);
});

clearBtn.addEventListener("click", () => {
  messagesEl.replaceChildren();
  if (emptyStateEl) {
    emptyStateEl.hidden = false;
    messagesEl.appendChild(emptyStateEl);
  }
});

runAllBtn.addEventListener("click", runAllAssessment);

loadInfo();
