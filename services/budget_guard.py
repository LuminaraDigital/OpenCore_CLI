"""Employee budget enforcement for governed actions."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from hermes_constants import get_hermes_home


def _spend_path() -> Path:
    return get_hermes_home() / "governance" / "employee_spend.json"


def _month_key() -> str:
    now = datetime.now(timezone.utc)
    return f"{now.year}-{now.month:02d}"


def _load_spend() -> Dict[str, Any]:
    path = _spend_path()
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_spend(data: Dict[str, Any]) -> None:
    path = _spend_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


class BudgetGuard:
    def __init__(self) -> None:
        self._manager = None

    def _employee_manager(self):
        if self._manager is None:
            from agent.employees import EmployeeManager

            self._manager = EmployeeManager()
            self._manager.load_employees(install_template=False)
        return self._manager

    def get_monthly_budget(self, employee_name: str) -> float:
        emp = self._employee_manager().get_employee(employee_name)
        return float(emp.budget_usd_month) if emp else 0.0

    def get_monthly_spend(self, employee_name: str) -> float:
        mgr = self._employee_manager()
        task_spend = mgr.get_budget_usage(employee_name)
        extra = _load_spend().get(_month_key(), {}).get(employee_name, 0.0)
        return float(task_spend) + float(extra)

    def check_budget(self, employee_name: str, estimated_cost_usd: float) -> bool:
        budget = self.get_monthly_budget(employee_name)
        if budget <= 0:
            return True
        projected = self.get_monthly_spend(employee_name) + estimated_cost_usd
        return projected <= budget

    def record_spend(
        self, employee_name: str, actual_cost_usd: float, action_id: str
    ) -> None:
        data = _load_spend()
        month = _month_key()
        bucket = data.setdefault(month, {"entries": [], "totals": {}})
        totals = bucket.setdefault("totals", {})
        totals[employee_name] = float(totals.get(employee_name, 0.0)) + actual_cost_usd
        bucket.setdefault("entries", []).append(
            {
                "employee": employee_name,
                "cost_usd": actual_cost_usd,
                "action_id": action_id,
                "at": datetime.now(timezone.utc).isoformat(),
            }
        )
        _save_spend(data)

    def get_spend_summary(self) -> Dict[str, Any]:
        mgr = self._employee_manager()
        summary: Dict[str, Any] = {"month": _month_key(), "employees": []}
        for row in mgr.list_employees():
            name = row.get("name", "")
            budget = float(row.get("budget_usd_month") or 0)
            spent = self.get_monthly_spend(name)
            pct = (spent / budget * 100) if budget > 0 else 0
            summary["employees"].append(
                {
                    "name": name,
                    "role": row.get("role", ""),
                    "budget_usd_month": budget,
                    "spent_usd": round(spent, 4),
                    "remaining_usd": round(max(0, budget - spent), 4),
                    "utilization_pct": round(pct, 1),
                    "warning": pct >= 80,
                }
            )
        return summary
