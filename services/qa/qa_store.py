"""Persist QA audit runs, results, and query helpers."""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from services.qa.drift_detector import QualityDriftDetector
from services.qa.models import AuditReport, DriftReport, QAVerdict


def save_audit_run(
    db_session,
    report: AuditReport,
    verdicts: List[QAVerdict],
    *,
    employee_alignments: Dict[str, float],
) -> None:
    from app.db.models import QAAuditResult, QAAuditRun

    run = QAAuditRun(
        id=report.run_id,
        week_iso=report.week_iso,
        sampled_count=report.sampled_count,
        avg_alignment=report.avg_alignment,
        flagged_employees=json.dumps(report.flagged_employees),
        markdown=report.markdown,
        approval_id=report.approval_id,
    )
    db_session.add(run)

    for v in verdicts:
        row = QAAuditResult(
            id=str(uuid.uuid4()),
            run_id=report.run_id,
            task_id=v.task_id,
            employee_name=v.employee_name or "",
            task_type=v.task_type,
            qa_score=v.qa_score,
            original_alignment=v.original_validator_alignment,
            outcome_informed=1 if v.outcome_informed else 0,
            drift_signal=v.drift_signal,
            recommended_action=v.recommended_action,
            findings_json=json.dumps(v.findings),
        )
        db_session.add(row)

    db_session.commit()


def load_recent_qa_scores(employee_name: str, limit: int = 20) -> List[float]:
    try:
        from app.db.session import session_scope
        from app.db.models import QAAuditResult
        from sqlalchemy import select

        with session_scope() as db:
            rows = (
                db.execute(
                    select(QAAuditResult)
                    .where(QAAuditResult.employee_name == employee_name)
                    .order_by(QAAuditResult.created_at.desc())
                    .limit(limit)
                )
                .scalars()
                .all()
            )
            return [float(r.qa_score) for r in reversed(rows)]
    except Exception:
        return []


def get_run(db_session, run_id: str) -> Optional[Dict[str, Any]]:
    from app.db.models import QAAuditResult, QAAuditRun

    run = db_session.get(QAAuditRun, run_id)
    if not run:
        return None
    results = db_session.query(QAAuditResult).filter(QAAuditResult.run_id == run_id).all()
    return {
        "run": _run_dict(run),
        "results": [_result_dict(r) for r in results],
    }


def _run_dict(run) -> Dict[str, Any]:
    return {
        "run_id": run.id,
        "week_iso": run.week_iso,
        "sampled_count": run.sampled_count,
        "avg_alignment": run.avg_alignment,
        "flagged_employees": json.loads(run.flagged_employees or "[]"),
        "markdown": run.markdown,
        "approval_id": run.approval_id,
        "created_at": run.created_at.isoformat() if run.created_at else None,
    }


def _result_dict(r) -> Dict[str, Any]:
    return {
        "task_id": r.task_id,
        "employee_name": r.employee_name,
        "task_type": r.task_type,
        "qa_score": r.qa_score,
        "original_alignment": r.original_alignment,
        "outcome_informed": bool(r.outcome_informed),
        "recommended_action": r.recommended_action,
        "findings": json.loads(r.findings_json or "[]"),
        "drift_signal": r.drift_signal,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def get_latest_audit(db_session) -> Optional[Dict[str, Any]]:
    from app.db.models import QAAuditResult, QAAuditRun

    run = (
        db_session.query(QAAuditRun)
        .order_by(QAAuditRun.created_at.desc())
        .first()
    )
    if not run:
        return None
    results = (
        db_session.query(QAAuditResult)
        .filter(QAAuditResult.run_id == run.id)
        .order_by(QAAuditResult.created_at.desc())
        .limit(50)
        .all()
    )
    return {"run": _run_dict(run), "results": [_result_dict(r) for r in results]}


def list_audit_history(db_session, limit: int = 20) -> List[Dict[str, Any]]:
    from app.db.models import QAAuditRun

    runs = (
        db_session.query(QAAuditRun)
        .order_by(QAAuditRun.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_run_dict(r) for r in runs]


def list_recent_findings(db_session, limit: int = 25) -> List[Dict[str, Any]]:
    from app.db.models import QAAuditResult

    rows = (
        db_session.query(QAAuditResult)
        .order_by(QAAuditResult.created_at.desc())
        .limit(limit)
        .all()
    )
    out = []
    for r in rows:
        findings = json.loads(r.findings_json or "[]")
        out.append(
            {
                "task_id": r.task_id,
                "employee_name": r.employee_name,
                "task_type": r.task_type,
                "qa_score": r.qa_score,
                "finding": findings[0] if findings else "",
                "recommended_action": r.recommended_action,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )
    return out


def get_drift_for_all(db_session=None) -> List[Dict[str, Any]]:
    from services.swarms.soul_manager import EMPLOYEE_NAMES

    det = QualityDriftDetector()
    out = []
    for emp in EMPLOYEE_NAMES:
        scores = load_recent_qa_scores(emp, limit=14)
        if len(scores) < 4:
            rep = _reputation_score(emp)
            out.append(
                {
                    "employee_name": emp,
                    "drift_type": "stable",
                    "magnitude": 0.0,
                    "avg_qa_score": rep,
                    "quality_score": rep,
                    "trigger_actions": [],
                }
            )
            continue
        report = det.detect_drift(emp, scores)
        avg = sum(scores) / len(scores)
        out.append(
            {
                "employee_name": emp,
                "drift_type": report.drift_type,
                "magnitude": report.magnitude,
                "avg_qa_score": round(avg, 3),
                "quality_score": round(avg, 3),
                "trigger_actions": report.trigger_actions,
            }
        )
    return out


def get_drift_for_employee(db_session, employee_name: str) -> Dict[str, Any]:  # noqa: ARG001
    scores = load_recent_qa_scores(employee_name, limit=20)
    report = QualityDriftDetector().detect_drift(employee_name, scores or [0.75] * 4)
    return {
        "employee_name": employee_name,
        "recent_scores": scores,
        "drift": report.to_dict(),
        "quality_score": round(sum(scores) / len(scores), 3) if scores else _reputation_score(employee_name),
    }


def _reputation_score(employee_name: str) -> float:
    from services.reputation_service import ReputationService

    return ReputationService().get_score(employee_name)


def quality_trend(
    db_session,
    *,
    days: int = 30,
) -> List[Dict[str, Any]]:
    """Per-employee daily avg qa_score for charting."""
    from app.db.models import QAAuditResult

    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db_session.query(QAAuditResult)
        .filter(QAAuditResult.created_at >= since)
        .order_by(QAAuditResult.created_at.asc())
        .all()
    )
    buckets: Dict[str, Dict[str, List[float]]] = {}
    for r in rows:
        day = r.created_at.strftime("%Y-%m-%d") if r.created_at else "unknown"
        emp = r.employee_name or "unknown"
        buckets.setdefault(day, {}).setdefault(emp, []).append(float(r.qa_score))

    series: List[Dict[str, Any]] = []
    for day in sorted(buckets.keys()):
        point: Dict[str, Any] = {"date": day}
        for emp, vals in buckets[day].items():
            point[emp] = round(sum(vals) / len(vals), 3)
        series.append(point)
    return series


def export_csv(db_session, *, days: int = 90) -> str:
    from app.db.models import QAAuditResult

    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db_session.query(QAAuditResult)
        .filter(QAAuditResult.created_at >= since)
        .order_by(QAAuditResult.created_at.desc())
        .all()
    )
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "created_at",
            "task_id",
            "employee_name",
            "task_type",
            "qa_score",
            "alignment",
            "outcome_informed",
            "recommended_action",
            "findings",
        ]
    )
    for r in rows:
        w.writerow(
            [
                r.created_at.isoformat() if r.created_at else "",
                r.task_id,
                r.employee_name,
                r.task_type,
                r.qa_score,
                r.original_alignment,
                r.outcome_informed,
                r.recommended_action,
                json.loads(r.findings_json or "[]"),
            ]
        )
    return buf.getvalue()
