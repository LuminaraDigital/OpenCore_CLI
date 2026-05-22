"""Luminara CMS enhancements over stock Ghost — agent hooks, MEMORY, webhooks."""

from __future__ import annotations

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


def on_post_published(post: Dict[str, Any]) -> Dict[str, Any]:
    """Mirror Ghost webhook: log publish + optional marketing delegate."""
    try:
        from services.ghost_cms.member_intelligence import process_post_published

        return process_post_published({"post": {"current": post}})
    except Exception as exc:
        logger.warning("Native CMS post.published hook failed: %s", exc)
        return {"status": "error", "error": str(exc)}


def on_member_added(email: str, name: str = "", tier: str = "free") -> Dict[str, Any]:
    try:
        from services.ghost_cms.member_intelligence import process_member_added

        payload = {
            "member": {
                "current": {
                    "email": email,
                    "name": name,
                    "subscriptions": [] if tier == "free" else [{"tier": {"name": tier}}],
                }
            }
        }
        return process_member_added(payload, lead_hook=None)
    except Exception as exc:
        logger.warning("Native CMS member.added hook failed: %s", exc)
        return {"status": "error", "error": str(exc)}
