"""Content publish and website update executor."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from hermes_constants import get_hermes_home

from services.approval_models import ExecutionResult


class ContentExecutor:
    def publish(self, payload: Dict[str, Any]) -> ExecutionResult:
        exports = self._exports_dir(payload.get("profile_id"))
        exports.mkdir(parents=True, exist_ok=True)
        slug = payload.get("slug") or f"content-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        path = exports / f"{slug}.md"
        body = payload.get("body") or payload.get("content") or ""
        path.write_text(body, encoding="utf-8")
        meta = {
            "path": str(path),
            "title": payload.get("title", slug),
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
        cms_url = payload.get("cms_publish_url")
        if cms_url:
            meta["cms"] = {"url": cms_url, "status": "not_configured_stub"}
        return ExecutionResult(success=True, detail=meta)

    def save_website_change(self, payload: Dict[str, Any]) -> ExecutionResult:
        exports = self._exports_dir(payload.get("profile_id"))
        exports.mkdir(parents=True, exist_ok=True)
        path = exports / f"website-change-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return ExecutionResult(
            success=True,
            detail={"saved_to": str(path), "message": "Website change exported for manual deploy."},
        )

    def _exports_dir(self, profile_id: str | None) -> Path:
        base = get_hermes_home() / "exports" / "approved_content"
        if profile_id:
            return base / profile_id
        return base
