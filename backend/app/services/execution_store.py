from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.settings import get_settings


class ExecutionStore:
    """SQLite-backed execution persistence for resumable graph runs.

    Why we need persistence for insurance review workflow:
    - real document parsing can be long-running and occasionally fail.
    - cases can require human review before continuing downstream nodes.
    - users often add missing materials and resume same execution context.
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS executions (
                    execution_id TEXT PRIMARY KEY,
                    thread_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, *, execution_id: str, thread_id: str, case_id: str, mode: str, status: str, state: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        state_text = json.dumps(state, ensure_ascii=False, default=str)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO executions (execution_id, thread_id, case_id, mode, status, state_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(execution_id) DO UPDATE SET
                    thread_id=excluded.thread_id,
                    case_id=excluded.case_id,
                    mode=excluded.mode,
                    status=excluded.status,
                    state_json=excluded.state_json,
                    updated_at=excluded.updated_at
                """,
                (execution_id, thread_id, case_id, mode, status, state_text, now, now),
            )
            conn.commit()

    def get(self, execution_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT execution_id, thread_id, case_id, mode, status, state_json, created_at, updated_at FROM executions WHERE execution_id=?",
                (execution_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "execution_id": row[0],
            "thread_id": row[1],
            "case_id": row[2],
            "mode": row[3],
            "status": row[4],
            "state": json.loads(row[5]),
            "created_at": row[6],
            "updated_at": row[7],
        }

    def list_recent(self, *, limit: int = 20) -> list[dict[str, Any]]:
        """List recent execution snapshots by updated time descending."""

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT execution_id, thread_id, case_id, mode, status, state_json, created_at, updated_at
                FROM executions
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        items: list[dict[str, Any]] = []
        for row in rows:
            items.append(
                {
                    "execution_id": row[0],
                    "thread_id": row[1],
                    "case_id": row[2],
                    "mode": row[3],
                    "status": row[4],
                    "state": json.loads(row[5]),
                    "created_at": row[6],
                    "updated_at": row[7],
                }
            )
        return items


execution_store = ExecutionStore(db_path=get_settings().persistence_db_path)
