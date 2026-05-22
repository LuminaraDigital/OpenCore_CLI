"""Orchestrate weekly intelligence from natural language."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parents[1] / "apps" / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.db.session import init_db
from fastapi.testclient import TestClient
from app.main import app

from services.kanban.goal_orchestrator import parse_goal, resolve_profile_from_goal


def test_parse_allied_health_goal():
    p = parse_goal("Run weekly intelligence for Allied Health client")
    assert p.kind == "weekly_intelligence"
    assert p.profile_id == "allied-health"


def test_resolve_profile():
    assert resolve_profile_from_goal("weekly intel for Allied Health") == "allied-health"


@pytest.fixture
def client():
    init_db()
    with TestClient(app) as c:
        yield c


def test_orchestrate_endpoint(client):
    r = client.post(
        "/kanban/orchestrate",
        json={"goal": "Run weekly intelligence for Allied Health client", "profile_id": "allied-health"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert len(data["task_ids"]) == 4
    assert data.get("swarm_job_id")
