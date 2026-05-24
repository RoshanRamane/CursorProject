const API = "";

const uploadZone = document.getElementById("upload-zone");
const fileInput = document.getElementById("file-input");
const uploadStatus = document.getElementById("upload-status");
const documentList = document.getElementById("document-list");
const refreshDocsBtn = document.getElementById("refresh-docs");
const statusDot = document.getElementById("status-dot");
const statusText = document.getElementById("status-text");
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");

let welcomeRemoved = false;
let isChatting = false;

function removeWelcome() {
  if (!welcomeRemoved) {
    const welcome = chatMessages.querySelector(".welcome");
    if (welcome) welcome.remove();
    welcomeRemoved = true;
  }
}

function showUploadStatus(message, type) {
  uploadStatus.textContent = message;
  uploadStatus.className = `upload-status ${type}`;
  uploadStatus.classList.remove("hidden");
}

function hideUploadStatus() {
  uploadStatus.classList.add("hidden");
}

async function checkHealth() {
  try {
    const res = await fetch(`${API}/health`);
    const data = await res.json();

    if (data.ollama_reachable) {
      statusDot.className = "status-dot ok";
      statusText.textContent = `${data.chat_model} · ${data.documents_in_index} doc(s)`;
      sendBtn.disabled = isChatting;
    } else {
      statusDot.className = "status-dot error";
      statusText.textContent = "Ollama offline — start Ollama app";
      sendBtn.disabled = true;
    }
  } catch {
    statusDot.className = "status-dot error";
    statusText.textContent = "API unreachable";
    sendBtn.disabled = true;
  }
}

async function loadDocuments() {
  try {
    const res = await fetch(`${API}/api/documents`);
    const docs = await res.json();

    if (!docs.length) {
      documentList.innerHTML = '<li class="empty-state">No documents yet</li>';
      return;
    }

    documentList.innerHTML = docs
      .map(
        (doc) => `
      <li data-id="${doc.document_id}">
        <div class="doc-info">
          <span class="doc-name" title="${escapeHtml(doc.filename)}">${escapeHtml(doc.filename)}</span>
          <span class="doc-meta">${doc.chunk_count} chunk${doc.chunk_count === 1 ? "" : "s"}</span>
        </div>
        <button type="button" class="btn-delete" data-id="${doc.document_id}" title="Remove">×</button>
      </li>
    `
      )
      .join("");

    documentList.querySelectorAll(".btn-delete").forEach((btn) => {
      btn.addEventListener("click", () => deleteDocument(btn.dataset.id));
    });
  } catch {
    documentList.innerHTML = '<li class="empty-state">Failed to load documents</li>';
  }
}

async function deleteDocument(documentId) {
  if (!confirm("Remove this document from the index?")) return;

  try {
    const res = await fetch(`${API}/api/documents/${documentId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Delete failed");
    await loadDocuments();
    await checkHealth();
  } catch {
    alert("Could not delete document.");
  }
}

async function uploadFile(file) {
  const allowed = [".pdf", ".docx", ".txt"];
  const ext = "." + file.name.split(".").pop().toLowerCase();
  if (!allowed.includes(ext)) {
    showUploadStatus("Only PDF, DOCX, and TXT files are supported.", "error");
    return;
  }

  showUploadStatus(`Indexing ${file.name}…`, "loading");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch(`${API}/api/ingest`, { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || "Upload failed");
    }

    showUploadStatus(`Indexed ${data.filename} (${data.chunks_indexed} chunks)`, "success");
    setTimeout(hideUploadStatus, 4000);
    await loadDocuments();
    await checkHealth();
  } catch (err) {
    showUploadStatus(err.message || "Upload failed", "error");
  }

  fileInput.value = "";
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function appendUserMessage(text) {
  removeWelcome();
  const el = document.createElement("div");
  el.className = "message message-user";
  el.innerHTML = `
    <div class="message-label">You</div>
    <div class="bubble">${escapeHtml(text)}</div>
  `;
  chatMessages.appendChild(el);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendAssistantMessage(answer, sources, isLoading = false) {
  removeWelcome();
  const el = document.createElement("div");
  el.className = "message message-assistant";

  let sourcesHtml = "";
  if (sources && sources.length > 0) {
    sourcesHtml = `
      <div class="sources">
        <div class="sources-title">Sources</div>
        ${sources
          .map(
            (s, i) => `
          <div class="source-card">
            <div class="source-header">
              <span class="source-file">[${i + 1}] ${escapeHtml(s.filename)}${s.page != null ? ` · p.${s.page}` : ""}</span>
              <span class="source-score">${(s.score * 100).toFixed(0)}% match</span>
            </div>
            <div class="source-excerpt">${escapeHtml(s.excerpt)}</div>
          </div>
        `
          )
          .join("")}
      </div>
    `;
  }

  el.innerHTML = `
    <div class="message-label">Assistant</div>
    <div class="bubble${isLoading ? " loading" : ""}">${isLoading ? "Thinking…" : escapeHtml(answer)}</div>
    ${isLoading ? "" : sourcesHtml}
  `;
  chatMessages.appendChild(el);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return el;
}

async function sendMessage(query) {
  if (!query.trim() || isChatting) return;

  isChatting = true;
  sendBtn.disabled = true;
  chatInput.disabled = true;

  appendUserMessage(query);
  chatInput.value = "";
  autoResizeTextarea();

  const loadingEl = appendAssistantMessage("", [], true);

  try {
    const res = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Chat request failed");
    }

    loadingEl.remove();
    appendAssistantMessage(data.answer, data.sources);
  } catch (err) {
    loadingEl.remove();
    appendAssistantMessage(
      `Sorry, something went wrong: ${err.message}\n\nMake sure Ollama is running and models are pulled.`,
      []
    );
  } finally {
    isChatting = false;
    chatInput.disabled = false;
    chatInput.focus();
    await checkHealth();
  }
}

function autoResizeTextarea() {
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(chatInput.scrollHeight, 160) + "px";
}

// Upload handlers
uploadZone.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
});

uploadZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  uploadZone.classList.add("dragover");
});

uploadZone.addEventListener("dragleave", () => {
  uploadZone.classList.remove("dragover");
});

uploadZone.addEventListener("drop", (e) => {
  e.preventDefault();
  uploadZone.classList.remove("dragover");
  if (e.dataTransfer.files[0]) uploadFile(e.dataTransfer.files[0]);
});

// Chat handlers
chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const query = chatInput.value.trim();
  if (query) sendMessage(query);
});

chatInput.addEventListener("input", autoResizeTextarea);

chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    chatForm.requestSubmit();
  }
});

refreshDocsBtn.addEventListener("click", loadDocuments);

// Init
checkHealth();
loadDocuments();
setInterval(checkHealth, 30000);
