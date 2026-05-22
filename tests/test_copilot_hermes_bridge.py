"""Copilot Hermes bridge — env gating (no live agent calls)."""

from __future__ import annotations

import os

import pytest

from apps.backend.app.services import copilot_hermes_bridge as bridge


def test_web_tools_configured_detects_tavily(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    assert bridge.web_tools_configured() is False
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    assert bridge.web_tools_configured() is True


def test_copilot_agent_disabled_by_env(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    monkeypatch.setenv("LUMINARA_COPILOT_USE_AGENT", "0")
    assert bridge.copilot_agent_enabled() is False


def test_memory_error_detection():
    assert bridge._is_memory_or_capacity_error(
        "HTTP 500: model requires more system memory (23.9 GiB)"
    )
    assert not bridge._is_memory_or_capacity_error("ok")
