from pathlib import Path

from app.sandbox.manager import run_in_sandbox


def run_command(command: list[str], cwd: Path) -> dict:
    return run_in_sandbox(command, cwd)
