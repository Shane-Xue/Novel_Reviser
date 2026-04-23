const form = document.getElementById("review-form");
const articleInput = document.getElementById("article-input");
const submitButton = document.getElementById("submit-button");
const statusText = document.getElementById("status-text");
const results = document.getElementById("results");
const sessionUser = document.getElementById("session-user");
const logoutButton = document.getElementById("logout-button");
const settingsButton = document.getElementById("settings-button");

const criteriaDescription = document.getElementById("criteria-description");
const workflowList = document.getElementById("workflow-list");
const dimensionList = document.getElementById("dimension-list");

const modeBadge = document.getElementById("mode-badge");
const overallScore = document.getElementById("overall-score");
const overallGrade = document.getElementById("overall-grade");
const summaryText = document.getElementById("summary-text");
const strengthList = document.getElementById("strength-list");
const scoreBars = document.getElementById("score-bars");
const revisionSheet = document.getElementById("revision-sheet");
const findingsList = document.getElementById("findings-list");
const rewriteOutput = document.getElementById("rewrite-output");
const radarChart = document.getElementById("radar-chart");
const fallbackNote = document.getElementById("fallback-note");
const providerNote = document.getElementById("provider-note");

const settingsModal = document.getElementById("settings-modal");
const settingsBackdrop = document.getElementById("settings-backdrop");
const settingsClose = document.getElementById("settings-close");
const settingsForm = document.getElementById("settings-form");
const baseUrlInput = document.getElementById("base-url-input");
const modelInput = document.getElementById("model-input");
const apiKeyInput = document.getElementById("api-key-input");
const settingsSave = document.getElementById("settings-save");
const settingsStatus = document.getElementById("settings-status");

let currentSettings = null;

async function ensureSession() {
  const response = await fetch("/api/session");
  const payload = await response.json();
  if (!payload.authenticated) {
    window.location.href = "/login";
    throw new Error("Authentication required.");
  }
  sessionUser.textContent = payload.username;
}

async function loadCriteria() {
  const response = await fetch("/api/criteria");
  if (response.status === 401) {
    window.location.href = "/login";
    throw new Error("Authentication required.");
  }
  const criteria = await response.json();
  renderCriteria(criteria);
}

async function loadSettings() {
  const response = await fetch("/api/settings");
  if (response.status === 401) {
    window.location.href = "/login";
    throw new Error("Authentication required.");
  }
  const settings = await response.json();
  currentSettings = settings;
  baseUrlInput.value = settings.base_url || "";
  modelInput.value = settings.model || "";
  apiKeyInput.value = "";
  providerNote.textContent = settings.has_api_key
    ? `Provider: ${settings.model} via ${settings.base_url}`
    : `Provider not configured. Open settings to add an API key.`;
}

function renderCriteria(criteria) {
  criteriaDescription.textContent = criteria.description;

  workflowList.innerHTML = criteria.workflow
    .map(
      (step, index) => `
        <div class="workflow-item">
          <strong>Step ${index + 1}</strong>
          <div>${escapeHtml(step)}</div>
        </div>
      `,
    )
    .join("");

  dimensionList.innerHTML = criteria.dimensions
    .map(
      (dimension) => `
        <div class="dimension-item">
          <strong>${escapeHtml(dimension.label)}</strong>
          <div>${escapeHtml(dimension.focus)}</div>
          <div class="score-meta">Weight: ${Math.round(dimension.weight * 100)}%</div>
        </div>
      `,
    )
    .join("");
}

function renderReview(review) {
  results.classList.remove("hidden");
  modeBadge.textContent = review.mode === "llm" ? "LLM Review" : "Heuristic Review";
  overallScore.textContent = review.overall_score;
  overallGrade.textContent = review.grade;
  summaryText.textContent = review.summary;
  rewriteOutput.textContent = review.revised_excerpt || "No excerpt generated.";
  fallbackNote.textContent = review.fallback_reason
    ? `LLM unavailable, fallback reviewer used: ${review.fallback_reason}`
    : "";
  fallbackNote.classList.toggle("hidden", !review.fallback_reason);

  strengthList.innerHTML = review.strengths
    .map((item) => `<div class="token">${escapeHtml(item)}</div>`)
    .join("");

  scoreBars.innerHTML = review.scores
    .map(
      (item) => `
        <div class="score-row">
          <div class="score-head">
            <strong>${escapeHtml(item.label)}</strong>
            <span>${item.score}/100</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width: ${item.score}%"></div>
          </div>
          <p class="score-meta">${escapeHtml(item.rationale)}</p>
        </div>
      `,
    )
    .join("");

  revisionSheet.innerHTML = review.revisions.length
    ? review.revisions
        .map(
          (item) => `
            <div class="revision-card">
              <span class="priority priority-${escapeHtml(item.priority)}">${escapeHtml(item.priority)}</span>
              <strong>${escapeHtml(item.issue)}</strong>
              <p>${escapeHtml(item.action)}</p>
              <p class="score-meta">${escapeHtml(item.impact)}</p>
            </div>
          `,
        )
        .join("")
    : `<div class="revision-card"><strong>No urgent revisions flagged.</strong><p>The draft looks stable based on the current rubric.</p></div>`;

  findingsList.innerHTML = review.findings
    .map(
      (item) => `
        <div class="finding-card">
          <strong>${escapeHtml(item.title)}</strong>
          <p>${escapeHtml(item.detail)}</p>
        </div>
      `,
    )
    .join("");

  drawRadar(review.scores);
}

function openSettingsModal() {
  settingsStatus.textContent = currentSettings?.has_api_key
    ? "A saved API key exists. Leave the key field blank to keep it."
    : "No saved API key yet. Add one to enable model-backed reviews.";
  settingsModal.classList.remove("hidden");
  settingsModal.setAttribute("aria-hidden", "false");
}

function closeSettingsModal() {
  settingsModal.classList.add("hidden");
  settingsModal.setAttribute("aria-hidden", "true");
}

function drawRadar(scores) {
  const center = 160;
  const radius = 112;
  const rings = [0.25, 0.5, 0.75, 1];
  const count = scores.length;

  const grid = rings
    .map((ring) => {
      const points = scores
        .map((_, index) => pointString(index, ring * radius, count, center))
        .join(" ");
      return `<polygon points="${points}" fill="none" stroke="rgba(61,46,31,0.15)" stroke-width="1"></polygon>`;
    })
    .join("");

  const spokes = scores
    .map((_, index) => {
      const point = pointFor(index, radius, count, center);
      return `<line x1="${center}" y1="${center}" x2="${point.x}" y2="${point.y}" stroke="rgba(61,46,31,0.15)" stroke-width="1"></line>`;
    })
    .join("");

  const shapePoints = scores
    .map((item, index) => pointString(index, (item.score / 100) * radius, count, center))
    .join(" ");

  const labels = scores
    .map((item, index) => {
      const point = pointFor(index, radius + 24, count, center);
      return `<text x="${point.x}" y="${point.y}" text-anchor="middle" font-size="11" fill="#6b5d50">${escapeHtml(item.label)}</text>`;
    })
    .join("");

  radarChart.innerHTML = `
    ${grid}
    ${spokes}
    <polygon points="${shapePoints}" fill="rgba(187,77,0,0.24)" stroke="#bb4d00" stroke-width="3"></polygon>
    ${scores
      .map((item, index) => {
        const point = pointFor(index, (item.score / 100) * radius, count, center);
        return `<circle cx="${point.x}" cy="${point.y}" r="4" fill="#743500"></circle>`;
      })
      .join("")}
    ${labels}
  `;
}

function pointFor(index, radius, count, center) {
  const angle = (Math.PI * 2 * index) / count - Math.PI / 2;
  const x = center + Math.cos(angle) * radius;
  const y = center + Math.sin(angle) * radius;
  return { x: x.toFixed(2), y: y.toFixed(2) };
}

function pointString(index, radius, count, center) {
  const point = pointFor(index, radius, count, center);
  return `${point.x},${point.y}`;
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const article = articleInput.value.trim();

  if (!article) {
    statusText.textContent = "Paste article text before requesting a review.";
    return;
  }

  submitButton.disabled = true;
  statusText.textContent = "Review in progress...";

  try {
    const response = await fetch("/api/review", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ article }),
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Review failed.");
    }

    renderCriteria(payload.criteria);
    renderReview(payload.review);
    statusText.textContent = "Review complete.";
  } catch (err) {
    statusText.textContent = err.message;
  } finally {
    submitButton.disabled = false;
  }
});

logoutButton.addEventListener("click", async () => {
  await fetch("/api/logout", { method: "POST" });
  window.location.href = "/login";
});

settingsButton.addEventListener("click", () => {
  openSettingsModal();
});

settingsClose.addEventListener("click", () => {
  closeSettingsModal();
});

settingsBackdrop.addEventListener("click", () => {
  closeSettingsModal();
});

settingsForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  settingsSave.disabled = true;
  settingsStatus.textContent = "Saving settings...";

  try {
    const payload = {
      base_url: baseUrlInput.value.trim(),
      model: modelInput.value.trim(),
    };
    if (apiKeyInput.value) {
      payload.api_key = apiKeyInput.value;
    }

    const response = await fetch("/api/settings", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    const settings = await response.json();
    if (!response.ok) {
      throw new Error(settings.error || "Failed to save settings.");
    }

    currentSettings = settings;
    apiKeyInput.value = "";
    providerNote.textContent = settings.has_api_key
      ? `Provider: ${settings.model} via ${settings.base_url}`
      : `Provider not configured. Open settings to add an API key.`;
    settingsStatus.textContent = "Settings saved.";
    closeSettingsModal();
  } catch (error) {
    settingsStatus.textContent = error.message;
  } finally {
    settingsSave.disabled = false;
  }
});

ensureSession()
  .then(loadCriteria)
  .then(loadSettings)
  .catch(() => {
    statusText.textContent = "Failed to load criteria.";
  });
