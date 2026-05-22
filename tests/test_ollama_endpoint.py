"""Ollama URL normalization and probe helpers."""

import pytest

from services.ollama_endpoint import (
    get_configured_ollama_base,
    normalize_ollama_base_url,
    openai_compat_base_url,
    probe_ollama,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("http://195.35.22.178:11434", "http://195.35.22.178:11434"),
        (
            "http://195.35.22.178:11434/api/chat/completions",
            "http://195.35.22.178:11434",
        ),
        ("http://localhost:11434/v1", "http://localhost:11434"),
        ("195.35.22.178:11434", "http://195.35.22.178:11434"),
        ("", "http://127.0.0.1:11434"),
    ],
)
def test_normalize_ollama_base_url(raw, expected):
    assert normalize_ollama_base_url(raw) == expected


def test_openai_compat_base_url():
    assert openai_compat_base_url("http://vps:11434") == "http://vps:11434/v1"


def test_get_configured_ollama_base_from_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://10.0.0.5:11434/v1/chat/completions")
    assert get_configured_ollama_base() == "http://10.0.0.5:11434"


def test_probe_ollama_unreachable():
    result = probe_ollama("http://127.0.0.1:59999", timeout=1.0)
    assert result["reachable"] is False
    assert result["error"]
