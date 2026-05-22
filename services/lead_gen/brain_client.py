"""Luminara Brain (OBLITERATUS via Ollama) client."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, Optional

import httpx

from services.lead_gen.prompts import LUMINARA_BRAIN_SYSTEM

logger = logging.getLogger(__name__)

def _default_ollama_base() -> str:
    try:
        from services.ollama_endpoint import get_configured_ollama_base

        return get_configured_ollama_base()
    except Exception:
        return os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")


DEFAULT_OLLAMA = _default_ollama_base()
PREFERRED_MODELS = (
    "luminara-brain-fast",
    "luminara-brain-balanced",
    "luminara-brain-best",
    "luminara-brain",
    "obliteratus",
    "abliterat",
)


def _extract_json(text: str) -> Dict[str, Any]:
    text = text.strip()
    if text.startswith("{"):
        return json.loads(text)
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        return json.loads(match.group(0))
    raise ValueError("No JSON object in model response")


class LuminaraBrainClient:
    """Sync Ollama chat client for lead-gen structured outputs."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 120.0,
    ) -> None:
        raw = base_url or _default_ollama_base()
        try:
            from services.ollama_endpoint import normalize_ollama_base_url

            self.base_url = normalize_ollama_base_url(raw)
        except Exception:
            self.base_url = raw.rstrip("/")
        self.model = model
        self.timeout = timeout

    def resolve_model(self) -> str:
        if self.model:
            return self.model
        try:
            r = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            r.raise_for_status()
            names = [m.get("name", "") for m in r.json().get("models", [])]
            for preferred in PREFERRED_MODELS:
                for name in names:
                    if preferred in name:
                        return name
            if names:
                return names[0]
        except Exception as exc:
            logger.debug("Model discovery failed: %s", exc)
        return PREFERRED_MODELS[0]

    def complete_json(
        self,
        user_prompt: str,
        *,
        system: Optional[str] = None,
        temperature: float = 0.4,
    ) -> Dict[str, Any]:
        model = self.resolve_model()
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system or LUMINARA_BRAIN_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature},
        }
        try:
            r = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            r.raise_for_status()
            content = r.json().get("message", {}).get("content", "")
            return _extract_json(content)
        except Exception as exc:
            logger.warning("Luminara Brain call failed (%s): %s", model, exc)
            raise

    def complete_text(
        self,
        user_prompt: str,
        *,
        system: Optional[str] = None,
        temperature: float = 0.5,
    ) -> str:
        model = self.resolve_model()
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system or LUMINARA_BRAIN_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature},
        }
        r = httpx.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json().get("message", {}).get("content", "").strip()
