"""OBLITERATUS local model routing hints (via Ollama tags)."""

from __future__ import annotations

from typing import Any, Dict, List

from app.runtimes.ollama import OllamaRuntime

OBLITERATUS_TAGS = (
    "luminara-brain-fast",
    "luminara-brain-balanced",
    "luminara-brain-best",
)


class ObliteratusRuntime:
    """Thin wrapper — OBLITERATUS models are served through Ollama."""

    def __init__(self, ollama: OllamaRuntime) -> None:
        self._ollama = ollama

    def available_models(self) -> List[str]:
        return [m for m in self._ollama.models if any(t in m for t in OBLITERATUS_TAGS)]

    def status_dict(self) -> Dict[str, Any]:
        available = self.available_models()
        return {
            "available": bool(available),
            "models": available,
            "default": self._ollama.default_model,
        }
