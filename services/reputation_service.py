"""LUMA reputation scores with time-based decay (ZORO-style)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

DECAY_HALF_LIFE_DAYS = 30
DEFAULT_SCORE = 0.75


def _store_path() -> Path:
    p = get_hermes_home() / "reputation" / "scores.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load() -> Dict[str, Any]:
    f = _store_path()
    if not f.is_file():
        return {"employees": {}}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"employees": {}}


def _save(data: Dict[str, Any]) -> None:
    _store_path().write_text(json.dumps(data, indent=2), encoding="utf-8")


def _decay_factor(age_days: float) -> float:
    import math

    return math.pow(0.5, age_days / DECAY_HALF_LIFE_DAYS)


class ReputationService:
    """Track validator / employee reputation from QA audit outcomes."""

    def record_qa_signal(
        self,
        employee_name: str,
        *,
        alignment: float,
        qa_score: float,
        outcome_positive: Optional[bool] = None,
    ) -> float:
        data = _load()
        emp = data.setdefault("employees", {}).setdefault(
            employee_name,
            {"score": DEFAULT_SCORE, "events": []},
        )
        now = datetime.now(timezone.utc).isoformat()
        signal = alignment * 0.6 + qa_score * 0.4
        if outcome_positive is False:
            signal *= 0.85
        elif outcome_positive is True:
            signal = min(1.0, signal * 1.05)

        emp["events"].append({"at": now, "signal": round(signal, 3)})
        emp["events"] = emp["events"][-100:]
        emp["score"] = round(self._weighted_score(emp["events"]), 3)
        _save(data)
        return float(emp["score"])

    def _weighted_score(self, events: List[Dict[str, Any]]) -> float:
        if not events:
            return DEFAULT_SCORE
        now = datetime.now(timezone.utc)
        total_w = 0.0
        total = 0.0
        for ev in events:
            at = datetime.fromisoformat(ev["at"])
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            age = (now - at).total_seconds() / 86400
            w = _decay_factor(age)
            total_w += w
            total += float(ev["signal"]) * w
        return total / total_w if total_w else DEFAULT_SCORE

    def get_score(self, employee_name: str) -> float:
        data = _load()
        emp = data.get("employees", {}).get(employee_name)
        if not emp:
            return DEFAULT_SCORE
        return float(emp.get("score", DEFAULT_SCORE))

    def should_reduce_auto_approve(self, employee_name: str) -> bool:
        return self.get_score(employee_name) < 0.65

    def apply_forward_credit_adjustment(
        self,
        employee_name: str,
        *,
        alignment: float,
    ) -> int:
        """
        Forward-only LUMA adjustment from QA (no retroactive clawback).
        Returns bonus credits to apply on next approved task (0 if none).
        """
        if alignment >= 0.85:
            return 10
        if alignment < 0.5:
            return 0
        return 5
