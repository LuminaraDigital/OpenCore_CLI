"""Kanban integration: weekly intel template, dispatcher tick, completion judge."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parents[1] / "apps" / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from fastapi.testclient import TestClient

from app.main import app
from app.db.session import init_db


@pytest.fixture
def client():
    init_db()
    with TestClient(app) as c:
        yield c


def test_weekly_intelligence_template_and_dispatcher(client):
    r = client.post(
        "/kanban/templates/run",
        json={
            "template": "weekly_intelligence",
            "profile_id": "test-client",
            "week": "W20",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["task_ids"]) == 4

    tick = client.post("/kanban/dispatcher/tick")
    assert tick.status_code == 200

    syn_id = data["task_ids"][-1]
    detail = client.get(f"/kanban/tasks/{syn_id}").json()
    # Synthesis depends on parallel tasks — should not be done on first tick
    assert detail["status"] in ("todo", "ready", "running")
    parallel = data["task_ids"][:3]
    assert all(
        client.get(f"/kanban/tasks/{pid}").json()["status"] in ("ready", "running", "todo")
        for pid in parallel
    )


def test_completion_judge_routes_to_approval(client):
    create = client.post(
        "/kanban/tasks",
        json={"title": "Judge integration", "assignee": "content-strategist"},
    )
    task_id = create.json()["task_id"]
    agent_output = (
        "Think: Email draft complete.\n"
        "Act: Submit for Kim review.\n"
        "Metrics: 3 variants, 12% target open rate, segment A/B/C.\n"
        + "Detail line. " * 30
    )
    r = client.post(
        f"/kanban/tasks/{task_id}/complete",
        json={"agent_output": agent_output, "profile_id": "test-client"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body.get("approval_id")
    assert body["verdict"]["routing"] == "approval_inbox"


def test_should_escalate_missed_heartbeats():
    from services.kanban.completion_judge import CompletionJudge
    from services.kanban.kanban_db import KanbanDB, ensure_luminara_board
    import time

    board = ensure_luminara_board()
    db = KanbanDB(board)
    tid = db.create_task(title="Stall test", assignee="analytics-analyst")
    conn = db._write_conn()
    try:
        from hermes_cli import kanban_db as kb

        with kb.write_txn(conn):
            conn.execute(
                "UPDATE tasks SET status='running', started_at=?, last_heartbeat_at=? WHERE id=?",
                (int(time.time()) - 3600, int(time.time()) - 2000, tid),
            )
    finally:
        conn.close()

    judge = CompletionJudge()
    assert judge.should_escalate(tid, board=board) is True
