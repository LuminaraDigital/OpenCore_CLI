"""Track downstream outcomes for approved Luminara outputs."""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.qa.models import OutcomeRecord, PerformanceSummary

logger = logging.getLogger(__name__)


def _outcomes_dir() -> Path:
    p = get_hermes_home() / "qa" / "outcomes"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _path(task_id: str) -> Path:
    safe = task_id.replace("/", "_")
    return _outcomes_dir() / f"{safe}.json"


class PerformanceTracker:
    def record_email_outcome(
        self,
        task_id: str,
        replied: bool,
        meeting_booked: bool,
        days_to_reply: Optional[int] = None,
        *,
        employee_name: Optional[str] = None,
    ) -> OutcomeRecord:
        positive = replied or meeting_booked
        return self._save(
            task_id,
            "email",
            {
                "replied": replied,
                "meeting_booked": meeting_booked,
                "days_to_reply": days_to_reply,
                "positive": positive,
            },
            employee_name=employee_name,
        )

    def record_seo_outcome(
        self,
        task_id: str,
        ranking_change: dict,
        traffic_change: float,
    ) -> OutcomeRecord:
        improved = any(v > 0 for v in ranking_change.values() if isinstance(v, (int, float)))
        positive = improved or traffic_change > 0
        return self._save(
            task_id,
            "seo",
            {
                "ranking_change": ranking_change,
                "traffic_change": traffic_change,
                "positive": positive,
            },
        )

    def record_ads_outcome(
        self,
        task_id: str,
        cpl_before: float,
        cpl_after: float,
        waste_saved: float,
    ) -> OutcomeRecord:
        positive = cpl_after < cpl_before or waste_saved > 0
        return self._save(
            task_id,
            "ads",
            {
                "cpl_before": cpl_before,
                "cpl_after": cpl_after,
                "waste_saved": waste_saved,
                "positive": positive,
            },
        )

    def record_report_outcome(
        self,
        task_id: str,
        client_satisfaction: int,
        actions_taken: int,
    ) -> OutcomeRecord:
        positive = client_satisfaction >= 4 and actions_taken >= 1
        return self._save(
            task_id,
            "report",
            {
                "client_satisfaction": client_satisfaction,
                "actions_taken": actions_taken,
                "positive": positive,
            },
        )

    def _save(
        self,
        task_id: str,
        outcome_type: str,
        data: Dict[str, Any],
        *,
        employee_name: Optional[str] = None,
    ) -> OutcomeRecord:
        rec = OutcomeRecord(task_id=task_id, outcome_type=outcome_type, data=data)
        _path(task_id).write_text(json.dumps(rec.to_dict(), indent=2), encoding="utf-8")
        assignee = employee_name or self._resolve_assignee(task_id)
        if assignee:
            try:
                from services.qa.soul_updater import SoulUpdater

                SoulUpdater().update_soul_from_outcome(assignee, task_id, rec)
            except Exception as exc:
                logger.debug("SOUL outcome update skipped: %s", exc)
        return rec

    def _resolve_assignee(self, task_id: str) -> Optional[str]:
        try:
            from services.kanban.kanban_db import KanbanDB
            from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

            task = KanbanDB(DEFAULT_BOARD_SLUG).get_task(task_id)
            return task.get("assignee") if task else None
        except Exception:
            return None

    def get_outcome(self, task_id: str) -> Optional[OutcomeRecord]:
        f = _path(task_id)
        if not f.is_file():
            return None
        try:
            raw = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
        recorded = raw.get("recorded_at")
        ts = datetime.fromisoformat(recorded) if recorded else datetime.now(timezone.utc)
        return OutcomeRecord(
            task_id=raw["task_id"],
            outcome_type=raw.get("outcome_type", "unknown"),
            data=raw.get("data", {}),
            recorded_at=ts,
        )

    def list_outcomes_since(self, since: datetime) -> List[OutcomeRecord]:
        rows = []
        for f in _outcomes_dir().glob("*.json"):
            try:
                raw = json.loads(f.read_text(encoding="utf-8"))
                recorded = raw.get("recorded_at")
                if not recorded:
                    continue
                ts = datetime.fromisoformat(recorded)
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts >= since:
                    rows.append(
                        OutcomeRecord(
                            task_id=raw["task_id"],
                            outcome_type=raw.get("outcome_type", "unknown"),
                            data=raw.get("data", {}),
                            recorded_at=ts,
                        )
                    )
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
        return rows

    def get_employee_performance(self, employee_name: str, days: int = 30) -> PerformanceSummary:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        outcomes = self.list_outcomes_since(since)
        task_index: Dict[str, dict] = {}
        try:
            from services.kanban.kanban_db import KanbanDB
            from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

            db = KanbanDB(DEFAULT_BOARD_SLUG)
            task_index = {
                t["id"]: t
                for t in db.get_tasks(status="done", assignee=employee_name, limit=500)
            }
        except Exception as exc:
            logger.debug("Kanban unavailable for performance summary: %s", exc)

        by_type_scores: Dict[str, List[float]] = defaultdict(list)
        positives = 0
        matched = 0
        qa_scores: List[float] = []

        for o in outcomes:
            task = task_index.get(o.task_id)
            if not task or task.get("assignee") != employee_name:
                continue
            matched += 1
            if o.data.get("positive"):
                positives += 1
            tt = task.get("task_type") or "content"
            score = 1.0 if o.data.get("positive") else 0.35
            by_type_scores[tt].append(score)
            qa_scores.append(score)

        avg_q = sum(qa_scores) / len(qa_scores) if qa_scores else 0.0
        pos_rate = positives / matched if matched else 0.0

        type_avgs = {k: sum(v) / len(v) for k, v in by_type_scores.items() if v}
        best = sorted(type_avgs, key=type_avgs.get, reverse=True)[:3] if type_avgs else []
        declining = [k for k, v in type_avgs.items() if v < 0.5]

        updates = []
        if pos_rate < 0.4 and matched >= 3:
            updates.append(
                f"Outcome positive rate is {pos_rate:.0%} — tighten quality bar on {declining or ['all']} tasks."
            )
        if declining:
            updates.append(f"Review prompts for: {', '.join(declining)}")

        return PerformanceSummary(
            employee_name=employee_name,
            tasks_with_outcomes=matched,
            avg_quality_score=round(avg_q, 3),
            outcome_positive_rate=round(pos_rate, 3),
            best_performing_task_types=best,
            declining_task_types=declining,
            recommended_soul_updates=updates,
        )
