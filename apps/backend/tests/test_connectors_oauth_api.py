"""Connector OAuth API contract (A/B: configured vs missing)."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    home = tmp_path_factory.mktemp("luminara_connectors")
    os.environ["HERMES_HOME"] = str(home)
    os.environ["LUMINARA_HOME"] = str(home)
    from app.main import app

    with TestClient(app) as c:
        yield c


def test_ga4_connect_without_oauth_returns_400(client: TestClient, monkeypatch):
    """Path B: no credentials → clear error, not placeholder URL."""
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    r = client.post("/connectors/ga4/connect", json={"profile_id": "default"})
    assert r.status_code == 400
    assert "Google OAuth" in r.json()["detail"]


def test_ga4_connect_with_oauth_uses_localhost(client: TestClient, monkeypatch):
    """Path A: configured client → localhost redirect."""
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "abc.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "secret")
    r = client.post("/connectors/ga4/connect", json={"profile_id": "default"})
    assert r.status_code == 200
    body = r.json()
    assert body["redirect_uri"] == "http://localhost"
    assert "localhost" in body["auth_url"]


def test_oauth_callback_bad_state_400(client: TestClient):
    r = client.post(
        "/connectors/oauth/callback",
        params={"connector": "ga4", "code": "x", "state": "bad"},
    )
    assert r.status_code == 400
