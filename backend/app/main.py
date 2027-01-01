import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.config import WORKSPACE_DIR
from app.database.models import AgentEvent, AgentTask, Artifact, BuildSession, Project, SecurityFinding, TestResult, utcnow
from app.database.session import SessionLocal, init_db
from app.orchestration.runtime import control_for, new_id, start_build
from app.preview import preview_status, start_preview, stop_preview
from app.providers.registry import public_config, save_config, test_connection
from app.sandbox.manager import sandbox_status
from app.tools.filesystem import WorkspaceFS

app = FastAPI(title="Ship-It", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProjectBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=8, max_length=4000)
    project_type: str = "fullstack"
    technology_stack: dict = {}


class BuildBody(BaseModel):
    objective: str | None = None
    auto_execute: bool = True


class ProviderBody(BaseModel):
    provider: str
    model: str = ""
    api_key: str | None = None


class ApprovalBody(BaseModel):
    action: str
    approved: bool


@app.on_event("startup")
def startup() -> None:
    init_db()
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/health")
@app.get("/api/v1/health")
def health():
    return {"ok": True, "service": "ship-it", "sandbox": sandbox_status(), "provider": public_config()}


@app.post("/api/v1/projects")
def create_project(body: ProjectBody):
    project_id = new_id()
    workspace = WORKSPACE_DIR / project_id
    workspace.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as session:
        project = Project(
            id=project_id,
            user_id="local-operator",
            name=body.name,
            description=body.description,
            project_type=body.project_type,
            technology_stack=json.dumps(body.technology_stack),
            workspace_path=str(workspace),
        )
        session.add(project)
        session.commit()
        return project_payload(project)


@app.get("/api/v1/projects")
def list_projects():
    with SessionLocal() as session:
        rows = session.query(Project).order_by(Project.created_at.desc()).all()
        return [project_payload(row) for row in rows]


@app.get("/api/v1/projects/{project_id}")
def get_project(project_id: str):
    with SessionLocal() as session:
        project = session.get(Project, project_id)
        if project is None:
            raise HTTPException(404, "Project not found")
        builds = session.query(BuildSession).filter(BuildSession.project_id == project_id).all()
        payload = project_payload(project)
        payload["builds"] = [build_payload(row) for row in builds]
        return payload


@app.delete("/api/v1/projects/{project_id}")
def delete_project(project_id: str):
    with SessionLocal() as session:
        project = session.get(Project, project_id)
        if project is None:
            raise HTTPException(404, "Project not found")
        session.delete(project)
        session.commit()
    return {"deleted": True}


@app.post("/api/v1/projects/{project_id}/build")
def create_build(project_id: str, body: BuildBody):
    with SessionLocal() as session:
        project = session.get(Project, project_id)
        if project is None:
            raise HTTPException(404, "Project not found")
        build = BuildSession(
            id=new_id(),
            project_id=project_id,
            objective=body.objective or project.description,
            status="queued",
            configuration=json.dumps({"auto_execute": body.auto_execute, "provider": public_config()}),
        )
        session.add(build)
        project.status = "building"
        project.updated_at = utcnow()
        session.commit()
        build_id = build.id
    if body.auto_execute:
        start_build(build_id)
    return {"id": build_id, "status": "queued"}


@app.get("/api/v1/builds")
def list_builds():
    with SessionLocal() as session:
        rows = session.query(BuildSession).order_by(BuildSession.started_at.desc()).all()
        return [build_payload(row) for row in rows]


@app.get("/api/v1/builds/{build_id}")
def get_build(build_id: str):
    with SessionLocal() as session:
        build = session.get(BuildSession, build_id)
        if build is None:
            raise HTTPException(404, "Build not found")
        payload = build_payload(build)
        payload["tasks"] = [task_payload(row) for row in session.query(AgentTask).filter(AgentTask.build_session_id == build_id).all()]
        payload["events"] = [event_payload(row) for row in session.query(AgentEvent).filter(AgentEvent.build_session_id == build_id).all()]
        payload["tests"] = [test_payload(row) for row in session.query(TestResult).filter(TestResult.build_session_id == build_id).all()]
        payload["findings"] = [finding_payload(row) for row in session.query(SecurityFinding).filter(SecurityFinding.build_session_id == build_id).all()]
        project = session.get(Project, build.project_id)
        payload["files"] = WorkspaceFS(Path(project.workspace_path)).list_files()
        payload["preview"] = preview_status(project.id)
        return payload


@app.post("/api/v1/builds/{build_id}/pause")
def pause_build(build_id: str):
    control_for(build_id)["pause"] = True
    _set_status(build_id, "paused")
    return {"id": build_id, "status": "paused"}


@app.post("/api/v1/builds/{build_id}/resume")
def resume_build(build_id: str):
    control_for(build_id)["pause"] = False
    _set_status(build_id, "running")
    return {"id": build_id, "status": "running"}


@app.post("/api/v1/builds/{build_id}/cancel")
def cancel_build(build_id: str):
    control = control_for(build_id)
    control["cancel"] = True
    control["pause"] = False
    _set_status(build_id, "cancelled")
    return {"id": build_id, "status": "cancelled"}


@app.get("/api/v1/builds/{build_id}/events")
def build_events(build_id: str):
    def stream():
        last = 0
        while True:
            with SessionLocal() as session:
                rows = session.query(AgentEvent).filter(AgentEvent.build_session_id == build_id, AgentEvent.id > last).all()
                build = session.get(BuildSession, build_id)
            for row in rows:
                last = row.id
                yield f"data: {json.dumps(event_payload(row))}\n\n"
            if build and build.status in {"succeeded", "failed", "blocked", "cancelled"} and not rows:
                break
            import time
            time.sleep(0.4)
    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/v1/projects/{project_id}/files")
def project_files(project_id: str):
    project = _project(project_id)
    return {"files": WorkspaceFS(Path(project.workspace_path)).list_files()}


@app.get("/api/v1/projects/{project_id}/files/{file_path:path}")
def project_file(project_id: str, file_path: str):
    project = _project(project_id)
    try:
        return {"path": file_path, "content": WorkspaceFS(Path(project.workspace_path)).read(file_path)}
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(404, "File not found") from exc


@app.get("/api/v1/projects/{project_id}/artifacts")
def project_artifacts(project_id: str):
    with SessionLocal() as session:
        rows = session.query(Artifact).filter(Artifact.project_id == project_id).all()
        return [artifact_payload(row) for row in rows]


@app.get("/api/v1/artifacts/{artifact_id}/download")
def download_artifact(artifact_id: str):
    with SessionLocal() as session:
        artifact = session.get(Artifact, artifact_id)
        if artifact is None:
            raise HTTPException(404, "Artifact not found")
        return FileResponse(artifact.file_path, filename=artifact.name)


@app.post("/api/v1/projects/{project_id}/preview/start")
def preview_start(project_id: str):
    project = _project(project_id)
    return start_preview(project_id, Path(project.workspace_path))


@app.post("/api/v1/projects/{project_id}/preview/stop")
def preview_stop(project_id: str):
    return stop_preview(project_id)


@app.get("/api/v1/providers")
def providers():
    return public_config()


@app.post("/api/v1/providers/configure")
def configure_provider(body: ProviderBody):
    return save_config(body.provider, body.model, body.api_key)


@app.post("/api/v1/providers/test")
def provider_test():
    return test_connection()


@app.post("/api/v1/approvals")
def request_approval(body: ApprovalBody):
    if body.action in {"github_publish", "production_deploy"} and not body.approved:
        raise HTTPException(403, "Explicit approval is required before this external action.")
    if body.action in {"github_publish", "production_deploy"}:
        raise HTTPException(409, "Approval was recorded, but publishing and deployment are not configured on this host.")
    return {"ok": True}


def _project(project_id: str) -> Project:
    with SessionLocal() as session:
        project = session.get(Project, project_id)
        if project is None:
            raise HTTPException(404, "Project not found")
        session.expunge(project)
        return project


def _set_status(build_id: str, status: str) -> None:
    with SessionLocal() as session:
        build = session.get(BuildSession, build_id)
        if build is None:
            raise HTTPException(404, "Build not found")
        if build.status not in {"succeeded", "failed", "blocked"}:
            build.status = status
            session.commit()


def project_payload(project: Project) -> dict:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "project_type": project.project_type,
        "status": project.status,
        "workspace_path": project.workspace_path,
        "created_at": project.created_at.isoformat(),
    }


def build_payload(build: BuildSession) -> dict:
    return {
        "id": build.id,
        "project_id": build.project_id,
        "objective": build.objective,
        "status": build.status,
        "summary": build.summary,
        "started_at": build.started_at.isoformat(),
        "completed_at": build.completed_at.isoformat() if build.completed_at else None,
    }


def task_payload(task: AgentTask) -> dict:
    return {
        "id": task.id,
        "agent_name": task.agent_name,
        "task_description": task.task_description,
        "status": task.status,
        "dependencies": json.loads(task.dependencies or "[]"),
        "result": task.result,
    }


def event_payload(event: AgentEvent) -> dict:
    return {
        "id": event.id,
        "agent_name": event.agent_name,
        "event_type": event.event_type,
        "message": event.message,
        "timestamp": event.timestamp.isoformat(),
    }


def test_payload(row: TestResult) -> dict:
    return {
        "id": row.id,
        "test_type": row.test_type,
        "status": row.status,
        "output": row.output,
        "duration": row.duration,
        "passed": row.passed,
        "failed": row.failed,
        "skipped": row.skipped,
    }


def finding_payload(row: SecurityFinding) -> dict:
    return {
        "id": row.id,
        "severity": row.severity,
        "description": row.description,
        "affected_file": row.affected_file,
        "remediation_status": row.remediation_status,
    }


def artifact_payload(row: Artifact) -> dict:
    return {"id": row.id, "name": row.name, "artifact_type": row.artifact_type, "checksum": row.checksum}
