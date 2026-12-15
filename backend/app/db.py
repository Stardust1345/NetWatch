from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


def isoformat(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class TargetLimitReached(RuntimeError):
    """The configured maximum number of monitoring targets has been reached."""


class Database:
    def __init__(self, path: str) -> None:
        self.path = path

    def connect(self) -> sqlite3.Connection:
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS targets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL CHECK (kind IN ('http', 'dns')),
                    address TEXT NOT NULL,
                    record_type TEXT,
                    interval_seconds INTEGER NOT NULL,
                    timeout_seconds REAL NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    next_run_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS check_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    target_id INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
                    checked_at TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('up', 'down')),
                    duration_ms REAL NOT NULL,
                    details_json TEXT NOT NULL,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_results_target_time
                    ON check_results(target_id, checked_at DESC);
                CREATE INDEX IF NOT EXISTS idx_targets_due
                    ON targets(enabled, next_run_at);
                """
            )

    def add_target(self, data: dict[str, Any], max_targets: int) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            count = connection.execute("SELECT COUNT(*) FROM targets").fetchone()[0]
            if count >= max_targets:
                raise TargetLimitReached
            cursor = connection.execute(
                """INSERT INTO targets
                   (name, kind, address, record_type, interval_seconds, timeout_seconds,
                    enabled, created_at, next_run_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (
                    data["name"],
                    data["kind"],
                    data["address"],
                    data.get("record_type"),
                    data["interval_seconds"],
                    data["timeout_seconds"],
                    isoformat(now),
                    isoformat(now),
                ),
            )
            target_id = cursor.lastrowid
        target = self.get_target(target_id)
        if target is None:
            raise RuntimeError("Inserted target could not be read")
        target["latest_result"] = None
        return target

    def get_target(self, target_id: int) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM targets WHERE id = ?", (target_id,)).fetchone()
        return dict(row) if row else None

    def list_targets(self) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT t.*, r.id AS result_id, r.checked_at, r.status, r.duration_ms,
                          r.details_json, r.error
                   FROM targets AS t
                   LEFT JOIN check_results AS r
                     ON r.id = (SELECT MAX(id) FROM check_results WHERE target_id = t.id)
                   ORDER BY t.id"""
            ).fetchall()
        targets = []
        for row in rows:
            target = dict(row)
            result_id = target.pop("result_id")
            if result_id is not None:
                target["latest_result"] = self._result_from_row(target)
            else:
                target["latest_result"] = None
                for key in ("checked_at", "status", "duration_ms", "details_json", "error"):
                    target.pop(key, None)
            targets.append(target)
        return targets

    def _result_from_row(self, row: dict[str, Any]) -> dict[str, Any]:
        details_json = row.pop("details_json")
        return {
            "checked_at": row.pop("checked_at"),
            "status": row.pop("status"),
            "duration_ms": row.pop("duration_ms"),
            "details": json.loads(details_json),
            "error": row.pop("error"),
        }

    def count_targets(self) -> int:
        with self.connect() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM targets").fetchone()[0])

    def delete_target(self, target_id: int) -> bool:
        with self.connect() as connection:
            cursor = connection.execute("DELETE FROM targets WHERE id = ?", (target_id,))
        return cursor.rowcount > 0

    def history(self, target_id: int, limit: int) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT checked_at, status, duration_ms, details_json, error
                   FROM check_results WHERE target_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (target_id, limit),
            ).fetchall()
        return [
            {
                "checked_at": row["checked_at"],
                "status": row["status"],
                "duration_ms": row["duration_ms"],
                "details": json.loads(row["details_json"]),
                "error": row["error"],
            }
            for row in rows
        ]

    def due_targets(self, limit: int = 100) -> list[dict[str, Any]]:
        now = utc_now()
        now_text = isoformat(now)
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT * FROM targets
                   WHERE enabled = 1 AND next_run_at <= ?
                   ORDER BY next_run_at, id LIMIT ?""",
                (now_text, limit),
            ).fetchall()
            targets = [dict(row) for row in rows]
            for target in targets:
                next_run = now + timedelta(seconds=target["interval_seconds"])
                connection.execute(
                    "UPDATE targets SET next_run_at = ? WHERE id = ?",
                    (isoformat(next_run), target["id"]),
                )
        return targets

    def save_result(
        self,
        target_id: int,
        checked_at: str,
        status: str,
        duration_ms: float,
        details: dict[str, Any],
        error: str | None,
    ) -> None:
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO check_results
                   (target_id, checked_at, status, duration_ms, details_json, error)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    target_id,
                    checked_at,
                    status,
                    round(duration_ms, 2),
                    json.dumps(details, separators=(",", ":")),
                    error,
                ),
            )

    def prune_results(self, retention_days: int, max_results: int = 500_000) -> None:
        cutoff = isoformat(utc_now() - timedelta(days=retention_days))
        with self.connect() as connection:
            connection.execute("DELETE FROM check_results WHERE checked_at < ?", (cutoff,))
            connection.execute(
                """DELETE FROM check_results
                   WHERE id NOT IN (
                     SELECT id FROM check_results ORDER BY id DESC LIMIT ?
                   )""",
                (max_results,),
            )

    def ping(self) -> None:
        with self.connect() as connection:
            connection.execute("SELECT 1").fetchone()
