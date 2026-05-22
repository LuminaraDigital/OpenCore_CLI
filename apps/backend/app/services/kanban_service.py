"""Kanban service — REST bridge over Hermes kanban.db."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from services.kanban import kanban_events
from services.kanban.completion_judge import CompletionJudge
from services.kanban.dispatcher_manager import get_dispatcher
from services.kanban.kanban_cli import run_kanban
from services.kanban.kanban_db import KanbanDB, ensure_luminara_board
from services.kanban.luminara_config import DEFAULT_BOARD_SLUG, workspace_for
from services.kanban import obsidian_bridge
from services.kanban import rituals

logger = logging.getLogger(__name__)


def _board(slug: Optional[str]) -> str:
    return slug or ensure_luminara_board()


def list_boards() -> List[Dict[str, Any]]:
    return KanbanDB.list_all_boards()


def create_board(slug: str, name: Optional[str] = None) -> Dict[str, Any]:
    return KanbanDB.create_board(slug, name=name)


def board_stats(slug: Optional[str] = None) -> Dict[str, Any]:
    return KanbanDB(_board(slug)).get_stats()


def list_tasks(
    *,
    board: Optional[str] = None,
    status: Optional[str] = None,
    assignee: Optional[str] = None,
    tenant: Optional[str] = None,
) -> List[Dict[str, Any]]:
    return KanbanDB(_board(board)).get_tasks(
        status=status, assignee=assignee, tenant=tenant
    )


def get_task(task_id: str, board: Optional[str] = None) -> Optional[Dict[str, Any]]:
    b = _board(board)
    db = KanbanDB(b)
    task = db.get_task(task_id)
    if not task:
        return None
    task["comments"] = db.get_comments(task_id)
    task["events"] = db.get_events(task_id)
    task["logs_tail"] = db.tail_worker_log(task_id)
    return task


def create_task(payload: Dict[str, Any], board: Optional[str] = None) -> str:
    b = _board(board)
    tenant = payload.get("tenant")
    task_type = payload.get("task_type")
    wkind, wpath = workspace_for(
        tenant,
        task_type,
        workspace_kind=payload.get("workspace_kind"),
    )
    if payload.get("workspace_path"):
        wpath = payload["workspace_path"]
    if payload.get("workspace_kind"):
        wkind = payload["workspace_kind"]

    db = KanbanDB(b)
    task_id = db.create_task(
        title=payload["title"],
        body=payload.get("body"),
        assignee=payload.get("assignee"),
        priority=int(payload.get("priority", 0)),
        tenant=tenant,
        workspace_kind=wkind,
        workspace_path=wpath or None,
        parent_ids=payload.get("parent_ids") or [],
        triage=bool(payload.get("triage", False)),
    )
    kanban_events.emit("task_created", {"task_id": task_id, "board": b})
    try:
        from services.provenance.provenance_hooks import hook_task_created

        hook_task_created(
            {
                "id": task_id,
                "task_type": task_type,
                "assignee": payload.get("assignee"),
                "tenant": tenant,
                "title": payload.get("title"),
            },
            profile_id=tenant or "default",
        )
    except Exception:
        pass
    return task_id


def patch_task(task_id: str, payload: Dict[str, Any], board: Optional[str] = None) -> bool:
    return KanbanDB(_board(board)).update_task_fields(
        task_id,
        title=payload.get("title"),
        body=payload.get("body"),
        priority=payload.get("priority"),
    )


def archive_task(task_id: str, board: Optional[str] = None) -> Dict[str, Any]:
    b = _board(board)
    proc = run_kanban("archive", task_id, board=b)
    ok = proc.returncode == 0
    if ok:
        kanban_events.emit("task_archived", {"task_id": task_id, "board": b})
    return {"ok": ok, "stdout": proc.stdout, "stderr": proc.stderr}


def assign_task(task_id: str, assignee: str, board: Optional[str] = None) -> Dict[str, Any]:
    from services.employee_budget import check_assign_budget

    budget_err = check_assign_budget(assignee)
    if budget_err:
        return {"ok": False, "stdout": "", "stderr": budget_err, "budget_blocked": True}
    b = _board(board)
    proc = run_kanban("assign", task_id, assignee, board=b)
    result = {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}
    if result["ok"]:
        kanban_events.emit(
            "task_assigned",
            {"task_id": task_id, "assignee": assignee, "board": b},
        )
    return result


def block_task(task_id: str, reason: str, board: Optional[str] = None) -> Dict[str, Any]:
    b = _board(board)
    proc = run_kanban("block", task_id, reason, board=b)
    if proc.returncode == 0:
        kanban_events.emit("task_blocked", {"task_id": task_id, "reason": reason})
    return {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}


def unblock_task(task_id: str, board: Optional[str] = None) -> Dict[str, Any]:
    b = _board(board)
    proc = run_kanban("unblock", task_id, board=b)
    return {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}


def reclaim_task(task_id: str, board: Optional[str] = None) -> Dict[str, Any]:
    b = _board(board)
    proc = run_kanban("reclaim", task_id, board=b)
    return {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}


def complete_task_for_approval(
    task_id: str,
    *,
    agent_output: str = "",
    profile_id: str = "default",
    board: Optional[str] = None,
    db_session=None,
    use_multi_party: bool = True,
) -> Dict[str, Any]:
    """
    Multi-party validation → approval inbox (does NOT mark task done in kanban).
    """
    b = _board(board)
    db = KanbanDB(b)
    task = db.get_task(task_id)
    if not task:
        return {"ok": False, "error": "task not found"}

    output = agent_output or task.get("result") or ""
    body = task.get("body") or task.get("title") or ""
    task_type = task.get("task_type") or "content"

    if use_multi_party and db_session is not None:
        from app.services.validation_service import ValidationService

        result = ValidationService(db_session).run_validation_sync(
            task_id,
            agent_output=output,
            task_body=body,
            task_type=task_type,
            board=b,
            profile_id=profile_id,
            mock=not output.strip(),
        )
        kanban_events.emit(
            "multi_party_validation",
            {"task_id": task_id, "consensus": result.get("consensus")},
        )
        consensus = result.get("consensus") or {}
        return {
            "ok": True,
            "verdict": consensus,
            "consensus": consensus,
            "approval_id": result.get("approval_id"),
            "case_id": result.get("case_id"),
            "task_status": db.get_task(task_id).get("status"),
        }

    judge = CompletionJudge()
    verdict = judge.evaluate(
        task_id,
        output,
        body,
        mock=not agent_output,
    )
    kanban_events.emit(
        "completion_judge_result",
        {"task_id": task_id, "verdict": verdict.__dict__},
    )

    approval_id = None
    if verdict.routing in ("approval_inbox", "human_review") and db_session is not None:
        from app.services.approval_service import ApprovalService

        svc = ApprovalService(db_session)
        row = svc.create_approval(
            "KANBAN_TASK_COMPLETE",
            f"Kanban: {task.get('title', task_id)}",
            verdict.reason,
            {
                "task_id": task_id,
                "board": b,
                "agent_output": agent_output,
                "recommended_action": verdict.recommended_action,
            },
            profile_id=profile_id,
            employee_name=task.get("assignee"),
            risk_level="MEDIUM",
        )
        approval_id = row.id
        db.add_comment(
            task_id,
            "completion-judge",
            f"Submitted to approval inbox ({approval_id}). {verdict.reason}",
        )
        block_task(task_id, "Pending approval in inbox", board=b)
    elif verdict.routing == "auto_continue":
        db.add_comment(task_id, "completion-judge", f"Continue working: {verdict.reason}")

    return {
        "ok": True,
        "verdict": verdict.__dict__,
        "approval_id": approval_id,
        "task_status": task.get("status"),
    }


def link_tasks(parent_id: str, child_id: str, board: Optional[str] = None) -> None:
    KanbanDB(_board(board)).link_tasks(parent_id, child_id)


def unlink_tasks(parent_id: str, child_id: str, board: Optional[str] = None) -> bool:
    return KanbanDB(_board(board)).unlink_tasks(parent_id, child_id)


def add_comment(
    task_id: str, author: str, body: str, board: Optional[str] = None
) -> None:
    KanbanDB(_board(board)).add_comment(task_id, author, body)


def get_comments(task_id: str, board: Optional[str] = None) -> List[Dict[str, Any]]:
    return KanbanDB(_board(board)).get_comments(task_id)


def get_events(task_id: str, board: Optional[str] = None) -> List[Dict[str, Any]]:
    return KanbanDB(_board(board)).get_events(task_id)


def tail_logs(task_id: str, board: Optional[str] = None) -> str:
    return KanbanDB(_board(board)).tail_worker_log(task_id)


def escalate_stalled_task(
    task_id: str,
    *,
    board: Optional[str] = None,
    db_session=None,
    profile_id: str = "default",
) -> Optional[str]:
    """Create stalled-task approval and block when judge says escalate."""
    judge = CompletionJudge()
    if not judge.should_escalate(task_id, board=board):
        return None
    b = _board(board)
    task = KanbanDB(b).get_task(task_id)
    if not task or db_session is None:
        return None

    from app.services.approval_service import ApprovalService

    svc = ApprovalService(db_session)
    row = svc.create_approval(
        "KANBAN_TASK_STALLED",
        f"Stalled: {task.get('title', task_id)}",
        "Task may be stalled",
        {
            "task_id": task_id,
            "board": b,
            "last_heartbeat_at": task.get("last_heartbeat_at"),
        },
        profile_id=profile_id,
        employee_name=task.get("assignee"),
        risk_level="HIGH",
    )
    block_task(task_id, "Task may be stalled", board=b)
    kanban_events.emit(
        "completion_judge_result",
        {
            "task_id": task_id,
            "verdict": {"routing": "blocked", "reason": "Task may be stalled"},
            "approval_id": row.id,
        },
    )
    return row.id


def instantiate_marketing_template(
    template_name: str,
    profile_id: str,
    board: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    from services.kanban.marketing_task_templates import instantiate_template

    result = instantiate_template(template_name, profile_id, board=board, **kwargs)
    if "task_ids" in result:
        b = _board(board)
        for tid in result["task_ids"]:
            kanban_events.emit("task_created", {"task_id": tid, "board": b, "template": template_name})
    return result


def list_template_names() -> List[str]:
    from services.kanban.marketing_task_templates import TEMPLATES

    return list(TEMPLATES.keys())


def orchestrate_from_goal(
    goal: str,
    *,
    profile_id: Optional[str] = None,
    board: Optional[str] = None,
    connector_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    from services.kanban.goal_orchestrator import run_weekly_intelligence_flow

    return run_weekly_intelligence_flow(
        goal,
        profile_id=profile_id,
        board=board,
        connector_data=connector_data,
    )


def finalize_kanban_approval(payload: Dict[str, Any], board: Optional[str] = None) -> Dict[str, Any]:
    from services.kanban.goal_orchestrator import finalize_kanban_approval as _finalize

    return _finalize(payload, board=board)
