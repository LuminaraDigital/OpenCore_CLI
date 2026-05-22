"""Multi-party validation consensus integration tests."""

from __future__ import annotations

import asyncio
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

from services.validation.models import ValidatorVerdict
from services.validation.multi_validator import MultiPartyValidator
from services.validation.consensus_calculator import ConsensusCalculator


COLD_EMAIL_OUTPUT = """
Think: Cold email is complete with ICP hook, proof point, and clear CTA.
Act: Submit for multi-party validation and human sign-off.

Subject: Allied Health — reduce no-shows before flu season

Hi Dr. Chen,

Allied Health Melbourne saw 18% fewer no-shows after we automated SMS reminders
tied to your HotDoc calendar — similar clinics in Footscray hit 22% within 6 weeks.

Would a 15-minute call Tuesday 9am AEST work to map this to your current recall list?

Best,
Luminara Digital
""".strip()


@pytest.fixture
def mock_peer_a_review(monkeypatch):
    from services.kanban.completion_judge import CompletionJudge, JudgeVerdict

    def _primary(self, task_id, agent_output, task_body, *, mock=False):
        return JudgeVerdict(
            complete=True,
            confidence=0.88,
            reason="Primary validator approves deliverable quality.",
            recommended_action="approve",
            routing="approval_inbox",
        )

    monkeypatch.setattr(CompletionJudge, "evaluate", _primary)

    def _review(agent_output: str, task_body: str) -> ValidatorVerdict:
        return ValidatorVerdict(
            validator_role="peer_a_client",
            complete=True,
            quality_score=0.58,
            reasoning="The client-perspective validator flagged this email as slightly generic.",
            recommended_action="review",
            model_used="mock",
        )

    monkeypatch.setattr(
        "services.validation.multi_validator._mock_peer_a",
        _review,
    )


def test_two_of_three_approve_consensus_and_credits(mock_peer_a_review):
    validator = MultiPartyValidator()
    consensus = asyncio.run(
        validator.validate(
        "task-cold-email-1",
        COLD_EMAIL_OUTPUT,
        "Draft cold email for Allied Health prospect",
        "cold_email",
        assignee="ads-manager",
        mock=True,
        )
    )

    assert 0.6 <= consensus.consensus_score <= 0.75
    assert consensus.final_verdict == "approved"
    assert consensus.luma_credits_awarded == int(100 * 0.8)


def test_consensus_calculator_dissent_summary():
    calc = ConsensusCalculator()
    verdicts = [
        ValidatorVerdict("primary", True, 0.9, "Ready", "approve", "m1"),
        ValidatorVerdict("peer_a", True, 0.4, "Too generic", "review", "m2"),
        ValidatorVerdict("peer_b", True, 0.85, "Strong CTA", "approve", "m3"),
    ]
    result = calc.calculate(verdicts, task_type="cold_email")
    assert result.final_verdict == "approved"
    assert result.consensus_score == pytest.approx(0.67, abs=0.05)
    summary = calc.generate_dissent_summary(verdicts)
    assert "generic" in summary.lower() or "40%" in summary


@pytest.fixture
def api_client():
    from app.db.session import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    init_db()
    os.environ["LUMINARA_VALIDATION_MOCK"] = "1"
    with TestClient(app) as c:
        yield c


def test_validation_api_routes_to_approval(mock_peer_a_review, api_client, monkeypatch):
    create = api_client.post(
        "/kanban/tasks",
        json={
            "title": "Cold email validation test",
            "body": "Draft cold email for Allied Health",
            "task_type": "cold_email",
            "assignee": "ads-manager",
        },
    )
    assert create.status_code == 200
    task_id = create.json()["task_id"]

    r = api_client.post(
        f"/validation/validate/{task_id}",
        json={
            "agent_output": COLD_EMAIL_OUTPUT,
            "task_type": "cold_email",
            "mock": True,
        },
    )
    assert r.status_code == 200
    data = r.json()
    consensus = data["consensus"]
    assert consensus["final_verdict"] == "approved"
    assert consensus["luma_credits_awarded"] == 80
    assert data.get("approval_id")

    task = api_client.get(f"/kanban/tasks/{task_id}").json()
    assert task["status"] == "blocked"

    hist = api_client.get(f"/validation/history/{task_id}")
    assert hist.status_code == 200
    assert len(hist.json()["history"]) >= 1
