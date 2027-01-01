"""Run generated checks in a child process with a cleaned environment."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SAFE_ENV = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "TEMP",
    "TMP",
    "PYTHONPATH",
    "PYTHONHOME",
    "HOME",
    "USERPROFILE",
    "APPDATA",
    "LOCALAPPDATA",
    "LANG",
)


def child_env() -> dict[str, str]:
    env = {key: os.environ[key] for key in SAFE_ENV if key in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["SHIPIT_NETWORK"] = "disabled"
    return env


def run_pytest(workspace: Path, timeout: int = 30) -> dict:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=child_env(),
    )
    return {
        "returncode": completed.returncode,
        "stdout": completed.stdout[-6000:],
        "stderr": completed.stderr[-2000:],
        "timeout_seconds": timeout,
        "network": "Child process environment does not include API keys or tokens. This machine has no container runtime, so isolation is a cleaned environment, a dedicated workspace, and a timeout.",
    }
