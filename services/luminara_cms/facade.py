"""Unified CMS: Luminara-native (default) or external Ghost Admin API."""

from __future__ import annotations

import os
from typing import Any, Union

from services.ghost_cms.client import GhostCmsClient, ghost_configured
from services.luminara_cms.native_client import LuminaraNativeCmsClient

CmsClient = Union[GhostCmsClient, LuminaraNativeCmsClient]


def cms_mode() -> str:
    raw = os.environ.get("LUMINARA_CMS_MODE", "native").strip().lower()
    if raw in ("ghost", "external"):
        return "ghost"
    if raw in ("native", "luminara", "builtin"):
        return "native"
    return "auto"


def cms_available() -> bool:
    """CMS publish/monetise tools can run (native always; ghost when configured)."""
    mode = cms_mode()
    if mode == "native":
        return True
    if mode == "ghost":
        return ghost_configured()
    return True  # auto: native fallback


def get_cms_client() -> CmsClient:
    mode = cms_mode()
    if mode == "ghost":
        if not ghost_configured():
            raise RuntimeError(
                "LUMINARA_CMS_MODE=ghost but GHOST_URL/GHOST_ADMIN_API_KEY are not set"
            )
        return GhostCmsClient()
    if mode == "native":
        return LuminaraNativeCmsClient()
    if ghost_configured():
        return GhostCmsClient()
    return LuminaraNativeCmsClient()


def cms_status() -> dict[str, Any]:
    client = get_cms_client()
    engine = getattr(client, "engine", "ghost-external")
    native_path = ""
    if engine == "luminara-native":
        from services.luminara_cms.store import cms_db_path

        native_path = str(cms_db_path())
    return {
        "available": cms_available(),
        "mode": cms_mode(),
        "engine": engine,
        "ghost_configured": ghost_configured(),
        "native_db": native_path or None,
        "fork_docs": "docs/GHOST_CMS_FORK.md",
    }
