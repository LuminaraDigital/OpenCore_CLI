"""Normalize and probe Ollama / OLOL proxy endpoints.

Official Ollama API root: ``http://<host>:11434`` (see https://github.com/ollama/ollama).
OpenAI-compatible clients use ``{base}/v1``. Common misconfig (e.g. browser-use #1500):
setting base URL to ``/api/chat/completions`` — that yields HTTP 405.

OLOL (https://github.com/K2/olol) exposes the same HTTP surface on its proxy port
(often ``8000``); point ``OLLAMA_HOST`` at the proxy root, not at a single worker.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse

import httpx

# Path suffixes users paste from OpenAI-compat docs or broken examples.
_STRIP_SUFFIXES = (
    "/api/chat/completions",
    "/api/chat",
    "/api/generate",
    "/v1/chat/completions",
    "/v1/completions",
    "/v1",
    "/api",
)

_DEFAULT_HOST = "http://127.0.0.1:11434"
_OLLAMA_PORTS = frozenset({11434, 11435})
_OLOL_DEFAULT_PORT = 8000


def normalize_ollama_base_url(raw: Optional[str]) -> str:
    """Return canonical Ollama HTTP root (no trailing slash, no /v1 path)."""
    text = (raw or "").strip()
    if not text:
        return _DEFAULT_HOST

    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", text):
        text = f"http://{text}"

    parsed = urlparse(text)
    path = (parsed.path or "").rstrip("/")
    changed = True
    while changed and path:
        changed = False
        low_path = path.lower()
        for suffix in _STRIP_SUFFIXES:
            if low_path.endswith(suffix.lower()):
                path = path[: -len(suffix)].rstrip("/")
                changed = True
                break

    netloc = parsed.netloc or parsed.path.split("/")[0]
    if not parsed.netloc and "@" not in netloc:
        # urlparse("http://1.2.3.4:11434") — netloc set; bare host:port without scheme handled above
        pass

    rebuilt = urlunparse(
        (
            parsed.scheme or "http",
            netloc,
            path or "",
            "",
            "",
            "",
        )
    )
    return rebuilt.rstrip("/") or _DEFAULT_HOST


def openai_compat_base_url(ollama_base: Optional[str] = None) -> str:
    """OpenAI-compatible base URL for Hermes / LiteLLM / OpenAI SDK."""
    return f"{normalize_ollama_base_url(ollama_base)}/v1"


def get_configured_ollama_base() -> str:
    """Resolve base URL from env (OLLAMA_HOST preferred, then OLLAMA_BASE_URL)."""
    raw = (
        os.environ.get("OLLAMA_HOST", "").strip()
        or os.environ.get("OLLAMA_BASE_URL", "").strip()
        or os.environ.get("OLLAMA_ENDPOINT", "").strip()
    )
    return normalize_ollama_base_url(raw or _DEFAULT_HOST)


def is_ollama_base_url(base_url: str) -> bool:
    """True for local Ollama, explicit ollama hostnames, or common OLOL proxy port."""
    if not base_url:
        return False
    low = base_url.lower()
    if "ollama" in low:
        return True
    try:
        parsed = urlparse(normalize_ollama_base_url(base_url))
        port = parsed.port
        if port in _OLLAMA_PORTS:
            return True
        if port == _OLOL_DEFAULT_PORT:
            return True
        host = (parsed.hostname or "").lower()
        if host in ("localhost", "127.0.0.1", "::1"):
            return True
    except Exception:
        pass
    return ":11434" in low or ":11435" in low


def _hint_for_error(exc: Exception, base_url: str) -> str:
    msg = str(exc).lower()
    if "405" in msg or "method not allowed" in msg:
        return (
            "HTTP 405 usually means the base URL includes /api/chat or /v1. "
            f"Use the host root only, e.g. http://your-vps:11434 (got {base_url})."
        )
    if "connection refused" in msg or "connect" in msg:
        return (
            "Cannot connect. On the VPS run: sudo systemctl status ollama, "
            "and set OLLAMA_HOST=0.0.0.0 in the ollama service environment."
        )
    if "timed out" in msg or "timeout" in msg:
        return "Connection timed out. Check firewall (allow TCP 11434) and VPS IP."
    return str(exc)


def probe_ollama(
    base_url: Optional[str] = None,
    *,
    timeout: float = 8.0,
) -> Dict[str, Any]:
    """Health check: native /api/tags + OpenAI /v1/models."""
    base = normalize_ollama_base_url(base_url or get_configured_ollama_base())
    openai_v1 = f"{base}/v1"
    result: Dict[str, Any] = {
        "configured_raw": base_url or os.environ.get("OLLAMA_HOST") or "",
        "base_url": base,
        "openai_v1_url": openai_v1,
        "reachable": False,
        "openai_v1_ok": False,
        "models": [],
        "error": None,
        "hint": None,
        "is_olol_proxy": urlparse(base).port == _OLOL_DEFAULT_PORT,
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.get(f"{base}/api/tags")
            r.raise_for_status()
            data = r.json()
            result["models"] = [
                m.get("name", "")
                for m in data.get("models", [])
                if m.get("name")
            ]
            result["reachable"] = True

            try:
                r2 = client.get(f"{openai_v1}/models")
                result["openai_v1_ok"] = r2.status_code == 200
                if not result["openai_v1_ok"]:
                    result["openai_v1_status"] = r2.status_code
            except Exception as exc:
                result["openai_v1_error"] = str(exc)
    except Exception as exc:
        result["error"] = str(exc)
        result["hint"] = _hint_for_error(exc, base)

    if result["reachable"] and not result["openai_v1_ok"]:
        result.setdefault(
            "hint",
            "Native Ollama API works but /v1/models failed — upgrade Ollama on the VPS "
            "(https://github.com/ollama/ollama/releases).",
        )

    return result


def suggested_tool_models() -> List[str]:
    """Models recommended for tool-calling (copilot / agent)."""
    return [
        "wesjos/Qwen3-4B-toolcall:q4_k_m",
        "qwen3:8b",
        "hermes3:latest",
        "qwen3-agent:latest",
    ]
