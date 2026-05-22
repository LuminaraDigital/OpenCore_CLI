"""Luminara swarms configuration — local Ollama / OBLITERATUS via OpenAI-compatible API."""

from __future__ import annotations

import os
from pathlib import Path

from hermes_constants import get_hermes_home

DEFAULT_MODEL = "luminara-brain-balanced"
try:
    from services.ollama_endpoint import openai_compat_base_url

    OLLAMA_BASE = openai_compat_base_url()
except Exception:
    OLLAMA_BASE = "http://localhost:11434/v1"
LOCAL_API_KEY = "luminara-local"


def workspace_dir() -> Path:
    path = get_hermes_home() / "swarm_workspace"
    path.mkdir(parents=True, exist_ok=True)
    return path


def agents_dir() -> Path:
    path = get_hermes_home() / "agents"
    path.mkdir(parents=True, exist_ok=True)
    return path


def apply_swarm_env(model: str | None = None) -> None:
    """Configure environment for kyegomez/swarms + LiteLLM → Ollama."""
    os.environ.setdefault("OPENAI_API_KEY", LOCAL_API_KEY)
    os.environ.setdefault("OPENAI_API_BASE", OLLAMA_BASE)
    os.environ.setdefault("LITELLM_API_KEY", LOCAL_API_KEY)
    os.environ.setdefault("LITELLM_API_BASE", OLLAMA_BASE)
    if model:
        os.environ["LUMINARA_SWARM_MODEL"] = model


def get_model_name() -> str:
    return (
        os.environ.get("LUMINARA_SWARM_MODEL")
        or os.environ.get("LUMINARA_BRAIN_MODEL")
        or DEFAULT_MODEL
    )


def use_mock_swarm() -> bool:
    return os.environ.get("LUMINARA_SWARM_MOCK", "").lower() in (
        "1",
        "true",
        "yes",
    )
