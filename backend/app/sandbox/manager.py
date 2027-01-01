"""Execution boundary for generated projects.

Docker is used when the daemon is available. This machine currently has no
Docker runtime, so the fallback is a restricted child process. That fallback
is not container isolation and is reported as such.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from app.config import COMMAND_TIMEOUT_SECONDS

BLOCKED = ("rm -rf /", "format ", "shutdown", "reg delete", "del /s", ":(){")
SAFE_ENV = (
    "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP",
    "PYTHONPATH", "PYTHONHOME", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "LANG",
)


def docker_available() -> bool:
    return shutil.which("docker") is not None


def child_env() -> dict[str, str]:
    env = {key: os.environ[key] for key in SAFE_ENV if key in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["SHIPIT_NETWORK"] = "restricted"
    return env


def validate_command(command: list[str]) -> None:
    joined = " ".join(command).lower()
    if any(token in joined for token in BLOCKED):
        raise PermissionError("Command blocked by the execution policy.")
    allowed = {sys.executable.lower(), "python", "python.exe", "git", "git.exe"}
    head = Path(command[0]).name.lower()
    if command[0].lower() not in allowed and head not in {"python", "python.exe", "git", "git.exe", "pytest"}:
        raise PermissionError(f"Command is not on the allowlist: {command[0]}")


def run_in_sandbox(command: list[str], cwd: Path, timeout: int = COMMAND_TIMEOUT_SECONDS) -> dict:
    validate_command(command)
    mode = "docker" if docker_available() else "restricted-process"
    if mode == "docker":
        docker_cmd = [
            "docker", "run", "--rm", "--network", "none", "--memory", "512m", "--cpus", "1",
            "-v", f"{cwd}:/workspace", "-w", "/workspace", "python:3.12-slim", *command,
        ]
        completed = subprocess.run(docker_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    else:
        completed = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=child_env(),
        )
    return {
        "mode": mode,
        "container_isolation": mode == "docker",
        "returncode": completed.returncode,
        "stdout": completed.stdout[-8000:],
        "stderr": completed.stderr[-4000:],
        "command": command,
    }


def sandbox_status() -> dict:
    available = docker_available()
    return {
        "docker_available": available,
        "mode": "docker" if available else "restricted-process",
        "container_isolation": available,
        "limitation": None if available else "Docker is not installed. Generated commands run in a restricted child process with a cleaned environment, workspace cwd, allowlist, and timeout. This is not container isolation.",
    }
