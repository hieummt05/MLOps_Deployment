const state = {
  role: "customer",
  user: null,
  token: sessionStorage.getItem("emotionopsToken") || "",
  page: "customerDashboard",
  backendUrl: localStorage.getItem("backendUrl") || `${location.origin.replace(/\/$/, "")}`.replace(":8501", ":8000"),
  lastUpload: null,
  runs: null,
  analytics: null,
  reports: null,
  datasets: [],
  reviewQueue: [],
  candidates: [],
  releases: [],
  auditLog: [],
};

const pages = {
  customer: [
    ["customerDashboard", "Dashboard"],
    ["customerPredict", "Predict Comment"],
    ["customerUpload", "Upload Dataset"],
    ["customerDatasets", "Dataset History"],
    ["customerTraining", "Training Runs"],
    ["customerReview", "Review Queue"],
    ["customerReports", "Reports"],
  ],
  admin: [
    ["adminDashboard", "Admin Dashboard"],
    ["adminDatasets", "Dataset Management"],
    ["adminTrain", "Training Jobs"],
    ["adminModels", "Model Registry"],
    ["adminCandidates", "Candidate Comparison"],
    ["adminReview", "Review Queue"],
    ["adminAudit", "Audit Log"],
    ["adminReports", "System Reports"],
  ],
};

const pageMeta = {
  customerDashboard: ["Customer Dashboard", "Your prediction, dataset, and training workflow."],
  customerPredict: ["Predict Comment", "Analyze one comment and inspect probabilities."],
  customerUpload: ["Upload Dataset", "Create a dataset version and quality report."],
  customerDatasets: ["Dataset History", "Your uploaded datasets and quality reports."],
  customerTraining: ["Training Runs", "Training requests linked to your datasets."],
  customerReview: ["Review Queue", "Low-confidence predictions that need correction."],
  customerReports: ["Reports", "Reports and exports available to you."],
  adminDashboard: ["Admin Dashboard", "System-level uploads, predictions, and model metrics."],
  adminDatasets: ["Dataset Management", "All dataset versions and quality reports."],
  adminTrain: ["Training Jobs", "Upload candidate data and trigger gated retraining."],
  adminModels: ["Model Registry", "Current production model and release history."],
  adminCandidates: ["Candidate Comparison", "Compare candidate runs and promote passing models."],
  adminReview: ["Global Review Queue", "Review low-confidence predictions across users."],
  adminAudit: ["Audit Log", "Operational trace of user and model-governance actions."],
  adminReports: ["System Reports", "Export system summaries for reporting."],
};

const $ = (id) => document.getElementById(id);

function apiBase() {
  return state.backendUrl.replace(/\/$/, "");
}

function authHeaders(extra = {}) {
  return state.token ? { ...extra, Authorization: `Bearer ${state.token}` } : extra;
}

async function apiGet(path) {
  const response = await fetch(`${apiBase()}/api${path}`, { headers: authHeaders() });
  if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
  return response.json();
}

async function apiPost(path, body = {}) {
  const response = await fetch(`${apiBase()}/api${path}`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
  return response.json();
}

function fmt(value, fallback = "-") {
  if (value === null || value === undefined || value === "") return fallback;
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(4);
  return String(value);
}

function pct(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "-";
  return `${(Number(value) * 100).toFixed(1)}%`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function metric(label, value, note = "") {
  return `<article class="metric-card"><span>${label}</span><strong>${value}</strong><small>${note}</small></article>`;
}

function table(headers, rows) {
  return `
    <table class="table">
      <thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead>
      <tbody>
        ${
          rows.length
            ? rows.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")
            : `<tr><td colspan="${headers.length}">No data yet.</td></tr>`
        }
      </tbody>
    </table>`;
}

function setStatus(text, kind = "neutral") {
  $("apiStatus").textContent = text;
  $("apiStatus").className = `status-pill ${kind}`;
}

function renderNav() {
  $("roleBadge").textContent = state.role === "admin" ? `Admin: ${state.user?.username || ""}` : `Customer: ${state.user?.username || ""}`;
  $("navItems").innerHTML = pages[state.role]
    .map(([id, label]) => `<button class="nav-btn ${state.page === id ? "active" : ""}" data-page="${id}">${label}</button>`)
    .join("");
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.page = btn.dataset.page;
      render();
    });
  });
}

function showPage(id) {
  document.querySelectorAll(".page").forEach((el) => el.classList.add("hidden"));
  $(id).classList.remove("hidden");
  const [title, subtitle] = pageMeta[id];
  $("pageTitle").textContent = title;
  $("pageSubtitle").textContent = subtitle;
}

async function refreshCommon() {
  try {
    await apiGet("/health");
    setStatus("API online", "ok");
  } catch {
    setStatus("API offline", "bad");
  }

  const safe = async (fn, fallback) => {
    try {
      return await fn();
    } catch {
      return fallback;
    }
  };
  state.runs = await safe(() => apiGet("/training/runs"), { current: null, releases: [], training_runs: [] });
  state.analytics = await safe(() => apiGet("/analytics/summary"), null);
  state.reports = await safe(() => apiGet("/reports"), { files: [] });
  state.datasets = (await safe(() => apiGet("/datasets"), { datasets: [] })).datasets || [];
  state.reviewQueue = (await safe(() => apiGet("/review-queue"), { items: [] })).items || [];
  state.releases = (await safe(() => apiGet("/models/releases"), { releases: [] })).releases || [];
  if (state.role === "admin") {
    state.candidates = (await safe(() => apiGet("/models/candidates"), { candidates: [] })).candidates || [];
    state.auditLog = (await safe(() => apiGet("/audit-log"), { items: [] })).items || [];
  }
}

function currentMetrics() {
  return state.runs?.current?.metrics || {};
}

function renderCustomerDashboard() {
  const analytics = state.analytics || {};
  const current = state.runs?.current || {};
  const metrics = current.metrics || {};
  $("customerDashboard").innerHTML = `
    <div class="grid cols-3">
      ${metric("Current model", fmt(current.model_version || current.model_uri, "No promoted model"), "Production reference")}
      ${metric("My datasets", fmt(state.datasets.length, "0"), "Uploaded dataset versions")}
      ${metric("My predictions", fmt(analytics.total_predictions, "0"), "Tracked by backend")}
      ${metric("Macro-F1", pct(metrics.macro_f1), "Current model")}
      ${metric("Review queue", fmt(state.reviewQueue.length, "0"), "Low-confidence samples")}
      ${metric("Reports", fmt(state.reports?.count, "0"), "Generated markdown reports")}
    </div>
    <div class="grid cols-2" style="margin-top:16px">
      <section class="card">
        <h2>Recent training runs</h2>
        ${trainingRunsTable((state.runs?.training_runs || []).slice(0, 6))}
      </section>
      <section class="card">
        <h2>Recommended workflow</h2>
        <div class="timeline">
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Predict</strong><br>Analyze representative customer comments.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Review</strong><br>Correct low-confidence predictions.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Upload</strong><br>Build a better training dataset from reviewed samples.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Train</strong><br>Trigger gated retraining through CI/CD.</div></div>
        </div>
      </section>
    </div>`;
}

function renderPredict() {
  $("customerPredict").innerHTML = `
    <div class="grid cols-2">
      <section class="card">
        <h2>Comment input</h2>
        <textarea id="commentInput" placeholder="Example: I love this update, but the app still crashes sometimes."></textarea>
        <div class="toolbar" style="margin-top:12px">
          <button id="predictBtn">Analyze comment</button>
          <button id="sampleBtn" class="secondary">Use sample</button>
        </div>
      </section>
      <section class="card">
        <h2>Result</h2>
        <div id="predictionResult" class="notice">No prediction yet.</div>
      </section>
    </div>`;
  $("sampleBtn").addEventListener("click", () => {
    $("commentInput").value = "I am disappointed because the latest update broke my login, but support replied quickly.";
  });
  $("predictBtn").addEventListener("click", predictComment);
}

async function predictComment() {
  const text = $("commentInput").value.trim();
  if (!text) {
    $("predictionResult").innerHTML = `<div class="notice warning">Enter a comment first.</div>`;
    return;
  }
  $("predictionResult").innerHTML = `<div class="notice">Analyzing...</div>`;
  try {
    const result = await apiPost("/predict", { text });
    const probs = result.probabilities || {};
    $("predictionResult").innerHTML = `
      <div class="result-box">
        <div class="emotion-result">
          <div><span>Predicted emotion</span><br><strong>${fmt(result.label)}</strong></div>
          <div><span>Confidence</span><br><strong>${pct(result.score)}</strong></div>
        </div>
        <div class="grid cols-3">
          ${metric("Prediction ID", fmt(result.prediction_id), "Traceable review key")}
          ${metric("Sentiment group", fmt(result.sentiment_group), "Mapped from emotion")}
          ${metric("Low confidence", result.low_confidence ? "Yes" : "No", "Goes to review queue")}
        </div>
        <div class="bars">${probabilityBars(probs)}</div>
      </div>`;
    await refreshCommon();
  } catch (error) {
    $("predictionResult").innerHTML = `<div class="notice warning">Prediction failed: ${escapeHtml(error.message)}</div>`;
  }
}

function probabilityBars(probs) {
  return Object.entries(probs)
    .sort((a, b) => b[1] - a[1])
    .map(
      ([label, value]) => `
        <div class="bar-row">
          <strong>${label}</strong>
          <span class="bar-track"><span class="bar-fill" style="width:${Math.max(2, Number(value) * 100)}%"></span></span>
          <span>${pct(value)}</span>
        </div>`
    )
    .join("");
}

function uploadCard({ admin = false } = {}) {
  return `
    <section class="card">
      <h2>${admin ? "Upload candidate training dataset" : "Upload dataset"}</h2>
      <div class="drop-zone">
        <strong>CSV schema</strong>
        <span>Must contain one of: text, cleaned_text, comment, review, content.</span>
        <input id="${admin ? "adminDatasetInput" : "datasetInput"}" type="file" accept=".csv,text/csv" />
      </div>
      <div class="toolbar" style="margin-top:12px">
        <button id="${admin ? "adminUploadBtn" : "uploadBtn"}">Validate and upload</button>
        <button id="${admin ? "adminTriggerBtn" : "triggerBtn"}" class="secondary">Trigger training</button>
      </div>
      <div id="${admin ? "adminUploadResult" : "uploadResult"}" style="margin-top:12px" class="notice">Waiting for dataset.</div>
    </section>`;
}

function renderUpload() {
  $("customerUpload").innerHTML = `
    <div class="grid cols-2">
      ${uploadCard()}
      <section class="card">
        <h2>Training wait state</h2>
        <div class="timeline">
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Uploaded</strong><br>Backend validates CSV and creates dataset_id.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Quality checked</strong><br>Missing text, duplicates, label distribution are reported.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Training queued</strong><br>CI/Airflow receives dataset metadata.</div></div>
          <div class="timeline-item"><span class="timeline-dot"></span><div><strong>Promotion</strong><br>Admin promotes only passing candidates.</div></div>
        </div>
      </section>
    </div>`;
  bindUpload("datasetInput", "uploadBtn", "triggerBtn", "uploadResult");
}

function renderDatasets(targetId, admin = false) {
  const rows = state.datasets || [];
  $(targetId).innerHTML = `
    <section class="card">
      <h2>${admin ? "All datasets" : "My datasets"}</h2>
      ${table(
        ["Dataset", "Owner", "Rows", "Status", "Duplicate rate", "Actions"],
        rows.map((item) => [
          `<code>${fmt(item.dataset_id)}</code>`,
          fmt(item.owner),
          fmt(item.rows),
          fmt(item.status),
          pct(item.quality?.duplicate_rate),
          `<button class="secondary" data-dataset-detail="${item.dataset_id}">Details</button>`,
        ])
      )}
      <div id="${targetId}Detail" style="margin-top:16px"></div>
    </section>`;
  document.querySelectorAll("[data-dataset-detail]").forEach((btn) => {
    btn.addEventListener("click", () => showDatasetDetail(btn.dataset.datasetDetail, `${targetId}Detail`));
  });
}

async function showDatasetDetail(datasetId, outputId) {
  const out = $(outputId);
  out.innerHTML = `<div class="notice">Loading dataset detail...</div>`;
  try {
    const detail = await apiGet(`/datasets/${datasetId}`);
    const quality = await apiGet(`/datasets/${datasetId}/quality`);
    out.innerHTML = `
      <div class="card">
        <h3>Dataset detail: <code>${datasetId}</code></h3>
        <div class="grid cols-3">
          ${metric("Rows", fmt(detail.dataset.rows), "Uploaded rows")}
          ${metric("Missing text", fmt(quality.quality.missing_text_rows), "Quality check")}
          ${metric("Duplicates", fmt(quality.quality.duplicate_text_rows), pct(quality.quality.duplicate_rate))}
        </div>
        <h3>Label distribution</h3>
        ${table(["Label", "Rows"], Object.entries(quality.quality.label_distribution || {}).map(([k, v]) => [k, v]))}
        <h3>Linked training runs</h3>
        ${trainingRunsTable(detail.training_runs || [])}
      </div>`;
  } catch (error) {
    out.innerHTML = `<div class="notice warning">Could not load detail: ${escapeHtml(error.message)}</div>`;
  }
}

function trainingRunsTable(runs) {
  return table(
    ["Run", "Dataset", "Owner", "Status", "Created", "Macro-F1"],
    (runs || []).map((item) => [
      `<code>${fmt(item.training_run_id)}</code>`,
      fmt(item.dataset_id || item.dataset_uri),
      fmt(item.owner),
      fmt(item.status),
      fmt(item.created_at),
      pct(item.metrics?.macro_f1),
    ])
  );
}

function renderTraining(targetId) {
  $(targetId).innerHTML = `<section class="card"><h2>Training runs</h2>${trainingRunsTable(state.runs?.training_runs || [])}</section>`;
}

function renderReview(targetId, admin = false) {
  $(targetId).innerHTML = `
    <section class="card">
      <div class="toolbar">
        <h2 style="margin-right:auto">${admin ? "Global" : "My"} review queue</h2>
        <button id="${targetId}ExportBtn" class="secondary">Export reviewed CSV</button>
      </div>
      ${table(
        ["Prediction", "Owner", "Text", "Predicted", "Score", "Status", "Review"],
        (state.reviewQueue || []).map((item) => [
          `<code>${fmt(item.prediction_id)}</code>`,
          fmt(item.owner),
          escapeHtml((item.text || "").slice(0, 120)),
          fmt(item.label),
          pct(item.score),
          fmt(item.status),
          reviewForm(item.prediction_id),
        ])
      )}
    </section>`;
  document.querySelectorAll("[data-review-id]").forEach((btn) => {
    btn.addEventListener("click", () => submitReview(btn.dataset.reviewId));
  });
  $(`${targetId}ExportBtn`).addEventListener("click", exportReviewQueue);
}

function reviewForm(predictionId) {
  return `
    <div class="toolbar">
      <select id="label_${predictionId}">
        ${["anger", "disgust", "fear", "joy", "love", "neutral", "optimism", "sadness", "surprise"].map((x) => `<option value="${x}">${x}</option>`).join("")}
      </select>
      <select id="decision_${predictionId}">
        <option value="keep">keep</option>
        <option value="fix">fix</option>
        <option value="drop">drop</option>
      </select>
      <button class="secondary" data-review-id="${predictionId}">Save</button>
    </div>`;
}

async function submitReview(predictionId) {
  await apiPost(`/review-queue/${predictionId}/review`, {
    corrected_label: $(`label_${predictionId}`).value,
    decision: $(`decision_${predictionId}`).value,
    reviewer_note: "",
  });
  await refreshCommon();
  render();
}

async function exportReviewQueue() {
  const result = await apiPost("/review-queue/export", {});
  alert(`Exported ${result.rows} rows to ${result.path}`);
}

function renderReports(targetId) {
  const files = state.reports?.files || [];
  $(targetId).innerHTML = `
    <section class="card">
      <div class="toolbar">
        <h2 style="margin-right:auto">Reports</h2>
        <button id="${targetId}ExportMd" class="secondary">Export Markdown summary</button>
        <button id="${targetId}ExportJson" class="secondary">Export JSON summary</button>
      </div>
      ${table(
        ["Name", "Path", "Modified"],
        files.map((item) => [fmt(item.name), `<code>${fmt(item.path)}</code>`, new Date(item.modified * 1000).toLocaleString()])
      )}
    </section>`;
  $(`${targetId}ExportMd`).addEventListener("click", () => exportReport("markdown"));
  $(`${targetId}ExportJson`).addEventListener("click", () => exportReport("json"));
}

async function exportReport(format) {
  const result = await apiPost("/reports/export", { format, scope: "summary" });
  alert(`Report exported to ${result.path}`);
  await refreshCommon();
  render();
}

function renderAdminDashboard() {
  const analytics = state.analytics || {};
  const metrics = currentMetrics();
  $("adminDashboard").innerHTML = `
    <div class="grid cols-3">
      ${metric("Datasets uploaded", fmt(analytics.total_uploads, "0"), "All users")}
      ${metric("Predicted comments", fmt(analytics.total_predictions, "0"), "All users")}
      ${metric("Low-confidence", fmt(analytics.low_confidence_predictions, "0"), "Review candidates")}
      ${metric("Model accuracy", pct(analytics.model_accuracy ?? metrics.accuracy), "Current release")}
      ${metric("Macro-F1", pct(analytics.model_macro_f1 ?? metrics.macro_f1), "Promotion metric")}
      ${metric("Candidates", fmt(state.candidates.length, "0"), "Train runs")}
    </div>
    <section class="card" style="margin-top:16px">
      <h2>Daily operations</h2>
      ${table(["Date", "Dataset uploads", "Comment predictions"], (analytics.by_day || []).map((row) => [row.date, row.uploads, row.predictions]))}
    </section>`;
}

function renderAdminTrain() {
  $("adminTrain").innerHTML = `
    <div class="grid cols-2">
      ${uploadCard({ admin: true })}
      <section class="card">
        <h2>Promotion policy</h2>
        <div class="notice">
          Candidate must pass macro-F1, per-class F1, and current-model comparison gates before deployment.
        </div>
        ${trainingRunsTable(state.runs?.training_runs || [])}
      </section>
    </div>`;
  bindUpload("adminDatasetInput", "adminUploadBtn", "adminTriggerBtn", "adminUploadResult");
}

function renderAdminModels() {
  const current = state.runs?.current || {};
  $("adminModels").innerHTML = `
    <div class="grid cols-2">
      <section class="card"><h2>Current model</h2><pre>${escapeHtml(JSON.stringify(current || {}, null, 2))}</pre></section>
      <section class="card">
        <h2>Stored release history</h2>
        ${table(
          ["Release", "Model", "Macro-F1", "Rollback"],
          (state.releases || []).map((item) => [
            fmt(item.release_id),
            fmt(item.model_version || item.model_uri),
            pct(item.metrics?.macro_f1),
            `<button class="secondary" data-rollback="${item.release_id}">Rollback</button>`,
          ])
        )}
      </section>
    </div>`;
  document.querySelectorAll("[data-rollback]").forEach((btn) => {
    btn.addEventListener("click", () => rollbackRelease(btn.dataset.rollback));
  });
}

function renderCandidates() {
  $("adminCandidates").innerHTML = `
    <section class="card">
      <h2>Candidate vs Production</h2>
      ${table(
        ["Candidate", "Dataset", "Status", "Macro-F1", "Gate", "Action"],
        (state.candidates || []).map((item) => [
          `<code>${fmt(item.training_run_id || item.release_id)}</code>`,
          fmt(item.dataset_id || item.dataset_uri),
          fmt(item.status),
          pct(item.metrics?.macro_f1),
          item.gate?.passed ? "pass" : escapeHtml((item.gate?.reasons || []).join("; ")),
          `<button class="secondary" data-promote="${item.training_run_id || item.release_id}">Promote</button>`,
        ])
      )}
    </section>`;
  document.querySelectorAll("[data-promote]").forEach((btn) => {
    btn.addEventListener("click", () => promoteCandidate(btn.dataset.promote));
  });
}

async function promoteCandidate(id) {
  try {
    const result = await apiPost(`/models/${id}/promote`, {});
    alert(`Promoted ${result.release.release_id}`);
    await refreshCommon();
    render();
  } catch (error) {
    alert(`Promotion failed: ${error.message}`);
  }
}

async function rollbackRelease(id) {
  try {
    await apiPost(`/models/${id}/rollback`, {});
    alert(`Rolled back to ${id}`);
    await refreshCommon();
    render();
  } catch (error) {
    alert(`Rollback failed: ${error.message}`);
  }
}

function renderAudit() {
  $("adminAudit").innerHTML = `
    <section class="card">
      <h2>Audit log</h2>
      ${table(
        ["Time", "User", "Role", "Action", "Details"],
        (state.auditLog || []).map((item) => [
          new Date((item.ts || 0) * 1000).toLocaleString(),
          fmt(item.username),
          fmt(item.role),
          fmt(item.action),
          `<code>${escapeHtml(JSON.stringify(item.details || {}))}</code>`,
        ])
      )}
    </section>`;
}

function bindUpload(inputId, uploadBtnId, triggerBtnId, outputId) {
  $(uploadBtnId).addEventListener("click", async () => {
    const input = $(inputId);
    if (!input.files.length) {
      $(outputId).textContent = "Choose a CSV file first.";
      return;
    }
    const form = new FormData();
    form.append("file", input.files[0]);
    $(outputId).textContent = "Uploading and running quality checks...";
    try {
      const response = await fetch(`${apiBase()}/api/datasets/upload`, { method: "POST", headers: authHeaders(), body: form });
      if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
      state.lastUpload = await response.json();
      $(outputId).innerHTML = `<pre>${escapeHtml(JSON.stringify(state.lastUpload, null, 2))}</pre>`;
      await refreshCommon();
    } catch (error) {
      $(outputId).textContent = `Upload failed: ${error.message}`;
    }
  });

  $(triggerBtnId).addEventListener("click", async () => {
    if (!state.lastUpload) {
      $(outputId).textContent = "Upload a dataset before triggering training.";
      return;
    }
    $(outputId).textContent = "Triggering training workflow...";
    try {
      const result = await apiPost(`/datasets/${state.lastUpload.dataset_id}/train`, {
        dataset_uri: state.lastUpload.dataset_uri,
        dataset_sha: state.lastUpload.dataset_sha,
        requested_by: state.user?.username || state.role,
        max_samples: 0,
      });
      $(outputId).innerHTML = `<pre>${escapeHtml(JSON.stringify(result, null, 2))}</pre>`;
      await refreshCommon();
    } catch (error) {
      $(outputId).textContent = `Trigger failed: ${error.message}`;
    }
  });
}

function render() {
  renderNav();
  showPage(state.page);
  if (state.page === "customerDashboard") renderCustomerDashboard();
  if (state.page === "customerPredict") renderPredict();
  if (state.page === "customerUpload") renderUpload();
  if (state.page === "customerDatasets") renderDatasets("customerDatasets");
  if (state.page === "customerTraining") renderTraining("customerTraining");
  if (state.page === "customerReview") renderReview("customerReview");
  if (state.page === "customerReports") renderReports("customerReports");
  if (state.page === "adminDashboard") renderAdminDashboard();
  if (state.page === "adminDatasets") renderDatasets("adminDatasets", true);
  if (state.page === "adminTrain") renderAdminTrain();
  if (state.page === "adminModels") renderAdminModels();
  if (state.page === "adminCandidates") renderCandidates();
  if (state.page === "adminReview") renderReview("adminReview", true);
  if (state.page === "adminAudit") renderAudit();
  if (state.page === "adminReports") renderReports("adminReports");
}

async function refreshAndRender() {
  $("backendUrlInput").value = state.backendUrl;
  await refreshCommon();
  render();
}

async function login(event) {
  event.preventDefault();
  const payload = {
    role: $("roleSelect").value,
    username: $("usernameInput").value.trim(),
    password: $("passwordInput").value,
  };
  try {
    const response = await fetch(`${apiBase()}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
    const data = await response.json();
    state.token = data.token;
    state.user = data.user;
    state.role = data.user.role;
    state.page = state.role === "admin" ? "adminDashboard" : "customerDashboard";
    sessionStorage.setItem("emotionopsToken", state.token);
    $("loginView").classList.add("hidden");
    $("appView").classList.remove("hidden");
    await refreshAndRender();
  } catch (error) {
    alert(`Login failed: ${error.message}`);
  }
}

async function resumeSession() {
  if (!state.token) return;
  try {
    const data = await apiGet("/auth/me");
    state.user = data.user;
    state.role = data.user.role;
    state.page = state.role === "admin" ? "adminDashboard" : "customerDashboard";
    $("loginView").classList.add("hidden");
    $("appView").classList.remove("hidden");
    await refreshAndRender();
  } catch {
    sessionStorage.removeItem("emotionopsToken");
    state.token = "";
  }
}

$("loginForm").addEventListener("submit", login);
$("logoutBtn").addEventListener("click", async () => {
  try {
    await apiPost("/auth/logout", {});
  } catch {}
  sessionStorage.removeItem("emotionopsToken");
  state.token = "";
  state.user = null;
  $("appView").classList.add("hidden");
  $("loginView").classList.remove("hidden");
});
$("refreshBtn").addEventListener("click", refreshAndRender);
$("backendUrlInput").addEventListener("change", async (event) => {
  state.backendUrl = event.target.value.trim();
  localStorage.setItem("backendUrl", state.backendUrl);
  await refreshAndRender();
});
$("backendUrlInput").value = state.backendUrl;
resumeSession();
