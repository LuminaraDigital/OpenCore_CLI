"""Ghost member webhook parsing and MEMORY logging."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from services.ghost_cms.member_intelligence import (
    _parse_member,
    process_member_added,
    process_member_updated,
    process_post_published,
)
from services.ghost_cms.memory_log import GHOST_MEMBERS_HEADER, append_ghost_member_line
from services.ghost_cms.webhook_verify import verify_ghost_signature


def test_parse_member_free():
    payload = {
        "member": {
            "current": {
                "id": "abc",
                "email": "Free@Example.com",
                "name": "Alex",
                "subscriptions": [],
            }
        }
    }
    m = _parse_member(payload)
    assert m["email"] == "free@example.com"
    assert m["tier"] == "free"
    assert m["name"] == "Alex"


def test_parse_member_paid():
    payload = {
        "member": {
            "current": {
                "email": "paid@example.com",
                "subscriptions": [
                    {"status": "active", "tier": {"name": "Pro"}, "amount": 2900}
                ],
            },
            "previous": {"subscriptions": []},
        }
    }
    m = _parse_member(payload)
    assert m["tier"] == "paid"
    assert m["tier_label"] == "Pro"
    assert m["mrr_delta"] == pytest.approx(29.0)


def test_verify_signature():
    body = b'{"test":true}'
    secret = "s3cret"
    import hashlib
    import hmac

    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_ghost_signature(body, sig, secret)
    assert not verify_ghost_signature(body, "bad", secret)
    assert verify_ghost_signature(body, "", "")  # dev skip when no secret


def test_append_ghost_member_line(tmp_path, monkeypatch):
    mem = tmp_path / "memories" / "MEMORY.md"
    monkeypatch.setattr(
        "services.ghost_cms.memory_log.memory_md_path",
        lambda: mem,
    )
    line = append_ghost_member_line("New free member: a@b.com")
    assert "a@b.com" in line
    text = mem.read_text(encoding="utf-8")
    assert GHOST_MEMBERS_HEADER in text
    assert "a@b.com" in text


def test_process_member_added_no_db(tmp_path, monkeypatch):
    mem = tmp_path / "memories" / "MEMORY.md"
    monkeypatch.setattr(
        "services.ghost_cms.memory_log.memory_md_path",
        lambda: mem,
    )
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.GHOST_MEMBERS_JSONL",
        lambda: tmp_path / "ghost_members.jsonl",
    )
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.QUEUE_PATH",
        lambda: tmp_path / "queue.jsonl",
    )
    monkeypatch.setenv("GHOST_WEBHOOK_SYNC_DELEGATE", "0")
    payload = {
        "member": {"current": {"email": "n@example.com", "name": "N", "subscriptions": []}},
        "post": {"slug": "welcome-post"},
    }
    out = process_member_added(payload, lead_hook=None)
    assert out["status"] == "ok"
    assert "n@example.com" in mem.read_text(encoding="utf-8")


def test_process_member_updated_conversion(tmp_path, monkeypatch):
    mem = tmp_path / "memories" / "MEMORY.md"
    monkeypatch.setattr(
        "services.ghost_cms.memory_log.memory_md_path",
        lambda: mem,
    )
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.GHOST_MEMBERS_JSONL",
        lambda: tmp_path / "ghost_members.jsonl",
    )
    monkeypatch.setenv("GHOST_WEBHOOK_SYNC_DELEGATE", "0")
    payload = {
        "member": {
            "current": {
                "email": "up@example.com",
                "subscriptions": [{"status": "active", "tier": "Pro", "amount": 1000}],
            },
            "previous": {"subscriptions": []},
        }
    }
    out = process_member_updated(payload, lead_hook=None)
    assert out["converted"] is True
    assert "Paid conversion" in mem.read_text(encoding="utf-8")


def test_process_post_published(tmp_path, monkeypatch):
    mem = tmp_path / "memories" / "MEMORY.md"
    monkeypatch.setattr(
        "services.ghost_cms.memory_log.memory_md_path",
        lambda: mem,
    )
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.GHOST_MEMBERS_JSONL",
        lambda: tmp_path / "ghost_members.jsonl",
    )
    out = process_post_published(
        {"post": {"current": {"title": "Hello", "slug": "hello-world"}}}
    )
    assert out["post"]["slug"] == "hello-world"
    assert "Published post" in mem.read_text(encoding="utf-8")
