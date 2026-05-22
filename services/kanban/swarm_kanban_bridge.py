"""Bridge Phase 17 swarms into kanban task completion flow."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from services.kanban.completion_judge import CompletionJudge
from services.kanban.kanban_db import KanbanDB

logger = logging.getLogger(__name__)


def register_swarm_result(
    task_id: str,
    swarm_result: Dict[str, Any],
    *,
    board: Optional[str] = None,
    db_session=None,
    profile_id: str = "default",
) -> Dict[str, Any]:
    """
    Persist swarm output to workspace, comment on task, run completion judge.
    """
    db = KanbanDB(board)
    task = db.get_task(task_id)
    if not task:
        return {"ok": False, "error": "task not found"}

    summary = str(swarm_result.get("summary") or swarm_result.get("output") or "")
    session_id = swarm_result.get("session_id") or swarm_result.get("swarm_session_id")

    wpath = task.get("workspace_path") or ""
    if wpath and summary:
        out_dir = Path(wpath.replace("dir:", "")) if wpath.startswith("dir:") else Path(wpath)
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / f"swarm_{task_id}.md"
            out_file.write_text(summary, encoding="utf-8")
        except OSError as exc:
            logger.warning("Could not write swarm output: %s", exc)

    db.add_comment(
        task_id,
        "swarm-bridge",
        f"Swarm completed (session={session_id}).\n\n{summary[:2000]}",
    )

    # Completion + approval routing lives in the backend service layer.
    try:
        from app.services import kanban_service as ksvc

        return ksvc.complete_task_for_approval(
            task_id,
            agent_output=summary,
            profile_id=profile_id,
            board=board,
            db_session=db_session,
        )
    except ImportError:
        judge = CompletionJudge()
        verdict = judge.evaluate(task_id, summary, task.get("body") or "")
        return {"ok": True, "verdict": verdict.__dict__, "written": bool(summary)}
