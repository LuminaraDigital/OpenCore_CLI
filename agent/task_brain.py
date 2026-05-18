"""OpenCore Task Brain — unified background task tracking (OpenClaw-inspired).

Tracks cron jobs, subagents, background terminals, and ACP sessions in a
single SQLite database under the active Hermes/OpenCore home directory.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS opencore_tasks (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT,
    last_heartbeat TEXT,
    result TEXT,
    error TEXT,
    cost_usd REAL DEFAULT 0.0,
    agent_name TEXT DEFAULT 'opencore'
);
CREATE INDEX IF NOT EXISTS idx_opencore_tasks_status ON opencore_tasks(status);
CREATE INDEX IF NOT EXISTS idx_opencore_tasks_type ON opencore_tasks(type);
CREATE INDEX IF NOT EXISTS idx_opencore_tasks_heartbeat ON opencore_tasks(last_heartbeat);
"""

_VALID_TYPES = frozenset({"cron", "subagent", "background", "acp"})
_VALID_STATUSES = frozenset({"pending", "running", "completed", "failed", "cancelled"})

_INSTANCE_LOCK = threading.Lock()
_INSTANCE: Optional["TaskBrain"] = None
_MONITOR: Optional["HeartbeatMonitor"] = None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def default_db_path() -> Path:
    """Return the Task Brain database path (separate from state.db)."""
    return get_hermes_home() / "opencore_tasks.db"


class TaskBrain:
    """SQLite-backed registry for background work across OpenCore."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30)
        conn.row_factory = sqlite3.Row
        try:
            from hermes_state import apply_wal_with_fallback

            apply_wal_with_fallback(conn, db_label="opencore_tasks.db")
        except Exception:
            conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.executescript(SCHEMA_SQL)
                conn.commit()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        data = dict(row)
        raw = data.get("result")
        if raw:
            try:
                data["result"] = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                pass
        return data

    def register_task(
        self,
        task_type: str,
        name: str,
        *,
        agent_name: str = "opencore",
    ) -> str:
        task_type = str(task_type).strip().lower()
        if task_type not in _VALID_TYPES:
            raise ValueError(f"Invalid task type {task_type!r}")
        name = str(name).strip() or task_type
        task_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO opencore_tasks (
                        id, type, name, status, created_at, agent_name
                    ) VALUES (?, ?, ?, 'pending', ?, ?)
                    """,
                    (task_id, task_type, name, now, agent_name),
                )
                conn.commit()
        return task_id

    def start_task(self, task_id: str) -> None:
        now = _utc_now_iso()
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE opencore_tasks
                    SET status = 'running',
                        started_at = ?,
                        last_heartbeat = ?,
                        error = NULL
                    WHERE id = ?
                    """,
                    (now, now, task_id),
                )
                conn.commit()

    def heartbeat(self, task_id: str) -> None:
        now = _utc_now_iso()
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE opencore_tasks
                    SET last_heartbeat = ?
                    WHERE id = ? AND status = 'running'
                    """,
                    (now, task_id),
                )
                conn.commit()

    def complete_task(
        self,
        task_id: str,
        result: Any = None,
        cost_usd: float = 0.0,
    ) -> None:
        now = _utc_now_iso()
        payload = json.dumps(result, default=str) if result is not None else None
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE opencore_tasks
                    SET status = 'completed',
                        completed_at = ?,
                        last_heartbeat = ?,
                        result = ?,
                        error = NULL,
                        cost_usd = ?
                    WHERE id = ?
                    """,
                    (now, now, payload, float(cost_usd or 0.0), task_id),
                )
                conn.commit()

    def fail_task(self, task_id: str, error: str) -> None:
        now = _utc_now_iso()
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE opencore_tasks
                    SET status = 'failed',
                        completed_at = ?,
                        last_heartbeat = ?,
                        error = ?
                    WHERE id = ?
                    """,
                    (now, now, str(error), task_id),
                )
                conn.commit()

    def cancel_task(self, task_id: str) -> bool:
        """Mark a pending or running task cancelled. Returns False if not found."""
        now = _utc_now_iso()
        with self._lock:
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    UPDATE opencore_tasks
                    SET status = 'cancelled',
                        completed_at = ?,
                        last_heartbeat = ?
                    WHERE id = ? AND status IN ('pending', 'running')
                    """,
                    (now, now, task_id),
                )
                conn.commit()
                return cur.rowcount > 0

    def update_task_agent_name(self, task_id: str, agent_name: str) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE opencore_tasks SET agent_name = ? WHERE id = ?",
                    (str(agent_name), task_id),
                )
                conn.commit()

    def sum_cost_for_agent(
        self,
        agent_name: str,
        *,
        since_iso: Optional[str] = None,
    ) -> float:
        """Sum ``cost_usd`` for tasks attributed to ``agent_name`` since a timestamp."""
        clauses = ["agent_name = ?"]
        params: List[Any] = [agent_name]
        if since_iso:
            clauses.append("created_at >= ?")
            params.append(since_iso)
        sql = (
            f"SELECT COALESCE(SUM(cost_usd), 0) FROM opencore_tasks "
            f"WHERE {' AND '.join(clauses)}"
        )
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(sql, params).fetchone()
        return float(row[0] if row else 0.0)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM opencore_tasks WHERE id = ?",
                    (task_id,),
                ).fetchone()
        return self._row_to_dict(row) if row else None

    def list_tasks(
        self,
        status: Optional[str] = None,
        task_type: Optional[str] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        clauses: List[str] = []
        params: List[Any] = []
        if status:
            clauses.append("status = ?")
            params.append(str(status).strip().lower())
        if task_type:
            clauses.append("type = ?")
            params.append(str(task_type).strip().lower())
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            f"SELECT * FROM opencore_tasks {where} "
            f"ORDER BY created_at DESC LIMIT ?"
        )
        params.append(limit)
        with self._lock:
            with self._connect() as conn:
                rows = conn.execute(sql, params).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_stalled_tasks(self, timeout_seconds: int = 120) -> List[Dict[str, Any]]:
        """Tasks stuck in ``running`` with a stale (or missing) heartbeat."""
        cutoff = datetime.now(timezone.utc).timestamp() - max(1, int(timeout_seconds))
        cutoff_iso = (
            datetime.fromtimestamp(cutoff, tz=timezone.utc)
            .replace(microsecond=0)
            .isoformat()
        )
        with self._lock:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT * FROM opencore_tasks
                    WHERE status = 'running'
                      AND (
                        (last_heartbeat IS NOT NULL AND last_heartbeat < ?)
                        OR (
                            (last_heartbeat IS NULL OR last_heartbeat = '')
                            AND started_at IS NOT NULL
                            AND started_at < ?
                        )
                        OR (
                            (last_heartbeat IS NULL OR last_heartbeat = '')
                            AND (started_at IS NULL OR started_at = '')
                            AND created_at < ?
                        )
                      )
                    ORDER BY COALESCE(last_heartbeat, started_at, created_at) ASC
                    """,
                    (cutoff_iso, cutoff_iso, cutoff_iso),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def recover_stalled_tasks(self, timeout_seconds: int = 120) -> List[str]:
        """Mark stalled running tasks as failed. Returns recovered task ids."""
        recovered: List[str] = []
        for task in self.get_stalled_tasks(timeout_seconds=timeout_seconds):
            task_id = task["id"]
            self.fail_task(task_id, "stalled")
            recovered.append(task_id)
            logger.warning(
                "Task Brain: recovered stalled task %s (%s / %s)",
                task_id,
                task.get("type"),
                task.get("name"),
            )
        return recovered


class HeartbeatMonitor:
    """Background thread that reaps stalled tasks every 60 seconds."""

    def __init__(
        self,
        brain: TaskBrain,
        *,
        interval_seconds: float = 60.0,
        stall_timeout_seconds: int = 120,
    ) -> None:
        self.brain = brain
        self.interval_seconds = max(5.0, float(interval_seconds))
        self.stall_timeout_seconds = max(30, int(stall_timeout_seconds))
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="opencore-task-brain-monitor",
            daemon=True,
        )
        self._thread.start()
        logger.debug("Task Brain HeartbeatMonitor started")

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=self.interval_seconds + 5)

    def _run(self) -> None:
        while True:
            try:
                self.brain.recover_stalled_tasks(
                    timeout_seconds=self.stall_timeout_seconds
                )
            except Exception:
                logger.exception("Task Brain HeartbeatMonitor tick failed")
            if self._stop.wait(self.interval_seconds):
                break


def get_task_brain(db_path: Optional[Path] = None) -> TaskBrain:
    """Process-wide TaskBrain singleton (starts HeartbeatMonitor once)."""
    global _INSTANCE, _MONITOR
    with _INSTANCE_LOCK:
        if _INSTANCE is None:
            _INSTANCE = TaskBrain(db_path=db_path)
            _MONITOR = HeartbeatMonitor(_INSTANCE)
            _MONITOR.start()
        return _INSTANCE


@contextmanager
def track_cron_job(job: dict) -> Iterator[str]:
    """Register a cron job run as a Task Brain task (start + fail on exception)."""
    brain = get_task_brain()
    name = str(job.get("name") or job.get("prompt") or job.get("id") or "cron job")
    task_id = brain.register_task("cron", name)
    brain.start_task(task_id)
    try:
        yield task_id
    except Exception as exc:
        brain.fail_task(task_id, str(exc))
        raise
