"""Persist Ship-It builds, events, and workspace paths."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = Path(data_dir or DATA)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "shipit.sqlite"
        self._lock = threading.Lock()
        self._init()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def _init(self) -> None:
        with self._lock, self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS builds (
                    id TEXT PRIMARY KEY,
                    requirement TEXT NOT NULL,
                    status TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    summary TEXT,
                    test_output TEXT,
                    error TEXT
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    build_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def workspace(self, build_id: str) -> Path:
        path = self.data_dir / "builds" / build_id / "workspace"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def create(self, build_id: str, requirement: str, provider: str) -> dict:
        now = utc_now()
        with self._lock, self.connect() as connection:
            connection.execute(
                """
                INSERT INTO builds (id, requirement, status, provider, created_at, updated_at)
                VALUES (?, ?, 'queued', ?, ?, ?)
                """,
                (build_id, requirement, provider, now, now),
            )
        self.add_event(build_id, "queued", "Build accepted and waiting to start.")
        return self.get(build_id)

    def add_event(self, build_id: str, stage: str, message: str) -> None:
        with self._lock, self.connect() as connection:
            connection.execute(
                "INSERT INTO events (build_id, stage, message, created_at) VALUES (?, ?, ?, ?)",
                (build_id, stage, message, utc_now()),
            )
            connection.execute(
                "UPDATE builds SET updated_at = ? WHERE id = ?",
                (utc_now(), build_id),
            )

    def update(self, build_id: str, **fields: str | None) -> None:
        if not fields:
            return
        assignments = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values()) + [utc_now(), build_id]
        with self._lock, self.connect() as connection:
            connection.execute(
                f"UPDATE builds SET {assignments}, updated_at = ? WHERE id = ?",
                values,
            )

    def get(self, build_id: str) -> dict | None:
        with self._lock, self.connect() as connection:
            row = connection.execute("SELECT * FROM builds WHERE id = ?", (build_id,)).fetchone()
            if row is None:
                return None
            events = connection.execute(
                "SELECT stage, message, created_at FROM events WHERE build_id = ? ORDER BY id",
                (build_id,),
            ).fetchall()
        build = dict(row)
        build["events"] = [dict(event) for event in events]
        return build

    def list_builds(self) -> list[dict]:
        with self._lock, self.connect() as connection:
            rows = connection.execute(
                "SELECT id, requirement, status, provider, created_at, updated_at, summary FROM builds ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]
