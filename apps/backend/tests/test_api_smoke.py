"""Smoke tests for Luminara Desktop API."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    home = tmp_path_factory.mktemp("luminara_backend")
    os.environ["HERMES_HOME"] = str(home)
    os.environ["LUMINARA_HOME"] = str(home)
    from app.main import app

    with TestClient(app) as c:
        yield c


def test_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"
    assert "ollama" in data


def test_health_full(client: TestClient):
    r = client.get("/health/full")
    assert r.status_code == 200
    assert "hermes" in r.json()


def test_bootstrap_and_setup_status(client: TestClient):
    r = client.post("/setup/bootstrap", json={"force": False})
    assert r.status_code == 200
    assert r.json()["success"] is True
    status = client.get("/setup/status")
    assert status.status_code == 200
    assert 0 <= status.json()["completion_percent"] <= 100


def test_approvals_empty(client: TestClient):
    r = client.get("/approvals")
    assert r.status_code == 200
    assert r.json()["approvals"] == []
