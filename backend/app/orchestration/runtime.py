import hashlib
import json
import threading
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from app.config import ARTIFACT_DIR, MAX_REPAIR_ATTEMPTS, WORKSPACE_DIR
from app.database.models import AgentEvent, AgentTask, Artifact, BuildSession, Project, SecurityFinding, TestResult, utcnow
from app.database.session import SessionLocal
from app.demo.taskflow import taskflow_files
from app.providers.registry import public_config
from app.sandbox.manager import sandbox_status
from app.tools.filesystem import WorkspaceFS
from app.tools.git import init_repo, status as git_status
from app.tools.testing import run_pytest

AGENTS = [
    ("planner", "Project Planner"),
    ("architect", "Software Architect"),
    ("frontend", "Frontend Engineer"),
    ("backend", "Backend Engineer"),
    ("database", "Database Engineer"),
    ("qa", "QA Engineer"),
    ("security", "Security Engineer"),
    ("devops", "DevOps Engineer"),
    ("reviewer", "Code Reviewer"),
]

_controls: dict[str, dict] = {}
_lock = threading.Lock()


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def emit(session, build_id: str, agent: str, event_type: str, message: str) -> None:
    session.add(AgentEvent(build_session_id=build_id, agent_name=agent, event_type=event_type, message=message))
    session.commit()


def control_for(build_id: str) -> dict:
    with _lock:
        return _controls.setdefault(build_id, {"pause": False, "cancel": False})


def wait_if_paused(build_id: str) -> None:
    while control_for(build_id)["pause"] and not control_for(build_id)["cancel"]:
        time.sleep(0.2)
    if control_for(build_id)["cancel"]:
        raise RuntimeError("Build cancelled.")


def start_build(build_id: str) -> None:
    thread = threading.Thread(target=run_build, args=(build_id,), daemon=True)
    thread.start()


def run_build(build_id: str) -> None:
    with SessionLocal() as session:
        build = session.get(BuildSession, build_id)
        project = session.get(Project, build.project_id)
        workspace = Path(project.workspace_path)
        fs = WorkspaceFS(workspace)
        build.status = "running"
        session.commit()
        emit(session, build_id, "orchestrator", "status", "Build started.")
        try:
            _execute(session, build, project, fs)
        except Exception as exc:  # noqa: BLE001
            build = session.get(BuildSession, build_id)
            build.status = "cancelled" if "cancelled" in str(exc).lower() else "failed"
            build.summary = str(exc)
            build.completed_at = utcnow()
            session.commit()
            emit(session, build_id, "orchestrator", "error", str(exc))


def _task(session, build_id: str, agent: str, description: str, deps: list[str]) -> AgentTask:
    task = AgentTask(
        id=new_id(),
        build_session_id=build_id,
        agent_name=agent,
        task_description=description,
        status="queued",
        dependencies=json.dumps(deps),
    )
    session.add(task)
    session.commit()
    return task


def _run_task(session, build_id: str, task: AgentTask, fn) -> dict:
    wait_if_paused(build_id)
    task.status = "running"
    task.started_at = utcnow()
    session.commit()
    emit(session, build_id, task.agent_name, "start", task.task_description)
    result = fn()
    task.status = "completed"
    task.completed_at = utcnow()
    task.result = json.dumps(result)
    session.commit()
    emit(session, build_id, task.agent_name, "complete", result.get("message", "Task completed."))
    return result


def _execute(session, build: BuildSession, project: Project, fs: WorkspaceFS) -> None:
    config = public_config()
    objective = build.objective
    plan_task = _task(session, build.id, "planner", "Analyze the requirement and write a plan.", [])
    plan = _run_task(session, build.id, plan_task, lambda: _plan(fs, objective, config))
    build.checkpoint = json.dumps({"stage": "planned", "plan": plan})
    session.commit()

    demo = "taskflow" in objective.lower() or "task flow" in objective.lower()
    if not demo:
        build.status = "blocked"
        build.summary = (
            "Demonstration mode can build the TaskFlow example. "
            "A configured model provider is required for other requirements."
            if config["demonstration_mode"]
            else "A model-backed generator is configured, but this build only implements the TaskFlow demonstration path."
        )
        build.completed_at = utcnow()
        session.commit()
        emit(session, build.id, "orchestrator", "blocked", build.summary)
        return

    arch_task = _task(session, build.id, "architect", "Design TaskFlow architecture.", [plan_task.id])
    _run_task(session, build.id, arch_task, lambda: _write_named(fs, taskflow_files(False), ["ARCHITECTURE.md", "docs/API.md"], "Architecture written."))

    db_task = _task(session, build.id, "database", "Create the SQLite data model.", [arch_task.id])
    _run_task(session, build.id, db_task, lambda: {"message": "Database models are defined in backend/app/main.py and created on startup.", "files": []})

    backend_task = _task(session, build.id, "backend", "Generate the TaskFlow API with an intentional status defect.", [db_task.id])
    frontend_task = _task(session, build.id, "frontend", "Generate the TaskFlow interface.", [db_task.id])
    files = taskflow_files(False)
    _run_task(session, build.id, backend_task, lambda: _write_named(fs, files, [path for path in files if path.startswith("backend/") or path in {"pytest.ini", "README.md", ".env.example"}], "Backend files written."))
    _run_task(session, build.id, frontend_task, lambda: _write_named(fs, files, [path for path in files if path.startswith("frontend/")], "Frontend files written."))

    qa_task = _task(session, build.id, "qa", "Write and run TaskFlow tests.", [backend_task.id, frontend_task.id])

    def initial_qa():
        fs.write("tests/test_taskflow.py", files["tests/test_taskflow.py"])
        return _test(session, build.id, fs, "initial")

    first = _run_task(session, build.id, qa_task, initial_qa)
    if first["status"] != "passed":
        emit(session, build.id, "qa", "failure", "Initial tests failed. A repair task was assigned.")
        repaired = False
        for attempt in range(1, MAX_REPAIR_ATTEMPTS + 1):
            repair_task = _task(session, build.id, "backend", f"Repair attempt {attempt}.", [qa_task.id])
            _run_task(session, build.id, repair_task, lambda: _repair(fs))
            retest = _task(session, build.id, "qa", f"Retest after repair {attempt}.", [repair_task.id])
            result = _run_task(session, build.id, retest, lambda: _test(session, build.id, fs, f"repair-{attempt}"))
            if result["status"] == "passed":
                repaired = True
                break
        if not repaired:
            raise RuntimeError("Repair attempts did not make the tests pass.")

    security_task = _task(session, build.id, "security", "Inspect generated files for security issues.", [qa_task.id])
    _run_task(session, build.id, security_task, lambda: _security(session, build.id, fs))

    devops_task = _task(session, build.id, "devops", "Write container and CI files.", [security_task.id])
    _run_task(session, build.id, devops_task, lambda: _write_named(fs, files, ["Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"], "DevOps files written."))

    review_task = _task(session, build.id, "reviewer", "Review the generated project.", [devops_task.id])
    review = _run_task(session, build.id, review_task, lambda: _review(fs, session, build.id))

    init_repo(fs.root)
    git_status(fs.root)
    _deliver(session, build, project, fs, review)
    build.status = "succeeded"
    build.summary = "TaskFlow was generated, tested, repaired, reviewed, and packaged."
    build.completed_at = utcnow()
    build.checkpoint = json.dumps({"stage": "delivered"})
    session.commit()
    emit(session, build.id, "orchestrator", "status", build.summary)


def _plan(fs: WorkspaceFS, objective: str, config: dict) -> dict:
    plan = {
        "objective": objective,
        "provider": "demonstration" if config["demonstration_mode"] else config["provider"],
        "requirements": [
            "Users can register and sign in.",
            "Users can create projects and tasks.",
            "Tasks have priority, assignee, due date, status, and comments.",
            "A dashboard reports task counts.",
        ],
        "assumptions": ["SQLite is sufficient for the demonstration.", "No payment flow is required."],
        "acceptance": ["Status updates persist.", "Analytics count completed tasks."],
        "tasks": [name for name, _ in AGENTS],
    }
    fs.write("docs/PLAN.json", json.dumps(plan, indent=2))
    fs.write("docs/REQUIREMENTS.md", "# Requirements\n\n" + "\n".join(f"- {item}" for item in plan["requirements"]) + "\n")
    return {"message": "Plan written to docs/PLAN.json.", "files": ["docs/PLAN.json", "docs/REQUIREMENTS.md"], "plan": plan}


def _write_named(fs: WorkspaceFS, files: dict[str, str], names: list[str], message: str) -> dict:
    written = [fs.write(name, files[name]) for name in names]
    return {"message": message, "files": written}


def _test(session, build_id: str, fs: WorkspaceFS, label: str) -> dict:
    result = run_pytest(fs.root)
    session.add(
        TestResult(
            id=new_id(),
            build_session_id=build_id,
            test_type=label,
            status=result["status"],
            output=result["output"],
            duration=result["duration"],
            passed=result["passed"],
            failed=result["failed"],
            skipped=result["skipped"],
        )
    )
    session.commit()
    emit(session, build_id, "qa", "test", f"{label}: {result['passed']} passed, {result['failed']} failed.")
    return {"message": f"Tests {result['status']}.", "status": result["status"], "files": []}


def _repair(fs: WorkspaceFS) -> dict:
    source = fs.read("backend/app/main.py")
    fixed = source.replace("task.status = task.status", "task.status = body.status")
    if fixed == source:
        raise RuntimeError("Expected status defect was not found.")
    fs.write("backend/app/main.py", fixed)
    return {"message": "Updated task status assignment.", "files": ["backend/app/main.py"]}


def _security(session, build_id: str, fs: WorkspaceFS) -> dict:
    findings = []
    sandbox = sandbox_status()
    if not sandbox["container_isolation"]:
        findings.append(("high", sandbox["limitation"], ""))
    for item in fs.list_files():
        text = fs.read(item["path"])
        if "api_key" in text.lower() or "BEGIN PRIVATE KEY" in text:
            findings.append(("critical", "Possible secret material in generated file.", item["path"]))
    if "demo-secret" in fs.read("backend/app/main.py"):
        findings.append(("medium", "TaskFlow falls back to a demo secret when TASKFLOW_SECRET is unset.", "backend/app/main.py"))
    for severity, description, path in findings:
        session.add(SecurityFinding(id=new_id(), build_session_id=build_id, severity=severity, description=description, affected_file=path))
    session.commit()
    report = "# Security report\n\n" + "\n".join(f"- {severity}: {description} ({path})" for severity, description, path in findings)
    fs.write("docs/SECURITY_REPORT.md", report + "\n")
    return {"message": f"Recorded {len(findings)} security findings.", "files": ["docs/SECURITY_REPORT.md"]}


def _review(fs: WorkspaceFS, session, build_id: str) -> dict:
    tests = session.query(TestResult).filter(TestResult.build_session_id == build_id).all()
    findings = session.query(SecurityFinding).filter(SecurityFinding.build_session_id == build_id).all()
    latest = tests[-1] if tests else None
    lines = [
        "# Review",
        "",
        f"Latest test status: {latest.status if latest else 'missing'}",
        f"Security findings: {len(findings)}",
        "Generated files: " + ", ".join(item["path"] for item in fs.list_files()),
    ]
    if latest is None or latest.status != "passed":
        lines.append("Review cannot approve the build because tests have not passed.")
    fs.write("docs/REVIEW.md", "\n".join(lines) + "\n")
    return {"message": "Review written.", "files": ["docs/REVIEW.md"], "approved": bool(latest and latest.status == "passed")}


def _deliver(session, build: BuildSession, project: Project, fs: WorkspaceFS, review: dict) -> None:
    fs.write("docs/TEST_REPORT.md", _test_report(session, build.id))
    fs.write("docs/BUILD_SUMMARY.md", f"# Build summary\n\n{project.name}\n\nReview approved: {review.get('approved')}\n")
    fs.write("docs/DEPLOYMENT_GUIDE.md", "# Deployment\n\nDocker files are included. This Ship-It host does not deploy the generated app.\n")
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = ARTIFACT_DIR / f"{build.id}-source.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in fs.list_files():
            archive.write(fs.root / item["path"], item["path"])
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    session.add(
        Artifact(
            id=new_id(),
            project_id=project.id,
            build_session_id=build.id,
            name="project-source.zip",
            file_path=str(zip_path),
            artifact_type="zip",
            checksum=digest,
        )
    )
    session.commit()


def _test_report(session, build_id: str) -> str:
    rows = session.query(TestResult).filter(TestResult.build_session_id == build_id).all()
    lines = ["# Test report", ""]
    for row in rows:
        lines.append(f"## {row.test_type}: {row.status}")
        lines.append(f"Passed {row.passed}, failed {row.failed}, duration {row.duration}s")
        lines.append("")
        lines.append("```")
        lines.append(row.output)
        lines.append("```")
    return "\n".join(lines) + "\n"
