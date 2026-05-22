"""Ghost CMS client and skill wiring tests."""

from __future__ import annotations

import time
from unittest.mock import MagicMock, patch

import jwt
import pytest

from services.ghost_cms.client import (
    GhostCmsClient,
    GhostCmsError,
    ghost_admin_token,
    ghost_configured,
)


def test_ghost_admin_token_format():
    secret_hex = "ab" * 32
    api_key = f"649c716e0c3e1a0001a4e7a1:{secret_hex}"
    token = ghost_admin_token(api_key, ttl_sec=60)
    decoded = jwt.decode(
        token,
        bytes.fromhex(secret_hex),
        algorithms=["HS256"],
        audience="/admin/",
    )
    assert decoded["aud"] == "/admin/"
    assert decoded["exp"] - decoded["iat"] == 60


def test_ghost_configured_requires_both_vars(monkeypatch):
    monkeypatch.delenv("GHOST_URL", raising=False)
    monkeypatch.delenv("GHOST_ADMIN_API_KEY", raising=False)
    assert ghost_configured() is False
    monkeypatch.setenv("GHOST_URL", "https://blog.example.com")
    monkeypatch.setenv("GHOST_ADMIN_API_KEY", "id:ab")
    assert ghost_configured() is True


@patch("services.ghost_cms.client.httpx.Client")
def test_publish_post(mock_client_cls, monkeypatch):
    monkeypatch.setenv("GHOST_URL", "https://blog.example.com")
    monkeypatch.setenv("GHOST_ADMIN_API_KEY", f"kid:{'ab' * 32}")

    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.content = b'{"posts":[{"id":"p1","title":"T","status":"published","url":"https://blog.example.com/t/"}]}'
    mock_resp.json.return_value = {
        "posts": [{"id": "p1", "title": "T", "status": "published", "url": "https://blog.example.com/t/"}]
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.request.return_value = mock_resp
    mock_client_cls.return_value = mock_client

    client = GhostCmsClient()
    data = client.publish_post(title="T", html="<p>Hi</p>", tags=["SEO"])
    assert data["posts"][0]["id"] == "p1"


def test_skill_description_length():
    import re
    from pathlib import Path

    text = Path("skills/ghost-publisher/SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"^description: (.*)$", text, re.MULTILINE)
    assert m, "description frontmatter required"
    assert len(m.group(1)) <= 60
