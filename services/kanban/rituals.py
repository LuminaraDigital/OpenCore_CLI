"""Kanban rituals — standup, velocity, triage, decompose."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from services.kanban.kanban_db import KanbanDB


def standup_report(board: Optional[str] = None) -> Dict[str, Any]:
    db = KanbanDB(board)
    running = db.get_tasks(status="running")
    blocked = db.get_tasks(status="blocked")
    ready = db.get_tasks(status="ready")
    lines = ["# Luminara standup", ""]
    lines.append(f"**Running ({len(running)})**")
    for t in running[:20]:
        lines.append(f"- {t['id']}: {t['title']} → @{t.get('assignee') or 'unassigned'}")
    lines.append(f"\n**Blocked ({len(blocked)})**")
    for t in blocked[:20]:
        lines.append(f"- {t['id']}: {t['title']}")
    lines.append(f"\n**Ready queue ({len(ready)})**")
    for t in ready[:10]:
        lines.append(f"- {t['id']}: {t['title']} (p{t.get('priority', 0)})")
    return {"markdown": "\n".join(lines), "running": len(running), "blocked": len(blocked)}


def velocity_report(board: Optional[str] = None, days: int = 7) -> Dict[str, Any]:
    from services.kanban.velocity_reporter import generate_velocity_report

    return generate_velocity_report(board, days).to_dict()


def triage_inbox(board: Optional[str] = None) -> Dict[str, Any]:
    db = KanbanDB(board)
    todos = db.get_tasks(status="todo") + db.get_tasks(status="triage")
    actions = []
    for i, t in enumerate(todos[:50]):
        assignee = t.get("assignee")
        if not assignee:
            hint = "marketing-manager" if "strategy" in (t.get("title") or "").lower() else "lead-gen-specialist"
            actions.append({"task_id": t["id"], "suggested_assignee": hint, "suggested_priority": 1 if i < 5 else 0})
    return {"reviewed": len(todos), "suggestions": actions}


def decompose_task(task_id: str, board: Optional[str] = None) -> Dict[str, Any]:
    db = KanbanDB(board)
    task = db.get_task(task_id)
    if not task:
        return {"error": "task not found"}
    subtasks = [
        {"title": f"Research: {task['title']}", "assignee": "lead-gen-specialist"},
        {"title": f"Draft deliverable: {task['title']}", "assignee": "content-strategist"},
        {"title": f"Review & approve: {task['title']}", "assignee": "marketing-manager"},
    ]
    created = []
    for st in subtasks:
        child_id = db.create_task(
            title=st["title"],
            body=f"Subtask of {task_id}",
            assignee=st["assignee"],
            tenant=task.get("tenant"),
            parent_ids=[task_id],
        )
        created.append(child_id)
    return {"parent_id": task_id, "children": created}
