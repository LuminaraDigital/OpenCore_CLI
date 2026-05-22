"""Background heartbeat supervision for running kanban tasks."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from services.kanban import kanban_events
from services.kanban.completion_judge import CompletionJudge
from services.kanban.kanban_db import KanbanDB, ensure_luminara_board
from services.kanban.luminara_config import DEFAULT_BOARD_SLUG
from services.kanban.task_duration import HEARTBEAT_INTERVAL_SECONDS

logger = logging.getLogger(__name__)

STALL_WARN_SECONDS = 15 * 60
STALL_ESCALATE_SECONDS = 30 * 60
CHECK_INTERVAL_SECONDS = 5 * 60

_monitor_task: Optional[asyncio.Task] = None
_escalated: set[str] = set()


def _log_heartbeat_event(db: KanbanDB, task_id: str, kind: str, payload: dict) -> None:
    conn = db._write_conn()
    try:
        from hermes_cli import kanban_db as kb

        with kb.write_txn(conn):
            conn.execute(
                "INSERT INTO task_events (task_id, run_id, kind, payload, created_at) "
                "VALUES (?, NULL, ?, ?, ?)",
                (task_id, kind, __import__("json").dumps(payload), int(time.time())),
            )
    finally:
        conn.close()


def check_running_tasks(board: Optional[str] = None) -> dict:
    """Synchronous scan — used by monitor loop and tests."""
    b = board or ensure_luminara_board()
    db = KanbanDB(b)
    now = int(time.time())
    running = db.get_tasks(status="running")
    warned = 0
    escalated = 0
    judge = CompletionJudge()

    for task in running:
        tid = task["id"]
        last_hb = task.get("last_heartbeat_at") or task.get("started_at") or task.get("created_at")
        if not last_hb:
            continue
        age = now - int(last_hb)
        missed = age // HEARTBEAT_INTERVAL_SECONDS

        if age >= STALL_WARN_SECONDS and tid not in _escalated:
            kanban_events.emit(
                "heartbeat_missed",
                {
                    "task_id": tid,
                    "board": b,
                    "last_heartbeat_at": last_hb,
                    "minutes_overdue": round(age / 60, 1),
                    "missed_intervals": missed,
                },
            )
            _log_heartbeat_event(
                db,
                tid,
                "heartbeat_check",
                {"age_seconds": age, "status": "potentially_stalled"},
            )
            warned += 1

        if age >= STALL_ESCALATE_SECONDS and tid not in _escalated:
            if judge.should_escalate(tid, board=b):
                _escalated.add(tid)
                try:
                    from app.db.session import session_scope
                    from app.services import kanban_service as ksvc

                    with session_scope() as session:
                        approval_id = ksvc.escalate_stalled_task(
                            tid,
                            board=b,
                            db_session=session,
                            profile_id=task.get("tenant") or "default",
                        )
                        if approval_id:
                            escalated += 1
                except Exception as exc:
                    logger.warning("Stalled escalation failed for %s: %s", tid, exc)

    return {"board": b, "running": len(running), "warned": warned, "escalated": escalated}


async def _monitor_loop(board: str) -> None:
    while True:
        try:
            result = await asyncio.to_thread(check_running_tasks, board)
            if result.get("warned") or result.get("escalated"):
                logger.info("Heartbeat monitor: %s", result)
        except Exception as exc:
            logger.warning("Heartbeat monitor tick failed: %s", exc)
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)


def start_heartbeat_monitor(board: str = DEFAULT_BOARD_SLUG) -> None:
    global _monitor_task
    if _monitor_task and not _monitor_task.done():
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    _monitor_task = loop.create_task(_monitor_loop(board))
    logger.info("Heartbeat monitor started (interval=%ss)", CHECK_INTERVAL_SECONDS)


def stop_heartbeat_monitor() -> None:
    global _monitor_task
    if _monitor_task and not _monitor_task.done():
        _monitor_task.cancel()
    _monitor_task = None
