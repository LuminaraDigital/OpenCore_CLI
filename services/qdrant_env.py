"""Shared Qdrant Cloud / local connection kwargs from environment."""

from __future__ import annotations

import os
from typing import Any, Dict


def qdrant_connection_kwargs(timeout: int | None = None) -> Dict[str, Any]:
    url = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333").rstrip("/")
    api_key = os.environ.get("QDRANT_API_KEY", "").strip()
    kwargs: Dict[str, Any] = {"url": url}
    if api_key:
        kwargs["api_key"] = api_key
    if timeout is not None:
        kwargs["timeout"] = timeout
    return kwargs
