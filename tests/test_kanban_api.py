"""Kanban REST API smoke tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_BACKEND = Path(__file__).resolve().parents[1] / "apps" / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.main import app  # noqa: E402


@pytest.fixture
def client():
    from app.db.session import init_db

    init_db()
    with TestClient(app) as c:
        yield c


def test_kanban_boards_and_stats(client):
    r = client.get("/kanban/boards")
    assert r.status_code == 200
    boards = r.json()["boards"]
    assert isinstance(boards, list)
    assert any(b.get("slug") == "luminara-marketing-ops" for b in boards)

    r2 = client.get("/kanban/boards/luminara-marketing-ops/stats")
    assert r2.status_code == 200
    stats = r2.json()
    assert "by_status" in stats or "board" in stats


def test_kanban_task_crud(client):
    create = client.post(
        "/kanban/tasks",
        json={
            "title": "API test task",
            "body": "Created from test_kanban_api",
            "assignee": "content-strategist",
            "priority": 2,
            "tenant": "test-client",
            "task_type": "email_draft",
        },
    )
    assert create.status_code == 200
    task_id = create.json()["task_id"]
    assert task_id

    detail = client.get(f"/kanban/tasks/{task_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["title"] == "API test task"
    assert "comments" in body
    assert "events" in body

    patch = client.patch(
        f"/kanban/tasks/{task_id}",
        json={"title": "API test task (updated)", "priority": 3},
    )
    assert patch.status_code == 200

    listed = client.get("/kanban/tasks", params={"assignee": "content-strategist"})
    assert listed.status_code == 200
    ids = [t["id"] for t in listed.json()["tasks"]]
    assert task_id in ids


def test_kanban_complete_routes_to_approval(client):
    create = client.post(
        "/kanban/tasks",
        json={
            "title": "Approval flow test",
            "assignee": "marketing-manager",
        },
    )
    task_id = create.json()["task_id"]
    agent_output = (
        "Think: Draft is complete with ICP and CTA.\n"
        "Act: Submit weekly outreach email for Kim review.\n"
        "Details: 3 segments, 12% open rate target, send Tuesday 9am AEST.\n"
        "Lorem ipsum " * 20
    )
    r = client.post(
        f"/kanban/tasks/{task_id}/complete",
        json={"agent_output": agent_output, "profile_id": "default"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data.get("approval_id")
    verdict = data.get("verdict") or data.get("consensus") or {}
    if "routing" in verdict:
        assert verdict["routing"] == "approval_inbox"
    else:
        assert verdict.get("final_verdict") in ("approved", "needs_review")

    task = client.get(f"/kanban/tasks/{task_id}").json()
    assert task["status"] == "blocked"


def test_dispatcher_status(client):
    r = client.get("/kanban/dispatcher/status")
    assert r.status_code == 200
    assert "running" in r.json()
