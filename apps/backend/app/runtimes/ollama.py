"""Ollama HTTP client."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

# Preferred OBLITERATUS tags, then sensible public fallbacks on the connected Ollama host.
# Public Ollama Hub tags first — custom luminara-brain-* names are aliases only
# when the user has already created them locally.
TIER_ALIASES: Dict[str, List[str]] = {
    "luminara-brain-fast": [
        "qwen2.5:3b",
        "llama3.2:3b",
        "qwen2.5:7b",
        "llama3.2:latest",
        "luminara-brain-fast",
    ],
    "luminara-brain-balanced": [
        "qwen2.5:7b",
        "llama3.2:latest",
        "mistral:latest",
        "luminara-brain-balanced",
        "luminara-brain",
    ],
    "luminara-brain-best": [
        "qwen2.5:7b",
        "llama3.1:8b",
        "qwen2.5:14b",
        "llama3.2:latest",
        "luminara-brain-best",
    ],
}


@dataclass
class OllamaRuntime:
    base_url: str = ""
    reachable: bool = False
    models: List[str] = field(default_factory=list)
    default_model: Optional[str] = None
    last_error: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.base_url:
            self.base_url = get_settings().ollama_base_url

    def _normalize_base(self) -> None:
        try:
            from services.ollama_endpoint import normalize_ollama_base_url

            self.base_url = normalize_ollama_base_url(self.base_url)
        except Exception:
            self.base_url = (self.base_url or "").rstrip("/")

    async def ping(self) -> bool:
        self._normalize_base()
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                data = r.json()
                self.models = [
                    m.get("name", "")
                    for m in data.get("models", [])
                    if m.get("name")
                ]
                self.reachable = True
                self.last_error = None
                if self.models and not self.default_model:
                    for preferred in (
                        "luminara-brain-fast",
                        "luminara-brain-balanced",
                        "luminara-brain-best",
                    ):
                        if any(preferred in m for m in self.models):
                            self.default_model = preferred
                            break
                    if not self.default_model:
                        self.default_model = self.models[0]
                return True
        except Exception as exc:
            self.reachable = False
            try:
                from services.ollama_endpoint import _hint_for_error

                self.last_error = _hint_for_error(exc, self.base_url)
            except Exception:
                self.last_error = str(exc)
            return False

    def _candidates(self, tag: str) -> List[str]:
        if tag in TIER_ALIASES:
            return list(TIER_ALIASES[tag])
        for aliases in TIER_ALIASES.values():
            if tag in aliases:
                return list(aliases)
        return [tag]

    def _match_installed(self, candidate: str) -> Optional[str]:
        for name in self.models:
            if name == candidate or name.startswith(f"{candidate}:"):
                return name
        return None

    def resolve_model(self, tag: str) -> Dict[str, Any]:
        """Pick the best available model for a Luminara brain tag (no network pull)."""
        for candidate in self._candidates(tag):
            hit = self._match_installed(candidate)
            if hit:
                return {
                    "requested": tag,
                    "resolved": hit,
                    "already_installed": True,
                }
        return {"requested": tag, "resolved": self._candidates(tag)[0], "already_installed": False}

    def _save_active_model(self, requested: str, resolved: str) -> None:
        home = get_settings().home
        path = home / "desktop" / "active_models.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        data: Dict[str, str] = {}
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = {}
        data[requested] = resolved
        if requested.startswith("luminara-brain-"):
            tier = requested.removeprefix("luminara-brain-")
            data[f"tier:{tier}"] = resolved
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    async def pull_model(self, tag: str) -> Dict[str, Any]:
        await self.ping()
        if not self.reachable:
            return {
                "success": False,
                "model": tag,
                "error": self.last_error or f"Cannot reach Ollama at {self.base_url}",
            }

        errors: List[str] = []
        for candidate in self._candidates(tag):
            installed = self._match_installed(candidate)
            if installed:
                self.default_model = installed
                self._save_active_model(tag, installed)
                return {
                    "success": True,
                    "model": installed,
                    "requested": tag,
                    "aliased": installed != tag,
                    "message": "Model already available on your Ollama host.",
                }
            try:
                per_pull = httpx.Timeout(connect=15.0, read=600.0, write=30.0, pool=15.0)
                async with httpx.AsyncClient(timeout=per_pull) as client:
                    r = await client.post(
                        f"{self.base_url}/api/pull",
                        json={"name": candidate, "stream": False},
                    )
                    if r.status_code in (404, 400):
                        errors.append(f"{candidate}: not available on Ollama ({r.status_code})")
                        continue
                    r.raise_for_status()
                    pull_detail = r.json()
                await self.ping()
                resolved = self._match_installed(candidate) or candidate
                self.default_model = resolved
                self._save_active_model(tag, resolved)
                return {
                    "success": True,
                    "model": resolved,
                    "requested": tag,
                    "aliased": resolved != tag,
                    "detail": pull_detail,
                }
            except Exception as exc:
                msg = f"{candidate}: {exc}"
                errors.append(msg)
                logger.warning("pull failed for %s", msg)

        return {
            "success": False,
            "model": tag,
            "error": "; ".join(errors[-3:]) or "Model pull failed",
            "base_url": self.base_url,
        }

    def status_dict(self) -> Dict[str, Any]:
        return {
            "reachable": self.reachable,
            "base_url": self.base_url,
            "models": self.models,
            "default_model": self.default_model,
            "error": self.last_error,
        }
