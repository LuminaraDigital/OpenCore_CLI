"""
Ghost CMS webhooks → Luminara member intelligence loop.

Mount on FastAPI: ``app.include_router(ghost_webhook_router)``.

Ghost Admin → Integrations → Webhooks:
  - member.added   → POST /opencore/webhooks/ghost/member-added
  - member.updated → POST /opencore/webhooks/ghost/member-updated
  - post.published → POST /opencore/webhooks/ghost/post-published
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, HTTPException, Request

from services.ghost_cms.member_intelligence import (
    process_member_added,
    process_member_updated,
    process_post_published,
)
from services.ghost_cms.webhook_verify import ghost_webhook_secret, verify_ghost_signature

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/opencore/webhooks/ghost", tags=["ghost-webhooks"])

_lead_hook: Optional[Callable[..., Dict[str, Any]]] = None


def set_lead_upsert_hook(hook: Callable[..., Dict[str, Any]]) -> None:
    """Backend registers DB upsert (``GhostMemberService.upsert_audience_lead``)."""
    global _lead_hook
    _lead_hook = hook


async def _read_verified_payload(request: Request) -> Dict[str, Any]:
    body = await request.body()
    secret = ghost_webhook_secret()
    sig = request.headers.get("x-ghost-signature") or request.headers.get(
        "X-Ghost-Signature", ""
    )
    if secret and not verify_ghost_signature(body, sig, secret):
        raise HTTPException(status_code=401, detail="Invalid Ghost webhook signature")
    if not body:
        return {}
    try:
        import json

        data = json.loads(body.decode("utf-8"))
        return data if isinstance(data, dict) else {"data": data}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc


@router.post("/member-added")
async def on_member_added(request: Request):
    payload = await _read_verified_payload(request)
    try:
        result = process_member_added(payload, lead_hook=_lead_hook)
        logger.info("Ghost member.added: %s", result.get("member", {}).get("email"))
        return result
    except Exception as exc:
        logger.exception("Ghost member.added failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/member-updated")
async def on_member_updated(request: Request):
    payload = await _read_verified_payload(request)
    try:
        result = process_member_updated(payload, lead_hook=_lead_hook)
        logger.info("Ghost member.updated: %s", result.get("member", {}).get("email"))
        return result
    except Exception as exc:
        logger.exception("Ghost member.updated failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/member-deleted")
async def on_member_deleted(request: Request):
    """Optional — log unsubscribe for suppression."""
    payload = await _read_verified_payload(request)
    member = (payload.get("member") or {}).get("current") or {}
    email = (member.get("email") or "").strip()
    if email:
        from services.ghost_cms.memory_log import append_ghost_member_line

        append_ghost_member_line(f"Member deleted/unsubscribed: {email}")
    return {"status": "ok"}


@router.post("/post-published")
async def on_post_published(request: Request):
    payload = await _read_verified_payload(request)
    try:
        return process_post_published(payload)
    except Exception as exc:
        logger.exception("Ghost post.published failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/health")
async def ghost_webhook_health():
    return {
        "status": "ok",
        "signature_required": bool(ghost_webhook_secret()),
        "endpoints": [
            "/opencore/webhooks/ghost/member-added",
            "/opencore/webhooks/ghost/member-updated",
            "/opencore/webhooks/ghost/post-published",
        ],
    }
