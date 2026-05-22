"""Qdrant HTTP health client."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import httpx

from app.config import get_settings


@dataclass
class QdrantRuntime:
    url: str = ""
    reachable: bool = False
    collections: list[str] = field(default_factory=list)
    last_error: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.url:
            self.url = get_settings().qdrant_url

    async def ping(self) -> bool:
        try:
            settings = get_settings()
            headers: dict[str, str] = {}
            if settings.qdrant_api_key:
                headers["api-key"] = settings.qdrant_api_key
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self.url}/collections", headers=headers)
                r.raise_for_status()
                payload = r.json()
                result = payload.get("result", {})
                collections = result.get("collections", [])
                self.collections = [
                    c.get("name", "") for c in collections if c.get("name")
                ]
                self.reachable = True
                self.last_error = None
                return True
        except Exception as exc:
            self.reachable = False
            self.last_error = str(exc)
            return False

    def status_dict(self) -> Dict[str, Any]:
        return {
            "reachable": self.reachable,
            "url": self.url,
            "collections": self.collections,
            "error": self.last_error,
        }
