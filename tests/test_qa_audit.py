"""QA audit pipeline integration tests."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_BACKEND = _REPO / "apps" / "backend"
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

os.environ["LUMINARA_QA_MOCK"] = "1"

from hermes_constants import get_hermes_home

from services.qa.drift_detector import QualityDriftDetector
from services.qa.models import OutcomeRecord
from services.qa.performance_tracker import PerformanceTracker
from services.qa.qa_evaluator import QAEvaluator
from services.qa.soul_updater import CORRECTIVE_SECTION, SoulUpdater
from services.reputation_service import ReputationService
from services.swarms.soul_manager import soul_path, ensure_agent_identities


COLD_EMAIL = (
    "Think: Complete cold email with proof and CTA.\n"
    "Act: Send for review.\n"
    "Subject: Allied Health — reduce no-shows\n"
    "Hi Dr. Chen, Melbourne clinics cut no-shows 18% with SMS recalls. "
    "Book 15 min Tuesday 9am AEST?\n"
)


def test_outcome_informed_false_positive_email():
    ev = QAEvaluator()
    verdict = ev.evaluate_retroactively(
        "task-email-1",
        COLD_EMAIL,
        "cold_email",
        {"replied": False, "meeting_booked": False, "positive": False},
    )
    assert verdict.outcome_informed is True
    assert verdict.qa_score < 0.5
    assert any("no reply" in f.lower() or "false positive" in f.lower() for f in verdict.findings)


def test_qa_evaluator_mock_cold_email_score():
    ev = QAEvaluator()
    verdict = ev.evaluate_retroactively(
        "task-cold-2",
        COLD_EMAIL,
        "cold_email",
        None,
    )
    assert verdict.qa_score >= 0.75
    assert verdict.outcome_informed is False


def test_drift_triggers_soul_corrective(tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    ensure_agent_identities(home)

    det = QualityDriftDetector()
    scores = [0.82, 0.81, 0.80, 0.79, 0.62, 0.60, 0.58, 0.55]
    report = det.detect_drift("lead-gen-specialist", scores)
    assert report.drift_type == "declining"

    SoulUpdater().update_soul_from_qa("lead-gen-specialist", report, [])
    text = soul_path("lead-gen-specialist").read_text(encoding="utf-8")
    assert CORRECTIVE_SECTION in text
    assert "Weekly QA" in text
    assert text.index(CORRECTIVE_SECTION) < text.find("## Learned Patterns")


def test_update_soul_from_outcome_positive_and_negative(tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    ensure_agent_identities(home)

    emp = "ads-manager"
    updater = SoulUpdater()

    neg = OutcomeRecord("t-neg", "email", {"positive": False, "replied": False})
    updater.update_soul_from_outcome(emp, "t-neg", neg)
    text = soul_path(emp).read_text(encoding="utf-8")
    assert "Anti-pattern" in text
    assert "t-neg" in text

    pos = OutcomeRecord("t-pos", "email", {"positive": True, "replied": True})
    updater.update_soul_from_outcome(emp, "t-pos", pos)
    text2 = soul_path(emp).read_text(encoding="utf-8")
    anti_idx = text2.index("Anti-pattern")
    worked_idx = text2.index("What worked")
    assert worked_idx < anti_idx

    updates = updater.list_recent_updates(emp, limit=5)
    assert len(updates) >= 2


def test_performance_email_updates_summary(tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))

    tracker = PerformanceTracker()
    tracker.record_email_outcome("perf-t1", replied=True, meeting_booked=False, days_to_reply=1)
    tracker.record_email_outcome("perf-t2", replied=False, meeting_booked=False)

    summary = tracker.get_employee_performance("ads-manager", days=30)
    assert summary.employee_name == "ads-manager"
    assert 0.0 <= summary.outcome_positive_rate <= 1.0


def test_reputation_decay_and_forward_credits():
    rep = ReputationService()
    rep.record_qa_signal("ads-manager", alignment=0.9, qa_score=0.85)
    assert 0.5 <= rep.get_score("ads-manager") <= 1.0
    assert rep.apply_forward_credit_adjustment("ads-manager", alignment=0.9) == 10


@pytest.fixture
def api_client():
    from app.db.session import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    init_db()
    with TestClient(app) as c:
        yield c


def test_qa_weekly_audit_api(api_client, monkeypatch):
    from services.qa import audit_scheduler as sched_mod

    def fake_done_tasks(self, **kwargs):
        if kwargs.get("status") == "done":
            return [
                {
                    "id": f"qa-task-{i}",
                    "title": "Cold email draft",
                    "body": "outreach",
                    "assignee": "lead-gen-specialist",
                    "task_type": "cold_email",
                    "completed_at": 9999999999,
                    "result": COLD_EMAIL,
                }
                for i in range(5)
            ]
        return []

    monkeypatch.setattr(sched_mod.KanbanDB, "get_tasks", fake_done_tasks)

    r = api_client.post("/qa/audit/run")
    assert r.status_code == 200
    data = r.json()
    assert data["sampled_count"] >= 3

    latest = api_client.get("/qa/audit/latest")
    assert latest.status_code == 200

    drift = api_client.get("/qa/drift")
    assert drift.status_code == 200
    assert len(drift.json()["employees"]) == 7


def test_record_outcome_api(api_client, tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    ensure_agent_identities(home)

    r = api_client.post(
        "/qa/outcome/t-api-1",
        json={
            "outcome_type": "email",
            "data": {"replied": True, "meeting_booked": False, "days_to_reply": 2},
            "employee_name": "content-strategist",
        },
    )
    assert r.status_code == 200
    soul = soul_path("content-strategist").read_text(encoding="utf-8")
    assert CORRECTIVE_SECTION in soul
    assert "What worked" in soul
