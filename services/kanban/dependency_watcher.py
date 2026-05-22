"""Promote dependent tasks when parents complete."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from hermes_cli import kanban_db as kb

from services.kanban import kanban_events

logger = logging.getLogger(__name__)


def on_parent_completed(parent_id: str, board: Optional[str] = None) -> List[str]:
    """Promote todo children whose parents are all done (immediate, no 60s wait)."""
    kb.init_db(board=board)
    conn = kb.connect(board=board)
    promoted: List[str] = []
    try:
        before = {
            r["id"]
            for r in conn.execute(
                "SELECT id FROM tasks WHERE status = 'ready'"
            ).fetchall()
        }
        kb.recompute_ready(conn)
        after = {
            r["id"]
            for r in conn.execute(
                "SELECT id FROM tasks WHERE status = 'ready'"
            ).fetchall()
        }
        promoted = sorted(after - before)
        for cid in promoted:
            kanban_events.emit(
                "task_promoted",
                {"task_id": cid, "parent_id": parent_id, "board": board},
            )
    finally:
        conn.close()
    return promoted


def after_dispatch_tick(board: str, tick_result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"board": board, "tick": tick_result or {}}
