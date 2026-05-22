"""Weekly random QA audit — sample completed tasks and compare to validation."""

from __future__ import annotations

import logging
import os
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.kanban.kanban_db import KanbanDB
from services.kanban.luminara_config import DEFAULT_BOARD_SLUG
from services.qa.drift_detector import QualityDriftDetector
from services.qa.models import AuditReport, QAVerdict
from services.qa.performance_tracker import PerformanceTracker
from services.qa.qa_evaluator import QAEvaluator
from services.qa.qa_store import load_recent_qa_scores, save_audit_run
from services.qa.soul_updater import SoulUpdater
from services.reputation_service import ReputationService

logger = logging.getLogger(__name__)

ALIGNMENT_FLAG_THRESHOLD = 0.70


def _iso_week(dt: datetime) -> str:
    return f"{dt.isocalendar().year}-W{dt.isocalendar().week:02d}"


def _week_start(dt: datetime) -> datetime:
    start = dt - timedelta(days=dt.weekday())
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


def load_task_output(task: Dict[str, Any]) -> str:
    if task.get("result"):
        return str(task["result"])
    wp = task.get("workspace_path")
    if not wp:
        return ""
    p = Path(wp)
    if not p.exists():
        return ""
    for name in ("output.md", "result.md", "deliverable.md", "README.md"):
        candidate = p / name
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="replace")
    if p.is_dir():
        chunks = []
        for f in sorted(p.glob("**/*.md"))[:8]:
            try:
                chunks.append(f.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
        return "\n\n".join(chunks)
    if p.is_file():
        return p.read_text(encoding="utf-8", errors="replace")
    return ""


def _infer_task_type(task: Dict[str, Any]) -> str:
    if task.get("task_type"):
        return task["task_type"]
    text = f"{task.get('title', '')} {task.get('body', '')}".lower()
    if "cold email" in text or "outreach" in text:
        return "cold_email"
    if "seo" in text:
        return "seo_audit"
    if "ads" in text:
        return "ads_audit"
    if "weekly" in text or "report" in text:
        return "weekly_report"
    return "content"


class AuditScheduler:
    def __init__(self) -> None:
        self._evaluator = QAEvaluator()
        self._drift = QualityDriftDetector()
        self._soul = SoulUpdater()
        self._reputation = ReputationService()
        self._outcomes = PerformanceTracker()

    def run_weekly_audit(self, db_session=None) -> AuditReport:
        now = datetime.now(timezone.utc)
        week = _iso_week(now)
        seed = int(now.isocalendar().week) + int(now.isocalendar().year) * 100
        rng = random.Random(seed)

        board = DEFAULT_BOARD_SLUG
        db = KanbanDB(board)
        week_start_ts = int(_week_start(now).timestamp())
        done = db.get_tasks(status="done", limit=500)
        completed_this_week = [
            t
            for t in done
            if t.get("completed_at") and int(t["completed_at"]) >= week_start_ts
        ]

        n = len(completed_this_week)
        sample_size = max(3, min(20, max(1, int(n * 0.10)))) if n else 0
        if n == 0:
            return self._empty_report(week, db_session)

        sample = rng.sample(completed_this_week, min(sample_size, n))
        verdicts: List[QAVerdict] = []
        by_employee: Dict[str, List[float]] = {}

        for task in sample:
            output = load_task_output(task)
            if not output.strip():
                continue
            tt = _infer_task_type(task)
            employee = task.get("assignee") or "unknown"
            outcome_rec = self._outcomes.get_outcome(task["id"])
            verdict = self._evaluator.evaluate_retroactively(
                task["id"],
                output,
                tt,
                outcome_rec.data if outcome_rec else None,
                employee_name=employee,
            )
            verdicts.append(verdict)
            by_employee.setdefault(employee, []).append(verdict.original_validator_alignment)
            self._reputation.record_qa_signal(
                employee,
                alignment=verdict.original_validator_alignment,
                qa_score=verdict.qa_score,
                outcome_positive=(
                    outcome_rec.data.get("positive") if outcome_rec else None
                ),
            )

        employee_alignments = {
            emp: sum(vals) / len(vals) if vals else 0.0 for emp, vals in by_employee.items()
        }
        flagged = [
            emp for emp, align in employee_alignments.items() if align < ALIGNMENT_FLAG_THRESHOLD
        ]

        avg_alignment = (
            sum(v.original_validator_alignment for v in verdicts) / len(verdicts)
            if verdicts
            else 0.0
        )

        drift_actions: List[str] = []
        for emp in set(v.employee_name for v in verdicts if v.employee_name):
            scores = load_recent_qa_scores(emp, limit=14)
            if not scores:
                scores = [v.qa_score for v in verdicts if v.employee_name == emp]
            report = self._drift.detect_drift(emp, scores)
            if report.drift_type != "stable":
                emp_findings = [v for v in verdicts if v.employee_name == emp]
                self._soul.update_soul_from_qa(emp, report, emp_findings)
                drift_actions.append(f"{emp}: {report.drift_type}")

        run_id = str(uuid.uuid4())
        markdown = self._render_report(
            week, verdicts, employee_alignments, flagged, drift_actions
        )
        approval_id = None
        if db_session is not None:
            approval_id = self._route_to_approval(
                db_session, week, markdown, run_id, flagged, avg_alignment
            )

        report = AuditReport(
            run_id=run_id,
            week_iso=week,
            sampled_count=len(verdicts),
            avg_alignment=round(avg_alignment, 3),
            flagged_employees=flagged,
            markdown=markdown,
            approval_id=approval_id,
        )

        if db_session is not None and verdicts:
            try:
                save_audit_run(
                    db_session,
                    report,
                    verdicts,
                    employee_alignments=employee_alignments,
                )
            except Exception as exc:
                logger.warning("QA audit DB save failed: %s", exc)

        return report

    def _empty_report(self, week: str, db_session) -> AuditReport:
        md = f"# QA Weekly Audit — {week}\n\nNo completed tasks this week to sample.\n"
        return AuditReport(
            run_id=str(uuid.uuid4()),
            week_iso=week,
            sampled_count=0,
            avg_alignment=0.0,
            flagged_employees=[],
            markdown=md,
        )

    def _render_report(
        self,
        week: str,
        verdicts: List[QAVerdict],
        alignments: Dict[str, float],
        flagged: List[str],
        drift_actions: List[str],
    ) -> str:
        avg_line = (
            f"**Average validator alignment:** "
            f"{sum(v.original_validator_alignment for v in verdicts) / len(verdicts):.0%}"
            if verdicts
            else "**Average validator alignment:** n/a"
        )
        lines = [
            f"# QA Weekly Audit — {week}",
            "",
            f"**Sampled tasks:** {len(verdicts)}",
            avg_line,
            "",
            "## Employee alignment",
            "",
        ]
        for emp, align in sorted(alignments.items()):
            flag = " ⚠️" if emp in flagged else ""
            lines.append(f"- **{emp}:** {align:.0%}{flag}")
        if flagged:
            lines.append("")
            lines.append(
                f"**Flagged (<{ALIGNMENT_FLAG_THRESHOLD:.0%} alignment):** {', '.join(flagged)}"
            )
        if drift_actions:
            lines.append("")
            lines.append("## Drift actions taken")
            for a in drift_actions:
                lines.append(f"- {a}")
        lines.append("")
        lines.append("## Sample findings")
        for v in verdicts[:10]:
            lines.append(
                f"- `{v.task_id}` ({v.employee_name}): QA {v.qa_score:.0%}, "
                f"alignment {v.original_validator_alignment:.0%}"
                + (" — outcome-informed" if v.outcome_informed else "")
            )
            for f in v.findings[:2]:
                lines.append(f"  - {f}")
        return "\n".join(lines)

    def _route_to_approval(
        self,
        db_session,
        week: str,
        markdown: str,
        run_id: str,
        flagged: List[str],
        avg_alignment: float,
    ) -> Optional[str]:
        from app.services.approval_service import ApprovalService

        risk = "HIGH" if flagged else "MEDIUM"
        row = ApprovalService(db_session).create_approval(
            "QA_WEEKLY_REPORT",
            f"QA Audit Report — {week}",
            markdown[:4000],
            {
                "run_id": run_id,
                "week_iso": week,
                "flagged_employees": flagged,
                "avg_alignment": avg_alignment,
                "report_md": markdown,
            },
            profile_id="default",
            employee_name="marketing-manager",
            risk_level=risk,
        )
        return row.id
