"""Natural-language goals → kanban template + swarm weekly intelligence."""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from services.kanban import kanban_events
from services.kanban.dependency_watcher import on_parent_completed
from services.kanban.dispatcher_manager import get_dispatcher
from services.kanban.marketing_task_templates import instantiate_template

logger = logging.getLogger(__name__)

_WEEKLY_PATTERNS = re.compile(
    r"weekly\s+(?:intel(?:ligence)?|report|insights?)|intel\s+run|intelligence\s+run",
    re.I,
)


@dataclass
class ParsedGoal:
    kind: str
    profile_id: str
    week: str
    client_label: str


def resolve_profile_from_goal(goal: str, fallback: str = "default") -> str:
    g = goal.lower()
    if "allied health" in g or "allied-health" in g:
        return "allied-health"
    if "luminara" in g and "client" not in g:
        return "luminara-digital"
    m = re.search(r"for\s+([a-z0-9][a-z0-9\s\-]{2,40})\s*client", g)
    if m:
        return re.sub(r"\s+", "-", m.group(1).strip().lower())
    return fallback


def parse_goal(goal: str, profile_id: Optional[str] = None) -> ParsedGoal:
    pid = profile_id or resolve_profile_from_goal(goal)
    week_m = re.search(r"\bW(\d{1,2})\b", goal, re.I)
    week = f"W{week_m.group(1)}" if week_m else "this week"
    if _WEEKLY_PATTERNS.search(goal):
        return ParsedGoal(
            kind="weekly_intelligence",
            profile_id=pid,
            week=week,
            client_label=pid.replace("-", " ").title(),
        )
    return ParsedGoal(kind="unknown", profile_id=pid, week=week, client_label=pid)


def _watch_swarm_job(
    job_id: str,
    task_ids: List[str],
    profile_id: str,
    board: Optional[str],
) -> None:
    """When swarm finishes, attach report to synthesis task and route to approval inbox."""

    def _poll() -> None:
        from app.services import swarm_service as swarm_svc
        from app.db.session import session_scope
        from app.services import kanban_service as ksvc

        for _ in range(600):
            job = swarm_svc.get_job(job_id)
            if not job:
                return
            if job.get("status") in ("completed", "failed"):
                break
            time.sleep(1)

        job = swarm_svc.get_job(job_id)
        if not job or job.get("status") != "completed":
            logger.warning("Weekly intel swarm job %s did not complete", job_id)
            return

        result = job.get("result") or {}
        markdown = ""
        if isinstance(result, dict):
            markdown = result.get("markdown") or ""
            out = result.get("output")
            if not markdown and isinstance(out, dict):
                markdown = out.get("markdown") or ""
            elif not markdown and out:
                markdown = str(out)
        else:
            markdown = str(result)

        parallel = task_ids[:3]
        synthesis_id = task_ids[3] if len(task_ids) > 3 else None

        from services.kanban.kanban_db import KanbanDB

        kdb = KanbanDB(board)
        for tid in parallel:
            kdb.add_comment(
                tid,
                "swarm-bridge",
                "Parallel analysis finished via ConcurrentWorkflow (Phase 17).",
            )

        if not synthesis_id:
            return

        agent_output = (
            f"Think: Weekly intelligence synthesis complete for {profile_id}.\n"
            f"Act: Submit report for human sign-off.\n\n{markdown[:12000]}"
        )
        with session_scope() as session:
            approval = ksvc.complete_task_for_approval(
                synthesis_id,
                agent_output=agent_output,
                profile_id=profile_id,
                board=board,
                db_session=session,
            )
        kanban_events.emit(
            "weekly_intel_ready",
            {
                "profile_id": profile_id,
                "task_ids": task_ids,
                "synthesis_task_id": synthesis_id,
                "approval_id": approval.get("approval_id"),
                "markdown_preview": markdown[:500],
            },
        )
        logger.info(
            "Weekly intel pipeline ready for approval (profile=%s, approval=%s)",
            profile_id,
            approval.get("approval_id"),
        )

    threading.Thread(target=_poll, daemon=True).start()


def run_weekly_intelligence_flow(
    goal: str,
    *,
    profile_id: Optional[str] = None,
    board: Optional[str] = None,
    connector_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    End-to-end kickoff for weekly intelligence (kanban graph + dispatcher + swarm).

    Maps to the Luminara stack diagram:
    NL goal → template (4 tasks) → dispatcher tick → swarm parallel analysis →
    completion judge on synthesis → approval inbox.
    """
    parsed = parse_goal(goal, profile_id)
    if parsed.kind != "weekly_intelligence":
        return {
            "ok": False,
            "error": "Could not parse weekly intelligence goal",
            "parsed": parsed.__dict__,
        }

    template = instantiate_template(
        "weekly_intelligence",
        parsed.profile_id,
        board=board,
        week=parsed.week,
    )
    if template.get("error"):
        return {"ok": False, **template}

    task_ids: List[str] = template["task_ids"]
    for tid in task_ids:
        kanban_events.emit(
            "task_created",
            {"task_id": tid, "board": board, "template": "weekly_intelligence"},
        )

    tick = get_dispatcher().manual_tick()

    from app.services import swarm_service as swarm_svc

    job_id = swarm_svc.start_weekly_intel(
        parsed.profile_id,
        connector_data or {"goal": goal, "week": parsed.week},
    )
    _watch_swarm_job(job_id, task_ids, parsed.profile_id, board)

    return {
        "ok": True,
        "kind": "weekly_intelligence",
        "profile_id": parsed.profile_id,
        "client_label": parsed.client_label,
        "week": parsed.week,
        "task_ids": task_ids,
        "graph": template.get("graph"),
        "dispatcher_tick": tick,
        "swarm_job_id": job_id,
        "message": (
            f"Started weekly intelligence for {parsed.client_label}: "
            f"4 kanban tasks created, dispatcher ticked, swarm job {job_id} running."
        ),
    }


def finalize_kanban_approval(payload: Dict[str, Any], board: Optional[str] = None) -> Dict[str, Any]:
    """
    After human approves KANBAN_TASK_COMPLETE: mark tasks done, promote dependents, Obsidian sync.
    """
    from services.kanban.kanban_cli import run_kanban
    from services.kanban import obsidian_bridge
    from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

    b = board or payload.get("board") or DEFAULT_BOARD_SLUG
    task_id = payload.get("task_id")
    task_ids = payload.get("task_ids") or ([task_id] if task_id else [])

    results = []
    for tid in task_ids:
        proc = run_kanban("complete", tid, board=b)
        results.append({"task_id": tid, "ok": proc.returncode == 0})
        on_parent_completed(tid, board=b)

    sync = obsidian_bridge.sync_to_obsidian(b)
    profile_id = payload.get("profile_id") or "default"
    try:
        from services.swarms.compounding_memory import extract_and_store_learnings

        extract_and_store_learnings(
            type("R", (), {"output": payload.get("agent_output", ""), "session_id": "kanban"})(),
            profile_id,
        )
    except Exception as exc:
        logger.debug("Compounding memory after kanban approve: %s", exc)

    kanban_events.emit("task_completed", {"task_ids": task_ids, "board": b})
    return {"tasks": results, "obsidian": sync}
