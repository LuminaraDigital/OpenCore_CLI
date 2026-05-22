"""Luminara Digital Knowledge Hub — Ghost membership tier catalog."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from services.ghost_cms.client import GhostCmsClient, GhostCmsError

# monthly_price in cents (AUD)
LUMINARA_TIER_CATALOG: List[Dict[str, Any]] = [
    {
        "slug": "free",
        "name": "Free Member",
        "monthly_price": 0,
        "description": "Weekly SEO tips and agency insights newsletter.",
        "benefits": [
            "Weekly SEO tips email",
            "Agency insights newsletter",
            "Public blog posts",
        ],
        "create_via_api": False,
    },
    {
        "slug": "insider",
        "name": "Luminara Insider",
        "monthly_price": 2900,
        "description": "Full playbook library, audit templates, and case studies.",
        "benefits": [
            "Full playbook library",
            "Audit templates (Shopify, ads, SEO)",
            "Case study archive",
            "Members-only posts",
        ],
        "create_via_api": True,
    },
    {
        "slug": "partner",
        "name": "Agency Partner",
        "monthly_price": 14900,
        "description": "White-label templates, monthly strategy call, priority DM.",
        "benefits": [
            "Everything in Luminara Insider",
            "White-label proposal & SOW templates",
            "Monthly strategy call booking link",
            "Priority DM / async review",
        ],
        "create_via_api": True,
    },
]


def _tier_names_existing(client: GhostCmsClient) -> Dict[str, str]:
    """Map lowercased tier name → tier id."""
    out: Dict[str, str] = {}
    try:
        data = client.list_tiers(limit=100)
    except GhostCmsError:
        return out
    for t in data.get("tiers") or []:
        if isinstance(t, dict) and t.get("name"):
            out[str(t["name"]).strip().lower()] = str(t.get("id") or "")
    return out


def ensure_luminara_tiers(
    client: Optional[GhostCmsClient] = None,
    *,
    currency: str = "aud",
) -> Dict[str, Any]:
    """
    Idempotently create paid tiers from ``LUMINARA_TIER_CATALOG``.

    Free tier is Ghost's default newsletter signup — not created via API.
    Requires Ghost Admin → Settings → Membership → Stripe connected first
    for paid tiers to accept checkout.
    """
    cli = client or GhostCmsClient()
    existing = _tier_names_existing(cli)
    created: List[str] = []
    skipped: List[str] = []
    errors: List[Dict[str, str]] = []

    for spec in LUMINARA_TIER_CATALOG:
        if not spec.get("create_via_api"):
            skipped.append(spec["name"])
            continue
        key = spec["name"].strip().lower()
        if key in existing:
            skipped.append(spec["name"])
            continue
        try:
            cli.create_tier(
                name=spec["name"],
                monthly_price=int(spec["monthly_price"]),
                description=spec.get("description") or "",
                currency=currency,
                benefits=spec.get("benefits"),
            )
            created.append(spec["name"])
        except GhostCmsError as exc:
            errors.append({"tier": spec["name"], "error": str(exc)})

    return {
        "created": created,
        "skipped": skipped,
        "errors": errors,
        "catalog": [t["name"] for t in LUMINARA_TIER_CATALOG],
        "stripe_note": (
            "Connect Stripe in Ghost Admin → Settings → Membership before paid tiers checkout."
        ),
    }
