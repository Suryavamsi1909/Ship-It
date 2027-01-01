import time
import zipfile
from io import BytesIO

from fastapi.testclient import TestClient

from server import app, service


def wait_for(build_id: str, timeout: float = 20) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        build = service.get(build_id)
        if build and build["status"] in {"passed", "failed", "blocked"}:
            return build
        time.sleep(0.1)
    raise AssertionError("build did not finish")


def test_taskflow_build_debugs_and_exports():
    client = TestClient(app)
    started = client.post(
        "/api/builds",
        json={"requirement": "Build TaskFlow, a task list with add and complete."},
    )
    assert started.status_code == 200
    build = wait_for(started.json()["id"])
    assert build["status"] == "passed"
    assert "complete_task" in build["diff"]
    assert "passed" in build["test_output"]
    paths = {item["path"] for item in build["files"]}
    assert "taskflow/app.py" in paths
    exported = client.get(f"/api/builds/{build['id']}/export.zip")
    assert exported.status_code == 200
    archive = zipfile.ZipFile(BytesIO(exported.content))
    assert "taskflow/app.py" in archive.namelist()
    source = client.get(f"/api/builds/{build['id']}/files/taskflow/app.py")
    assert "store.complete" in source.json()["content"]


def test_unknown_requirement_is_blocked():
    client = TestClient(app)
    started = client.post(
        "/api/builds",
        json={"requirement": "Build a chess engine with a tournament clock."},
    )
    build = wait_for(started.json()["id"])
    assert build["status"] == "blocked"
    assert "TaskFlow" in build["error"]
    exported = client.get(f"/api/builds/{build['id']}/export.zip")
    assert exported.status_code == 409


def test_home_page():
    client = TestClient(app)
    home = client.get("/")
    assert home.status_code == 200
    assert "Ship-It" in home.text
