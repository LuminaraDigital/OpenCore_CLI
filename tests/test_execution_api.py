"""Execution API smoke tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_claw_status_endpoint():
    client = TestClient(app)
    r = client.get("/execution/claw/status")
    assert r.status_code == 200
    data = r.json()
    assert "present" in data
    assert "active_sessions" in data


def test_claw_prompt_job():
    client = TestClient(app)
    r = client.post(
        "/execution/claw/prompt",
        json={"prompt": "ICP research test", "model": "luminara-brain-fast"},
    )
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    import time

    for _ in range(50):
        j = client.get(f"/execution/claw/job/{job_id}").json()
        if j["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)
    assert j["status"] == "completed"
    assert j.get("result")
