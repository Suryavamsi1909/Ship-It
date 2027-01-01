import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

from app.sandbox.manager import child_env

_previews: dict[str, dict] = {}


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_preview(project_id: str, workspace: Path) -> dict:
    stop_preview(project_id)
    port = _free_port()
    log_path = workspace / "preview.log"
    log_file = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", str(port)],
        cwd=workspace,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        env=child_env(),
    )
    url = f"http://127.0.0.1:{port}"
    healthy = False
    error = ""
    for _ in range(30):
        if process.poll() is not None:
            error = log_path.read_text(encoding="utf-8")[-2000:]
            break
        try:
            response = httpx.get(url + "/health", timeout=0.5)
            if response.status_code == 200:
                healthy = True
                break
        except httpx.HTTPError:
            time.sleep(0.2)
    _previews[project_id] = {"process": process, "url": url, "log": log_file, "port": port}
    return {"url": url, "healthy": healthy, "error": error, "isolation": "restricted-process"}


def stop_preview(project_id: str) -> dict:
    current = _previews.pop(project_id, None)
    if not current:
        return {"stopped": False}
    current["process"].terminate()
    try:
        current["process"].wait(timeout=5)
    except subprocess.TimeoutExpired:
        current["process"].kill()
    current["log"].close()
    return {"stopped": True}


def preview_status(project_id: str) -> dict:
    current = _previews.get(project_id)
    if not current:
        return {"running": False}
    return {"running": current["process"].poll() is None, "url": current["url"]}
