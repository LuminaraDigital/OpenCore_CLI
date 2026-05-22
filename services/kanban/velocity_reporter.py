"""Marketing velocity reports for Luminara kanban."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from services.kanban.kanban_db import KanbanDB
from services.kanban.task_duration import infer_task_type


@dataclass
class VelocityReport:
    period_days: int
    completed_per_day: List[Dict[str, Any]]
    avg_completion_hours_by_type: Dict[str, float]
    per_employee: Dict[str, Dict[str, Any]]
    blocked_rate: float
    judge_accuracy: Optional[float]
    top_employee: Optional[str]
    total_completed: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "period_days": self.period_days,
            "completed_per_day": self.completed_per_day,
            "avg_completion_hours_by_type": self.avg_completion_hours_by_type,
            "per_employee": self.per_employee,
            "blocked_rate": self.blocked_rate,
            "judge_accuracy": self.judge_accuracy,
            "top_employee": self.top_employee,
            "total_completed": self.total_completed,
        }


def generate_velocity_report(
    board_slug: Optional[str] = None,
    days: int = 7,
) -> VelocityReport:
    db = KanbanDB(board_slug)
    done = db.get_tasks(status="done", limit=1000)
    blocked = db.get_tasks(status="blocked", limit=500)
    now = int(time.time())
    cutoff = now - days * 86400
    recent = [t for t in done if (t.get("completed_at") or 0) >= cutoff]

    by_day: Dict[str, int] = {}
    by_type: Dict[str, List[float]] = {}
    by_employee: Dict[str, Dict[str, Any]] = {}

    for t in recent:
        day = time.strftime("%Y-%m-%d", time.gmtime(t.get("completed_at") or now))
        by_day[day] = by_day.get(day, 0) + 1
        tt = infer_task_type(t.get("title") or "", t.get("body"))
        if t.get("started_at") and t.get("completed_at"):
            hrs = (t["completed_at"] - t["started_at"]) / 3600.0
            by_type.setdefault(tt, []).append(hrs)
        emp = t.get("assignee") or "unassigned"
        by_employee.setdefault(emp, {"count": 0, "total_hours": 0.0})
        by_employee[emp]["count"] += 1
        if t.get("started_at") and t.get("completed_at"):
            by_employee[emp]["total_hours"] += (t["completed_at"] - t["started_at"]) / 3600.0

    for emp, stats in by_employee.items():
        c = stats["count"]
        stats["tasks_per_day"] = round(c / max(days, 1), 2)
        stats["avg_hours"] = round(stats["total_hours"] / c, 2) if c else None

    avg_by_type = {
        k: round(sum(v) / len(v), 2) for k, v in by_type.items() if v
    }
    completed_per_day = [
        {"date": d, "count": by_day[d]} for d in sorted(by_day.keys())
    ]
    total_created = len(recent) + len(
        [b for b in blocked if (b.get("created_at") or 0) >= cutoff]
    )
    blocked_rate = (
        round(len(blocked) / max(total_created, 1), 3) if total_created else 0.0
    )
    top = max(by_employee.items(), key=lambda x: x[1]["count"])[0] if by_employee else None

    return VelocityReport(
        period_days=days,
        completed_per_day=completed_per_day,
        avg_completion_hours_by_type=avg_by_type,
        per_employee=by_employee,
        blocked_rate=blocked_rate,
        judge_accuracy=None,
        top_employee=top,
        total_completed=len(recent),
    )
