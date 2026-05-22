"""Ghost CMS monetisation API — tiers, MRR, weekly Telegram report."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/ghost-monetisation", tags=["ghost-monetisation"])


class GatePostBody(BaseModel):
    post_id: str


class GatePostsBatchBody(BaseModel):
    post_ids: list[str] = Field(default_factory=list)
    slugs: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=50)
    visibility_filter: str = "public"


class WeeklyReportBody(BaseModel):
    send_telegram: bool = True
    write_memory: bool = True


class SetupTiersBody(BaseModel):
    currency: str = Field(default="aud", max_length=8)


@router.get("/status")
async def monetisation_status():
    try:
        from services.ghost_cms.client import ghost_configured
        from services.ghost_cms.tiers import LUMINARA_TIER_CATALOG

        return {
            "configured": ghost_configured(),
            "catalog": LUMINARA_TIER_CATALOG,
            "stripe_setup": "Ghost Admin → Settings → Membership → Connect Stripe",
            "skill": "ghost-monetisation",
            "tool": "ghost_monetisation",
            "docs": "docs/GHOST_MONETISATION.md",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/setup-tiers")
async def setup_tiers(body: SetupTiersBody):
    try:
        from services.ghost_cms.tiers import ensure_luminara_tiers

        return ensure_luminara_tiers(currency=body.currency)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/metrics")
async def revenue_metrics():
    try:
        from services.ghost_cms.monetisation import compute_churn, compute_revenue_metrics

        metrics = compute_revenue_metrics()
        churn = compute_churn(metrics)
        return {"metrics": metrics, "churn": churn}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/weekly-report")
async def weekly_report(body: WeeklyReportBody):
    try:
        from services.ghost_cms.monetisation import run_weekly_revenue_report

        return run_weekly_revenue_report(
            send_telegram=body.send_telegram,
            write_memory=body.write_memory,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/gate-posts")
async def gate_posts_batch(body: GatePostsBatchBody):
    try:
        from services.ghost_cms.gate_posts import gate_posts_batch as _gate_batch

        return _gate_batch(
            post_ids=body.post_ids or None,
            slugs=body.slugs or None,
            limit=body.limit,
            visibility_filter=body.visibility_filter,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/gate-post")
async def gate_post(body: GatePostBody):
    try:
        from services.ghost_cms.client import GhostCmsClient

        data = GhostCmsClient().gate_post_paid(body.post_id)
        posts = data.get("posts") or []
        vis = posts[0].get("visibility") if posts else None
        return {"post_id": body.post_id, "visibility": vis}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
