"""Employee monthly budget — assign gates and kanban completion attribution."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

ESTIMATED_ASSIGN_COST_USD = 0.25
DEFAULT_KANBAN_COMPLETE_COST_USD = 0.35
_ATTRIBUTION_FILE = "kanban_spend_attributed.json"


def _attribution_path() -> Path:
    return get_hermes_home() / "governance" / _ATTRIBUTION_FILE


def _load_attributed() -> set[str]:
    path = _attribution_path()
    if not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return set(data.get("task_ids") or [])
    except (json.JSONDecodeError, OSError):
        return set()


def _save_attributed(task_ids: set[str]) -> None:
    path = _attribution_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"task_ids": sorted(task_ids)[-2000:]}, indent=2),
        encoding="utf-8",
    )


def _employee_manager():
    from agent.employees import EmployeeManager

    mgr = EmployeeManager()
    mgr.load_employees(install_template=False)
    return mgr


def is_known_employee(assignee: str) -> bool:
    if not assignee:
        return False
    return _employee_manager().get_employee(assignee.strip()) is not None


def check_assign_budget(assignee: str, estimated_usd: float = ESTIMATED_ASSIGN_COST_USD) -> Optional[str]:
    """Return error message if assignee is over budget, else None."""
    name = (assignee or "").strip()
    if not name or not is_known_employee(name):
        return None
    from services.budget_guard import BudgetGuard

    guard = BudgetGuard()
    if guard.check_budget(name, estimated_usd):
        return None
    budget = guard.get_monthly_budget(name)
    spent = guard.get_monthly_spend(name)
    return (
        f"{name} is at ${spent:.2f} / ${budget:.2f} monthly budget "
        f"(+${estimated_usd:.2f} estimated for this task)."
    )


def attribute_delegate_spend(employee_name: str, cost_usd: float, action_id: str) -> None:
    """Record delegate_task cost (task_brain may also track — guard uses combined totals)."""
    if cost_usd <= 0:
        return
    from services.budget_guard import BudgetGuard

    BudgetGuard().record_spend(employee_name, float(cost_usd), action_id)


def attribute_kanban_completions(board: Optional[str] = None, *, max_age_seconds: int = 86400) -> Dict[str, Any]:
    """Attribute default run cost to assignees for recently completed kanban tasks."""
    from services.kanban.kanban_db import KanbanDB, ensure_luminara_board

    b = board or ensure_luminara_board()
    db = KanbanDB(b)
    attributed = _load_attributed()
    now = int(time.time())
    new_ids: list[str] = []
    skipped = 0

    for task in db.get_tasks(status="done", limit=200):
        tid = task.get("id") or ""
        if not tid or tid in attributed:
            continue
        completed_at = task.get("completed_at")
        if completed_at and now - int(completed_at) > max_age_seconds:
            skipped += 1
            continue
        assignee = (task.get("assignee") or "").strip()
        if not assignee or not is_known_employee(assignee):
            attributed.add(tid)
            continue
        from services.budget_guard import BudgetGuard

        BudgetGuard().record_spend(
            assignee,
            DEFAULT_KANBAN_COMPLETE_COST_USD,
            f"kanban:{tid}",
        )
        attributed.add(tid)
        new_ids.append(tid)

    _save_attributed(attributed)
    if new_ids:
        logger.info("Attributed kanban spend for %d task(s) on board %s", len(new_ids), b)
    return {"board": b, "newly_attributed": new_ids, "skipped_old": skipped}


def on_kanban_event(event_type: str, payload: Dict[str, Any]) -> None:
    if event_type == "task_completed":
        board = payload.get("board")
        try:
            attribute_kanban_completions(board, max_age_seconds=3600)
        except Exception as exc:
            logger.debug("Kanban spend attribution skipped: %s", exc)
