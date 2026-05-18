"""Unit tests for agent.task_brain (Task Brain)."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from agent.task_brain import HeartbeatMonitor, TaskBrain


@pytest.fixture
def brain(tmp_path: Path) -> TaskBrain:
    return TaskBrain(db_path=tmp_path / "opencore_tasks.db")


def test_register_start_complete(brain: TaskBrain) -> None:
    task_id = brain.register_task("background", "test job")
    row = brain.get_task(task_id)
    assert row is not None
    assert row["status"] == "pending"
    assert row["type"] == "background"
    assert row["name"] == "test job"

    brain.start_task(task_id)
    row = brain.get_task(task_id)
    assert row["status"] == "running"
    assert row["started_at"]
    assert row["last_heartbeat"]

    brain.complete_task(task_id, result={"ok": True}, cost_usd=0.42)
    row = brain.get_task(task_id)
    assert row["status"] == "completed"
    assert row["result"] == {"ok": True}
    assert row["cost_usd"] == pytest.approx(0.42)
    assert row["completed_at"]


def test_fail_task(brain: TaskBrain) -> None:
    task_id = brain.register_task("cron", "failing cron")
    brain.start_task(task_id)
    brain.fail_task(task_id, "boom")
    row = brain.get_task(task_id)
    assert row["status"] == "failed"
    assert row["error"] == "boom"


def test_list_tasks_filters(brain: TaskBrain) -> None:
    a = brain.register_task("cron", "a")
    b = brain.register_task("subagent", "b")
    brain.start_task(b)
    rows = brain.list_tasks(status="pending", task_type="cron")
    assert len(rows) == 1
    assert rows[0]["id"] == a


def test_stalled_recovery(brain: TaskBrain) -> None:
    task_id = brain.register_task("acp", "stale")
    brain.start_task(task_id)
    stale = (
        datetime.now(timezone.utc) - timedelta(seconds=300)
    ).replace(microsecond=0).isoformat()
    with brain._connect() as conn:
        conn.execute(
            "UPDATE opencore_tasks SET last_heartbeat = ? WHERE id = ?",
            (stale, task_id),
        )
        conn.commit()

    stalled = brain.get_stalled_tasks(timeout_seconds=120)
    assert any(t["id"] == task_id for t in stalled)

    recovered = brain.recover_stalled_tasks(timeout_seconds=120)
    assert task_id in recovered
    row = brain.get_task(task_id)
    assert row["status"] == "failed"
    assert row["error"] == "stalled"


def test_cancel_task(brain: TaskBrain) -> None:
    task_id = brain.register_task("background", "cancel me")
    assert brain.cancel_task(task_id) is True
    assert brain.get_task(task_id)["status"] == "cancelled"

    done = brain.register_task("background", "done")
    brain.start_task(done)
    brain.complete_task(done, result=None)
    assert brain.cancel_task(done) is False


def test_heartbeat_monitor_recovers(brain: TaskBrain) -> None:
    task_id = brain.register_task("background", "monitor")
    brain.start_task(task_id)
    stale = (
        datetime.now(timezone.utc) - timedelta(seconds=300)
    ).replace(microsecond=0).isoformat()
    with brain._connect() as conn:
        conn.execute(
            "UPDATE opencore_tasks SET last_heartbeat = ? WHERE id = ?",
            (stale, task_id),
        )
        conn.commit()

    monitor = HeartbeatMonitor(brain, interval_seconds=1.0, stall_timeout_seconds=60)
    monitor.start()
    time.sleep(0.15)
    monitor.stop()

    assert brain.get_task(task_id)["status"] == "failed"
