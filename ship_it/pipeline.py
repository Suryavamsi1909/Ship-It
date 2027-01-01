"""Coordinate a Ship-It build and record each real stage."""

from __future__ import annotations

import difflib
import threading
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from ship_it.isolate import run_pytest
from ship_it.store import Store
from ship_it import taskflow

PROVIDER = "deterministic-taskflow"


class BuildService:
    def __init__(self, store: Store | None = None):
        self.store = store or Store()

    def start(self, requirement: str) -> dict:
        requirement = requirement.strip()
        if len(requirement) < 8:
            raise ValueError("Enter a software requirement of at least 8 characters.")
        build_id = uuid.uuid4().hex[:10]
        build = self.store.create(build_id, requirement, PROVIDER)
        thread = threading.Thread(target=self._run, args=(build_id,), daemon=True)
        thread.start()
        return build

    def get(self, build_id: str) -> dict | None:
        build = self.store.get(build_id)
        if build is None:
            return None
        build["files"] = self.list_files(build_id)
        build["diff"] = self.diff(build_id)
        return build

    def list_builds(self) -> list[dict]:
        return self.store.list_builds()

    def list_files(self, build_id: str) -> list[dict]:
        workspace = self.store.workspace(build_id)
        files = []
        if not workspace.exists():
            return files
        for path in sorted(workspace.rglob("*")):
            if path.is_file() and ".pytest_cache" not in path.parts and "__pycache__" not in path.parts:
                files.append(
                    {
                        "path": path.relative_to(workspace).as_posix(),
                        "bytes": path.stat().st_size,
                    }
                )
        return files

    def read_file(self, build_id: str, relative: str) -> str:
        workspace = self.store.workspace(build_id).resolve()
        target = (workspace / relative).resolve()
        if workspace not in target.parents and target != workspace:
            raise ValueError("File is outside the build workspace.")
        if not target.is_file():
            raise FileNotFoundError(relative)
        return target.read_text(encoding="utf-8")

    def diff(self, build_id: str) -> str:
        draft = self.store.data_dir / "builds" / build_id / "draft-app.py"
        current = self.store.workspace(build_id) / "taskflow" / "app.py"
        if not draft.exists() or not current.exists():
            return ""
        return "\n".join(
            difflib.unified_diff(
                draft.read_text(encoding="utf-8").splitlines(),
                current.read_text(encoding="utf-8").splitlines(),
                fromfile="draft/taskflow/app.py",
                tofile="workspace/taskflow/app.py",
                lineterm="",
            )
        )

    def export_zip(self, build_id: str) -> bytes:
        build = self.store.get(build_id)
        if build is None:
            raise FileNotFoundError(build_id)
        if build["status"] != "passed":
            raise ValueError("ZIP export is available after the checks pass.")
        workspace = self.store.workspace(build_id)
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in workspace.rglob("*"):
                if path.is_file() and ".pytest_cache" not in path.parts and "__pycache__" not in path.parts:
                    archive.write(path, path.relative_to(workspace).as_posix())
        return buffer.getvalue()

    def _run(self, build_id: str) -> None:
        build = self.store.get(build_id)
        workspace = self.store.workspace(build_id)
        try:
            self.store.update(build_id, status="running")
            self.store.add_event(build_id, "plan", "Checking whether the deterministic provider can build this requirement.")
            if not taskflow.looks_like_taskflow(build["requirement"]):
                message = (
                    "No model API is configured. The deterministic provider can build the TaskFlow example only. "
                    "Mention TaskFlow or a task list, or configure a model provider later."
                )
                self.store.update(build_id, status="blocked", error=message, summary=message)
                self.store.add_event(build_id, "blocked", message)
                return

            taskflow.write_plan(workspace)
            self.store.add_event(build_id, "plan", "Wrote PLAN.json for TaskFlow: create, list, and complete tasks.")

            self.store.add_event(build_id, "code", "Writing the first TaskFlow draft into the isolated workspace.")
            taskflow.write_first_draft(workspace)
            draft_dir = self.store.data_dir / "builds" / build_id
            draft_dir.mkdir(parents=True, exist_ok=True)
            (draft_dir / "draft-app.py").write_text(
                (workspace / "taskflow" / "app.py").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            self.store.add_event(build_id, "code", "First draft is on disk. Completing a task does not yet change its status.")

            self.store.add_event(build_id, "test", "Running pytest in the workspace.")
            first = run_pytest(workspace)
            self.store.update(build_id, test_output=first["stdout"] + first["stderr"])
            if first["returncode"] == 0:
                self.store.add_event(build_id, "test", "Checks passed on the first draft.")
            else:
                self.store.add_event(build_id, "test", "Checks failed on the first draft.")
                self.store.add_event(build_id, "debug", "Applying the bounded fix: complete_task now stores status done.")
                taskflow.apply_fix(workspace)
                self.store.add_event(build_id, "test", "Re-running pytest after the fix.")
                second = run_pytest(workspace)
                combined = (
                    "First draft\n"
                    + first["stdout"]
                    + first["stderr"]
                    + "\nAfter fix\n"
                    + second["stdout"]
                    + second["stderr"]
                )
                self.store.update(build_id, test_output=combined)
                if second["returncode"] != 0:
                    self.store.update(
                        build_id,
                        status="failed",
                        error="Checks still failed after the bounded fix.",
                        summary="TaskFlow did not pass its tests.",
                    )
                    self.store.add_event(build_id, "failed", "Checks still failed after the bounded fix.")
                    return
                self.store.add_event(build_id, "debug", "The fix passed the TaskFlow checks.")

            review = (
                "TaskFlow was generated in an isolated workspace, tested with pytest, "
                "and is ready to download. No external service was called."
            )
            (workspace / "REVIEW.md").write_text(review + "\n", encoding="utf-8")
            self.store.update(build_id, status="passed", summary=review, error=None)
            self.store.add_event(build_id, "review", review)
        except Exception as exc:  # noqa: BLE001 - record the failure for the workspace UI
            self.store.update(build_id, status="failed", error=str(exc), summary="The build stopped with an error.")
            self.store.add_event(build_id, "failed", str(exc))
