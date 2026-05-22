"""QA domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

DriftType = Literal["declining", "improving", "inconsistent", "stable"]
DriftSignal = Literal["improving", "stable", "declining"]
QAAction = Literal["no_action", "update_soul", "update_prompt", "flag_for_review"]


@dataclass
class QAVerdict:
    task_id: str
    qa_score: float
    original_validator_alignment: float
    outcome_informed: bool
    drift_signal: Optional[DriftSignal]
    recommended_action: QAAction
    findings: List[str] = field(default_factory=list)
    task_type: str = "content"
    employee_name: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "qa_score": self.qa_score,
            "original_validator_alignment": self.original_validator_alignment,
            "outcome_informed": self.outcome_informed,
            "drift_signal": self.drift_signal,
            "recommended_action": self.recommended_action,
            "findings": self.findings,
            "task_type": self.task_type,
            "employee_name": self.employee_name,
        }


@dataclass
class OutcomeRecord:
    task_id: str
    outcome_type: str
    data: Dict[str, Any]
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "outcome_type": self.outcome_type,
            "data": self.data,
            "recorded_at": self.recorded_at.isoformat(),
        }


@dataclass
class PerformanceSummary:
    employee_name: str
    tasks_with_outcomes: int
    avg_quality_score: float
    outcome_positive_rate: float
    best_performing_task_types: List[str]
    declining_task_types: List[str]
    recommended_soul_updates: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "employee_name": self.employee_name,
            "tasks_with_outcomes": self.tasks_with_outcomes,
            "avg_quality_score": self.avg_quality_score,
            "outcome_positive_rate": self.outcome_positive_rate,
            "best_performing_task_types": self.best_performing_task_types,
            "declining_task_types": self.declining_task_types,
            "recommended_soul_updates": self.recommended_soul_updates,
        }


@dataclass
class DriftReport:
    employee_name: str
    drift_type: DriftType
    magnitude: float
    trigger_actions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "employee_name": self.employee_name,
            "drift_type": self.drift_type,
            "magnitude": self.magnitude,
            "trigger_actions": self.trigger_actions,
        }


@dataclass
class AuditReport:
    run_id: str
    week_iso: str
    sampled_count: int
    avg_alignment: float
    flagged_employees: List[str]
    markdown: str
    approval_id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "week_iso": self.week_iso,
            "sampled_count": self.sampled_count,
            "avg_alignment": self.avg_alignment,
            "flagged_employees": self.flagged_employees,
            "markdown": self.markdown,
            "approval_id": self.approval_id,
            "created_at": self.created_at.isoformat(),
        }
