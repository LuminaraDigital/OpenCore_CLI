"""Backend wrapper for QA audit pipeline."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from services.qa.audit_scheduler import AuditScheduler
from services.qa.models import AuditReport, OutcomeRecord
from services.qa.performance_tracker import PerformanceTracker
from services.qa.qa_evaluator import QAEvaluator
from services.qa.qa_store import (
    export_csv,
    get_drift_for_all,
    get_drift_for_employee,
    get_latest_audit,
    get_run,
    list_audit_history,
    list_recent_findings,
    quality_trend,
)
from services.qa.soul_updater import SoulUpdater
from services.reputation_service import ReputationService


class QAService:
    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db
        self._tracker = PerformanceTracker()
        self._reputation = ReputationService()
        self._soul = SoulUpdater()
        self._evaluator = QAEvaluator()

    def run_weekly_audit(self) -> Dict[str, Any]:
        report: AuditReport = AuditScheduler().run_weekly_audit(self.db)
        return report.to_dict()

    def get_latest_audit(self) -> Optional[Dict[str, Any]]:
        if not self.db:
            return None
        return get_latest_audit(self.db)

    def list_audit_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        if not self.db:
            return []
        return list_audit_history(self.db, limit=limit)

    def get_audit_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        if not self.db:
            return None
        return get_run(self.db, run_id)

    def list_recent_findings(self, limit: int = 25) -> List[Dict[str, Any]]:
        if not self.db:
            return []
        return list_recent_findings(self.db, limit=limit)

    def get_drift_all(self) -> List[Dict[str, Any]]:
        return get_drift_for_all(self.db)

    def get_drift_employee(self, employee_name: str) -> Dict[str, Any]:
        if not self.db:
            return get_drift_for_employee(None, employee_name)  # type: ignore
        return get_drift_for_employee(self.db, employee_name)

    def get_soul_updates(self, employee_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        return self._soul.list_recent_updates(employee_name, limit=limit)

    def apply_finding_to_soul(
        self,
        employee_name: str,
        task_id: str,
        finding: str,
        *,
        anti_pattern: bool = False,
    ) -> Dict[str, Any]:
        ok = self._soul.apply_finding_to_soul(
            employee_name, task_id, finding, anti_pattern=anti_pattern
        )
        return {"ok": ok}

    def quality_trend(self, days: int = 30) -> List[Dict[str, Any]]:
        if not self.db:
            return []
        return quality_trend(self.db, days=days)

    def export_csv(self, days: int = 90) -> str:
        if not self.db:
            return "created_at,task_id,employee_name\n"
        return export_csv(self.db, days=days)

    def record_outcome(
        self,
        task_id: str,
        outcome_type: str,
        data: Dict[str, Any],
        *,
        employee_name: Optional[str] = None,
        profile_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        otype = outcome_type.lower()
        if otype == "email":
            rec = self._tracker.record_email_outcome(
                task_id,
                bool(data.get("replied")),
                bool(data.get("meeting_booked")),
                data.get("days_to_reply"),
                employee_name=employee_name,
            )
        elif otype == "seo":
            rec = self._tracker.record_seo_outcome(
                task_id,
                data.get("ranking_change") or {},
                float(data.get("traffic_change", 0)),
            )
        elif otype == "ads":
            rec = self._tracker.record_ads_outcome(
                task_id,
                float(data.get("cpl_before", 0)),
                float(data.get("cpl_after", 0)),
                float(data.get("waste_saved", 0)),
            )
        elif otype == "report":
            rec = self._tracker.record_report_outcome(
                task_id,
                int(data.get("client_satisfaction", 3)),
                int(data.get("actions_taken", 0)),
            )
        else:
            positive = bool(data.get("positive", True))
            rec = self._tracker._save(  # noqa: SLF001 — unified entry
                task_id,
                otype,
                {**data, "positive": positive},
                employee_name=employee_name,
            )
        try:
            from services.provenance.provenance_hooks import hook_qa_finding
            from services.qa.qa_evaluator import QAEvaluator

            verdict = QAEvaluator().evaluate_retroactively(
                task_id,
                "",
                otype,
                rec.data,
                employee_name=employee_name,
            )
            hook_qa_finding(
                verdict,
                profile_id=profile_id or data.get("profile_id") or "default",
            )
            self._try_exchange_ingest(
                verdict,
                task_id,
                profile_id or data.get("profile_id"),
                outcome=rec.data,
            )
        except Exception:
            pass
        return rec.to_dict()

    def _try_exchange_ingest(
        self,
        verdict,
        task_id: str,
        profile_id: Optional[str],
        *,
        outcome: Optional[Dict[str, Any]] = None,
    ) -> None:
        if not self.db:
            return
        try:
            from app.services.exchange_service import ExchangeService
            from services.exchange.data_ingestion import ExchangeDataIngestion

            task = ExchangeService._load_task(task_id) or {
                "id": task_id,
                "task_type": verdict.task_type,
                "tenant": profile_id or "default",
            }
            ExchangeDataIngestion(self.db).ingest_after_qa(
                verdict,
                task,
                profile_id=profile_id,
                outcome=outcome,
            )
        except Exception:
            pass

    def record_email_outcome(
        self,
        task_id: str,
        replied: bool,
        meeting_booked: bool,
        days_to_reply: Optional[int] = None,
    ) -> Dict[str, Any]:
        return self.record_outcome(
            task_id,
            "email",
            {
                "replied": replied,
                "meeting_booked": meeting_booked,
                "days_to_reply": days_to_reply,
            },
        )

    def get_employee_performance(self, employee_name: str, days: int = 30) -> Dict[str, Any]:
        return self._tracker.get_employee_performance(employee_name, days).to_dict()

    def get_reputation(self, employee_name: str) -> Dict[str, Any]:
        return {
            "employee_name": employee_name,
            "score": self._reputation.get_score(employee_name),
            "reduce_auto_approve": self._reputation.should_reduce_auto_approve(employee_name),
        }

    def evaluate_task(
        self,
        task_id: str,
        original_output: str,
        task_type: str,
        outcome_data: Optional[dict] = None,
        *,
        employee_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        verdict = self._evaluator.evaluate_retroactively(
            task_id,
            original_output,
            task_type,
            outcome_data,
            employee_name=employee_name,
        )
        return verdict.to_dict()
