"""Detect quality drift in employee agent outputs."""

from __future__ import annotations

import statistics
from typing import List

from services.qa.models import DriftReport, DriftType


class QualityDriftDetector:
    def detect_drift(self, employee_name: str, recent_qa_scores: List[float]) -> DriftReport:
        if len(recent_qa_scores) < 4:
            return DriftReport(
                employee_name=employee_name,
                drift_type="stable",
                magnitude=0.0,
                trigger_actions=[],
            )

        mid = len(recent_qa_scores) // 2
        prior = recent_qa_scores[:mid]
        current = recent_qa_scores[mid:]
        prior_avg = sum(prior) / len(prior)
        current_avg = sum(current) / len(current)
        delta = current_avg - prior_avg
        magnitude = abs(delta)

        try:
            std = statistics.pstdev(recent_qa_scores)
        except statistics.StatisticsError:
            std = 0.0

        if std > 0.2:
            return DriftReport(
                employee_name=employee_name,
                drift_type="inconsistent",
                magnitude=std,
                trigger_actions=[
                    "flag_for_prompt_review",
                    "reduce_auto_approve_eligibility",
                ],
            )

        if delta < -0.15:
            return DriftReport(
                employee_name=employee_name,
                drift_type="declining",
                magnitude=magnitude,
                trigger_actions=[
                    "append_soul_warning",
                    "increase_validation_threshold",
                    "notify_dashboard",
                ],
            )

        if delta > 0.10:
            return DriftReport(
                employee_name=employee_name,
                drift_type="improving",
                magnitude=magnitude,
                trigger_actions=[
                    "append_soul_positive_note",
                    "consider_tier_upgrade",
                ],
            )

        return DriftReport(
            employee_name=employee_name,
            drift_type="stable",
            magnitude=magnitude,
            trigger_actions=[],
        )
