"""Ghost membership monetisation — tiers, MRR, gated posts, weekly reports."""

from __future__ import annotations

import json
from typing import List, Optional

from tools.registry import registry

try:
    from services.ghost_cms.client import GhostCmsError
    from services.ghost_cms.monetisation import (
        compute_revenue_metrics,
        run_weekly_revenue_report,
    )
    from services.ghost_cms.tiers import LUMINARA_TIER_CATALOG, ensure_luminara_tiers
    from services.luminara_cms.facade import cms_available, get_cms_client
except ImportError:
    cms_available = lambda: False  # type: ignore[misc, assignment]
    get_cms_client = None  # type: ignore[misc, assignment]
    GhostCmsError = RuntimeError  # type: ignore[misc, assignment]


def check_requirements() -> bool:
    return cms_available()


def ghost_monetisation(
    action: str,
    *,
    post_id: str = "",
    send_telegram: bool = True,
    currency: str = "aud",
    task_id: str = None,
) -> str:
    _ = task_id
    if not cms_available():
        return json.dumps(
            {
                "success": False,
                "error": "Ghost CMS not configured. Set GHOST_URL and GHOST_ADMIN_API_KEY.",
            }
        )
    act = (action or "metrics").strip().lower()
    try:
        client = get_cms_client()
        if act == "setup_tiers":
            data = ensure_luminara_tiers(client, currency=currency)
            return json.dumps({"success": True, "action": act, **data})
        if act == "list_tiers":
            raw = client.list_tiers(limit=50)
            tiers = []
            for t in (raw.get("tiers") or [])[:20]:
                if isinstance(t, dict):
                    tiers.append(
                        {
                            "id": t.get("id"),
                            "name": t.get("name"),
                            "monthly_price": t.get("monthly_price"),
                            "currency": t.get("currency"),
                        }
                    )
            return json.dumps(
                {
                    "success": True,
                    "tiers": tiers,
                    "catalog": LUMINARA_TIER_CATALOG,
                }
            )
        if act == "metrics":
            metrics = compute_revenue_metrics(client=client)
            return json.dumps({"success": True, "metrics": metrics})
        if act == "weekly_report":
            report = run_weekly_revenue_report(send_telegram=send_telegram)
            return json.dumps({"success": True, **report})
        if act == "gate_post":
            if not post_id:
                return json.dumps({"success": False, "error": "post_id required"})
            data = client.gate_post_paid(post_id)
            posts = (data.get("posts") or []) if isinstance(data, dict) else []
            vis = posts[0].get("visibility") if posts else "paid"
            return json.dumps(
                {"success": True, "post_id": post_id, "visibility": vis}
            )
        if act == "catalog":
            return json.dumps(
                {
                    "success": True,
                    "catalog": LUMINARA_TIER_CATALOG,
                    "stripe_setup": (
                        "Ghost Admin → Settings → Membership → Connect Stripe"
                    ),
                }
            )
        return json.dumps({"success": False, "error": f"Unknown action: {action}"})
    except GhostCmsError as exc:
        return json.dumps({"success": False, "error": str(exc)})
    except Exception as exc:
        return json.dumps({"success": False, "error": f"{type(exc).__name__}: {exc}"})


registry.register(
    name="ghost_monetisation",
    toolset="skills",
    schema={
        "name": "ghost_monetisation",
        "description": (
            "Ghost paid tiers, MRR metrics, paid post gating, and weekly revenue "
            "Telegram summaries for the Luminara Knowledge Hub."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "setup_tiers",
                        "list_tiers",
                        "metrics",
                        "weekly_report",
                        "gate_post",
                        "catalog",
                    ],
                    "description": "Monetisation operation",
                },
                "post_id": {
                    "type": "string",
                    "description": "Ghost post id for gate_post (visibility=paid)",
                },
                "send_telegram": {
                    "type": "boolean",
                    "description": "Send weekly_report to Telegram (default true)",
                },
                "currency": {
                    "type": "string",
                    "description": "Tier currency for setup_tiers (default aud)",
                },
            },
            "required": ["action"],
        },
    },
    handler=lambda args, **kw: ghost_monetisation(
        action=args.get("action", "metrics"),
        post_id=args.get("post_id", ""),
        send_telegram=bool(args.get("send_telegram", True)),
        currency=args.get("currency", "aud"),
        task_id=kw.get("task_id"),
    ),
    check_fn=check_requirements,
    requires_env=[],
)
