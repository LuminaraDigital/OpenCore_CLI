"""OAuth redirect URI and connector OAuth wiring."""

from __future__ import annotations

import os

import pytest

from services.connectors.connector_manager import CONNECTOR_TYPES, OAUTH_SCOPES
from services.connectors.oauth_redirect import DEFAULT_OAUTH_REDIRECT_URI, get_oauth_redirect_uri


def test_default_redirect_is_localhost():
    assert get_oauth_redirect_uri() == "http://localhost"
    assert DEFAULT_OAUTH_REDIRECT_URI == "http://localhost"


def test_redirect_override_from_env(monkeypatch):
    monkeypatch.setenv("GOOGLE_OAUTH_REDIRECT_URI", "http://127.0.0.1:9999/cb")
    assert get_oauth_redirect_uri() == "http://127.0.0.1:9999/cb"


def test_gmail_in_oauth_scopes():
    assert "gmail" in OAUTH_SCOPES
    assert "gmail" in CONNECTOR_TYPES


def test_initiate_oauth_requires_credentials(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)

    from services.connectors.connector_manager import ConnectorManager

    mgr = ConnectorManager()
    with pytest.raises(ValueError, match="Google OAuth is not configured"):
        mgr.initiate_oauth("ga4", profile_id="p1")


def test_initiate_oauth_uses_localhost_redirect(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test-client.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")

    from services.connectors.connector_manager import ConnectorManager

    mgr = ConnectorManager()
    url = mgr.initiate_oauth("ga4", profile_id="p1")
    assert url.redirect_uri == "http://localhost"
    assert "redirect_uri=http%3A%2F%2Flocalhost" in url.auth_url or "redirect_uri=http://localhost" in url.auth_url
