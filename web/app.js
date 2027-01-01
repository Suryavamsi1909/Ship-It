const form = document.getElementById("build-form");
const requirement = document.getElementById("requirement");
const startButton = document.getElementById("start");
const buildsEl = document.getElementById("builds");
const timelineEl = document.getElementById("timeline");
const fileListEl = document.getElementById("file-list");
let currentId = null;
let pollTimer = null;

const EXAMPLE = "Build TaskFlow, a small task list. I need to add a task, see the list, and mark a task done.";

document.getElementById("example").addEventListener("click", () => {
  requirement.value = EXAMPLE;
  requirement.focus();
});

document.querySelectorAll("[role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll("[role=tab]").forEach((item) => item.setAttribute("aria-selected", "false"));
    tab.setAttribute("aria-selected", "true");
    document.querySelectorAll(".panel").forEach((panel) => { panel.hidden = true; });
    document.getElementById("panel-" + tab.dataset.tab).hidden = false;
  });
});

function setStatus(text, kind) {
  const el = document.getElementById("build-status");
  el.textContent = text;
  el.className = "quiet" + (kind ? " " + kind : "");
}

async function refreshBuilds() {
  const response = await fetch("/api/builds");
  const data = await response.json();
  document.getElementById("provider").textContent = data.provider;
  buildsEl.innerHTML = data.builds.map((build) => `
    <button type="button" data-id="${build.id}" aria-current="${build.id === currentId ? "true" : "false"}">
      <strong>${build.status}</strong>
      ${build.requirement}
    </button>`).join("") || "<p class='quiet'>No builds yet.</p>";
  buildsEl.querySelectorAll("button[data-id]").forEach((button) => {
    button.addEventListener("click", () => openBuild(button.dataset.id));
  });
}

async function openBuild(buildId) {
  currentId = buildId;
  const response = await fetch("/api/builds/" + buildId);
  const build = await response.json();
  document.getElementById("build-title").textContent = build.requirement;
  const done = build.status === "passed" || build.status === "failed" || build.status === "blocked";
  setStatus(build.error || build.summary || ("Status: " + build.status), build.status === "passed" ? "ok" : (done ? "bad" : ""));
  timelineEl.innerHTML = build.events.map((event) => `<li><strong>${event.stage}</strong><span>${event.message}</span></li>`).join("");
  fileListEl.innerHTML = build.files.map((file) => `<button type="button" data-path="${file.path}">${file.path}</button>`).join("") || "<p class='quiet'>No files yet.</p>";
  fileListEl.querySelectorAll("button[data-path]").forEach((button) => {
    button.addEventListener("click", () => openFile(buildId, button.dataset.path));
  });
  document.getElementById("diff-view").textContent = build.diff || "No debug diff for this build.";
  document.getElementById("test-view").textContent = build.test_output || "Test output appears after pytest runs.";
  const download = document.getElementById("download");
  if (build.status === "passed") {
    download.hidden = false;
    download.href = "/api/builds/" + buildId + "/export.zip";
  } else {
    download.hidden = true;
  }
  await refreshBuilds();
  if (!done) {
    clearTimeout(pollTimer);
    pollTimer = setTimeout(() => openBuild(buildId), 400);
  }
}

async function openFile(buildId, path) {
  const response = await fetch("/api/builds/" + buildId + "/files/" + path);
  const data = await response.json();
  document.getElementById("file-view").textContent = data.content || data.detail || "Could not read that file.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  startButton.disabled = true;
  startButton.textContent = "Starting…";
  try {
    const response = await fetch("/api/builds", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ requirement: requirement.value }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "The build could not start.");
    await openBuild(data.id);
  } catch (error) {
    setStatus(error.message, "bad");
  } finally {
    startButton.disabled = false;
    startButton.textContent = "Start build";
  }
});

refreshBuilds().catch((error) => setStatus(error.message, "bad"));
