import time
import zipfile
from io import BytesIO

from fastapi.testclient import TestClient

from app.database.session import init_db
from app.main import app
from app.tools.filesystem import WorkspaceFS

init_db()
client = TestClient(app)


def wait_build(build_id: str) -> dict:
    deadline = time.time() + 40
    while time.time() < deadline:
        payload = client.get(f"/api/v1/builds/{build_id}").json()
        if payload["status"] in {"succeeded", "failed", "blocked", "cancelled"}:
            return payload
        time.sleep(0.2)
    raise AssertionError("build did not finish")


def test_health_and_provider_demo_mode():
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["ok"] is True
    provider = client.get("/api/v1/providers").json()
    assert provider["demonstration_mode"] is True
    tested = client.post("/api/v1/providers/test").json()
    assert tested["ok"] is False


def test_project_persists_and_taskflow_build_repairs():
    created = client.post(
        "/api/v1/projects",
        json={"name": "TaskFlow", "description": "Build TaskFlow, a project management app with tasks and comments."},
    )
    assert created.status_code == 200
    project_id = created.json()["id"]
    listed = client.get("/api/v1/projects").json()
    assert any(item["id"] == project_id for item in listed)
    started = client.post(f"/api/v1/projects/{project_id}/build", json={})
    build = wait_build(started.json()["id"])
    assert build["status"] == "succeeded", build
    assert any(item["status"] == "failed" for item in build["tests"])
    assert any(item["status"] == "passed" for item in build["tests"])
    files = client.get(f"/api/v1/projects/{project_id}/files").json()["files"]
    assert any(item["path"] == "backend/app/main.py" for item in files)
    source = client.get(f"/api/v1/projects/{project_id}/files/backend/app/main.py").json()["content"]
    assert "task.status = body.status" in source
    artifacts = client.get(f"/api/v1/projects/{project_id}/artifacts").json()
    download = client.get(f"/api/v1/artifacts/{artifacts[0]['id']}/download")
    archive = zipfile.ZipFile(BytesIO(download.content))
    assert "backend/app/main.py" in archive.namelist()


def test_workspace_escape_is_blocked(tmp_path):
    fs = WorkspaceFS(tmp_path)
    try:
        fs.read("../secret.txt")
        raised = False
    except PermissionError:
        raised = True
    assert raised


def test_unsupported_requirement_is_blocked():
    created = client.post(
        "/api/v1/projects",
        json={"name": "Chess", "description": "Build a chess engine with a tournament clock."},
    )
    started = client.post(f"/api/v1/projects/{created.json()['id']}/build", json={})
    build = wait_build(started.json()["id"])
    assert build["status"] == "blocked"


def test_github_publish_requires_approval():
    denied = client.post("/api/v1/approvals", json={"action": "github_publish", "approved": False})
    assert denied.status_code == 403
