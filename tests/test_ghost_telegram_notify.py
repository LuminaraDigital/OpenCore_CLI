"""Ghost member Telegram notifications."""

from __future__ import annotations

from unittest.mock import patch

from services.ghost_cms.member_intelligence import process_member_added
from services.ghost_cms.telegram_notify import (
    format_member_added_message,
    notify_member_event,
)


def test_format_member_added_message():
    text = format_member_added_message(
        {"name": "Alex", "email": "a@b.com", "tier": "free", "tier_label": "free"},
        event="member.added",
        post_slug="welcome",
    )
    assert "a@b.com" in text
    assert "welcome" in text


def test_notify_member_event_skipped_when_disabled(monkeypatch):
    monkeypatch.setenv("GHOST_MEMBER_NOTIFY_TELEGRAM", "0")
    out = notify_member_event({"email": "x@y.com"}, event="member.added")
    assert out.get("skipped")


def test_process_member_added_sends_telegram(tmp_path, monkeypatch):
    mem = tmp_path / "memories" / "MEMORY.md"
    monkeypatch.setattr("services.ghost_cms.memory_log.memory_md_path", lambda: mem)
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.GHOST_MEMBERS_JSONL",
        lambda: tmp_path / "ghost_members.jsonl",
    )
    monkeypatch.setattr(
        "services.ghost_cms.member_intelligence.QUEUE_PATH",
        lambda: tmp_path / "queue.jsonl",
    )
    monkeypatch.setenv("GHOST_WEBHOOK_SYNC_DELEGATE", "0")
    with patch(
        "services.ghost_cms.member_intelligence.notify_member_event",
        return_value={"sent": True, "message_id": 1},
    ) as notify:
        out = process_member_added(
            {"member": {"current": {"email": "n@example.com", "name": "N", "subscriptions": []}}},
            lead_hook=None,
        )
    assert out["telegram"]["sent"] is True
    notify.assert_called_once()
