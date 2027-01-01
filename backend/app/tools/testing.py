import re
import sys
import time
from pathlib import Path

from app.tools.terminal import run_command


def run_pytest(workspace: Path) -> dict:
    started = time.perf_counter()
    result = run_command([sys.executable, "-m", "pytest", "-q"], workspace)
    duration = time.perf_counter() - started
    output = (result["stdout"] or "") + (result["stderr"] or "")
    passed = _count(output, r"(\d+) passed")
    failed = _count(output, r"(\d+) failed")
    skipped = _count(output, r"(\d+) skipped")
    status = "passed" if result["returncode"] == 0 else "failed"
    return {
        **result,
        "status": status,
        "duration": round(duration, 3),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "output": output,
    }


def _count(output: str, pattern: str) -> int:
    match = re.search(pattern, output)
    return int(match.group(1)) if match else 0
