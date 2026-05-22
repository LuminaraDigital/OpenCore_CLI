"""Ghost CMS (ghost.org) publishing status — optional."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/ghost-cms", tags=["ghost-cms"])


@router.get("/status")
async def ghost_cms_status():
    try:
        from services.luminara_cms.facade import cms_status

        status = cms_status()
        configured = status.get("available", False)
    except Exception as exc:
        return {"configured": False, "error": str(exc)}
    import os

    url = os.environ.get("GHOST_URL", "").strip()
    base = os.environ.get(
        "LUMINARA_WEBHOOK_PUBLIC_BASE",
        os.environ.get("OPENCORE_WEBHOOK_PUBLIC_BASE", ""),
    ).strip().rstrip("/")
    paths = {
        "member_added": "/opencore/webhooks/ghost/member-added",
        "member_updated": "/opencore/webhooks/ghost/member-updated",
        "post_published": "/opencore/webhooks/ghost/post-published",
    }
    webhook_urls = (
        {k: f"{base}{p}" for k, p in paths.items()} if base else None
    )
    return {
        "configured": configured,
        **status,
        "ghost_url": url or None,
        "skill": "ghost-publisher",
        "tool": "ghost_publish",
        "member_intelligence_skill": "ghost-member-intelligence",
        "monetisation_skill": "ghost-monetisation",
        "monetisation_docs": "docs/GHOST_MONETISATION.md",
        "webhook_secret_set": bool(os.environ.get("GHOST_WEBHOOK_SECRET", "").strip()),
        "webhook_paths": paths,
        "webhook_urls": webhook_urls,
        "docs": "docs/GHOST_MEMBER_WEBHOOKS.md",
        "publishing_docs": "docs/GHOST_CMS_PUBLISHING.md",
        "seo_skill": "seo-aeo-geo",
        "seo_tool": "ghost_seo",
        "seo_docs": "docs/GHOST_SEO_FEED.md",
        "mcp_skill": "ghost-mcp",
        "mcp_docs": "docs/GHOST_MCP.md",
        "mcp_preset": "ghost-cms",
        "mcp_setup": "luminara mcp add ghost-cms --preset ghost-cms",
    }


@router.post("/seo/audit")
async def ghost_seo_audit():
    try:
        from services.ghost_cms.seo_feed import run_ghost_seo_audit

        return run_ghost_seo_audit()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/seo/llms-txt")
async def ghost_seo_llms_txt():
    try:
        from services.ghost_cms.seo_feed import publish_llms_txt_page

        return publish_llms_txt_page()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
