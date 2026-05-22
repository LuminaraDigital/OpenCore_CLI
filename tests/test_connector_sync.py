"""Connector sync and demo-mode cache tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.connectors.connector_manager import ConnectorManager
from services.connectors.cache_store import load_cache


@pytest.fixture
def connector_home(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    return home


def test_sync_all_writes_fixture_cache(connector_home):
    mgr = ConnectorManager()
    report = mgr.sync_all("demo-profile")
    assert len(report.results) >= 4
    assert all(r.success for r in report.results)
    assert all(r.used_fixture for r in report.results)

    ga4 = load_cache("demo-profile", "ga4")
    assert ga4 is not None
    assert "sessions" in ga4
    assert ga4.get("_synced_at")

    path = connector_home / "connectors" / "cache" / "demo-profile" / "ga4.json"
    assert path.is_file()
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["sessions"]["current"] == 4280


def test_register_email_and_status(connector_home):
    mgr = ConnectorManager()
    ok = mgr.register_connector(
        "demo-profile",
        "email",
        {"platform": "Mailchimp", "api_key": "test-us1"},
    )
    assert ok
    statuses = mgr.get_connector_status("demo-profile")
    email = next(s for s in statuses if s.connector_type == "email")
    assert email.auth_status in ("connected", "demo")
