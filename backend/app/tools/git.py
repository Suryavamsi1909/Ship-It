from pathlib import Path

from app.tools.terminal import run_command


def init_repo(workspace: Path) -> dict:
    return run_command(["git", "init"], workspace)


def status(workspace: Path) -> dict:
    return run_command(["git", "status", "--short"], workspace)
