"""Luminara native CMS store and facade."""

from __future__ import annotations

import os

import pytest

from services.luminara_cms.facade import cms_available, cms_mode, get_cms_client
from services.luminara_cms.store import CmsStore, cms_db_path


@pytest.fixture
def cms_env(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.setenv("LUMINARA_CMS_MODE", "native")
    monkeypatch.delenv("GHOST_URL", raising=False)
    monkeypatch.delenv("GHOST_ADMIN_API_KEY", raising=False)
    return home


def test_native_cms_publish_and_gate(cms_env):
    assert cms_available()
    assert cms_mode() == "native"
    client = get_cms_client()
    assert getattr(client, "engine", "") == "luminara-native"

    created = client.create_post(
        title="Native SEO Post",
        html="<p>AU/SEA agency insights.</p>",
        tags=["seo", "agency"],
        status="published",
        visibility="public",
    )
    posts = created.get("posts") or []
    assert len(posts) == 1
    pid = posts[0]["id"]

    listed = client.list_posts(limit=5, status="published")
    assert any(p["id"] == pid for p in listed.get("posts") or [])

    gated = client.gate_post_paid(pid)
    gposts = gated.get("posts") or []
    assert gposts[0].get("visibility") == "paid"


def test_cms_db_under_home(cms_env):
    store = CmsStore()
    store.create_post(title="Draft", html="<p>x</p>", status="draft")
    assert cms_db_path().is_file()


def test_default_mode_is_native_without_ghost_env(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.delenv("LUMINARA_CMS_MODE", raising=False)
    monkeypatch.delenv("GHOST_URL", raising=False)
    monkeypatch.delenv("GHOST_ADMIN_API_KEY", raising=False)
    assert cms_mode() == "native"
    assert cms_available()
    assert getattr(get_cms_client(), "engine", "") == "luminara-native"
