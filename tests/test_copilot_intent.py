"""Copilot intent + preflight planning (no network)."""

from __future__ import annotations

from apps.backend.app.services.copilot_intent import (
    _location_hint,
    detect_intents,
    plan_preflight_actions,
    synthesize_preflight_reply,
)


def test_detect_lead_research_intent():
    msg = (
        "Give me 10 businesses in Box Hill with poor Google profile "
        "and emails and phone numbers"
    )
    intents = detect_intents(msg)
    assert "lead_research" in intents
    assert "web_search" in intents


def test_plan_preflight_builds_searches():
    msg = "Find cafes in Box Hill Victoria"
    actions = plan_preflight_actions(msg)
    assert len(actions) >= 1
    assert actions[0].tool == "web_search"
    assert "query" in actions[0].args


def test_location_hint_box_hill_without_in():
    msg = "Give me 10 businesses in Box Hill that have poor Google profile"
    assert _location_hint(msg).lower() == "box hill"


def test_synthesize_preflight_reply_includes_search_block():
    ctx = (
        "## Live tool results\n\n"
        "### web_search — Auto-search: Box Hill cafes\n"
        'Query/args: `{"query": "Box Hill cafes", "limit": 8}`\n'
        "1. Cafe A — https://example.com\n"
        "   Local cafe in Box Hill.\n"
    )
    out = synthesize_preflight_reply("businesses in Box Hill", ctx)
    assert "## Lead research: Box Hill" in out
    assert "| 1 | Cafe A |" in out
    assert "https://example.com" in out
    assert "Recommended next steps" in out
    assert "Query/args" not in out
