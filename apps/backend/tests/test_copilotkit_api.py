"""CopilotKit AG-UI bridge smoke tests."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_copilotkit_state(client):
    r = client.get("/copilotkit/state")
    assert r.status_code == 200
    data = r.json()
    assert "agentStatus" in data


def test_copilotkit_action_response_unknown(client):
    r = client.post(
        "/copilotkit/action-response",
        json={"actionId": "missing-id", "decision": "APPROVED"},
    )
    assert r.status_code == 404


def test_copilotkit_demo_stream(client):
    r = client.post(
        "/copilotkit?demo=1",
        json={"messages": [{"role": "user", "content": "demo"}]},
    )
    assert r.status_code == 200
    assert "text/event-stream" in r.headers.get("content-type", "")
    body = r.text
    assert "RUN_STARTED" in body
    assert "showLeadCard" in body or "TOOL_CALL_START" in body
