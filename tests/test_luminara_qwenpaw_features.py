"""QwenPaw-inspired memory, tool guard, reflection."""

from __future__ import annotations

import os

import pytest


def test_memory_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    from services.luminara_memory.store import (
        append_lesson,
        format_memory_context,
        set_preference,
    )

    set_preference("default", "send_window", "09:00-17:00")
    append_lesson("default", summary="Legal sequence outperformed trades last week.")
    ctx = format_memory_context("default")
    assert "send_window" in ctx
    assert "Legal sequence" in ctx


def test_tool_guard_classifies_bulk_apply():
    from services.luminara_tool_guard import classify_user_message

    action = classify_user_message("Apply legal sequence to 12 leads", profile_id="default")
    assert action is not None
    assert action.kind == "bulk_apply_sequence"


def test_tool_guard_ignores_segment():
    from services.luminara_tool_guard import classify_user_message

    assert classify_user_message("Show leads in dental", profile_id="default") is None


def test_reflect_campaign_run(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    from services.luminara_memory.store import list_lessons
    from services.luminara_reflection import reflect_campaign_run

    stats = {
        "lead_count": 5,
        "total_warm": 2,
        "total_suppressed": 0,
        "by_campaign": {"legal": {"leads": 3, "warm": 1}},
        "templates": {"legal": 3},
    }
    out = reflect_campaign_run("default", stats, trigger="test")
    assert out.get("summary")
    assert list_lessons("default", limit=5)
