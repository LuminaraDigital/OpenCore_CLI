"""Ghost CMS publish tool — draft, publish, schedule, update posts."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from tools.registry import registry

try:
    from services.ghost_cms.client import GhostCmsError
    from services.luminara_cms.facade import cms_available, cms_status, get_cms_client
except ImportError:
    cms_available = lambda: False  # type: ignore[misc, assignment]
    cms_status = lambda: {}  # type: ignore[misc, assignment]
    get_cms_client = None  # type: ignore[misc, assignment]
    GhostCmsError = RuntimeError  # type: ignore[misc, assignment]


def check_requirements() -> bool:
    return cms_available()


def ghost_publish(
    action: str,
    *,
    title: str = "",
    html: str = "",
    tags: Optional[List[str]] = None,
    visibility: str = "public",
    status: str = "draft",
    post_id: str = "",
    custom_excerpt: str = "",
    meta_title: str = "",
    meta_description: str = "",
    feature_image: str = "",
    published_at: str = "",
    limit: int = 10,
    task_id: str = None,
) -> str:
    """Manage Ghost CMS posts via Admin API."""
    _ = task_id
    if not cms_available():
        return json.dumps(
            {
                "success": False,
                "error": "CMS unavailable. Use native mode (default) or set GHOST_URL + GHOST_ADMIN_API_KEY.",
            }
        )
    try:
        client = get_cms_client()
        meta = cms_status()
        act = (action or "create").strip().lower()
        if act in ("create", "draft"):
            data = client.create_post(
                title=title,
                html=html,
                tags=tags,
                status=status if status in ("draft", "published", "scheduled") else "draft",
                visibility=visibility,
                custom_excerpt=custom_excerpt,
                meta_title=meta_title,
                meta_description=meta_description,
                feature_image=feature_image,
                published_at=published_at or None,
            )
        elif act == "publish":
            data = client.publish_post(
                title=title,
                html=html,
                tags=tags,
                visibility=visibility,
                custom_excerpt=custom_excerpt,
                meta_title=meta_title,
                meta_description=meta_description,
                feature_image=feature_image,
            )
        elif act == "schedule":
            data = client.create_post(
                title=title,
                html=html,
                tags=tags,
                status="scheduled",
                visibility=visibility,
                custom_excerpt=custom_excerpt,
                meta_title=meta_title,
                meta_description=meta_description,
                published_at=published_at,
            )
        elif act == "update":
            if not post_id:
                return json.dumps({"success": False, "error": "post_id required for update"})
            data = client.update_post(
                post_id,
                title=title or None,
                html=html or None,
                tags=tags,
                status=status or None,
                visibility=visibility or None,
                custom_excerpt=custom_excerpt or None,
                meta_title=meta_title or None,
                meta_description=meta_description or None,
                published_at=published_at or None,
            )
        elif act == "list":
            data = client.list_posts(limit=limit, status=status or "all")
        elif act == "get":
            if not post_id:
                return json.dumps({"success": False, "error": "post_id required for get"})
            data = client.get_post(post_id)
        else:
            return json.dumps({"success": False, "error": f"Unknown action: {action}"})

        posts = (data.get("posts") or []) if isinstance(data, dict) else []
        summary = []
        for p in posts[:5]:
            if isinstance(p, dict):
                summary.append(
                    {
                        "id": p.get("id"),
                        "title": p.get("title"),
                        "status": p.get("status"),
                        "url": p.get("url"),
                        "visibility": p.get("visibility"),
                    }
                )
        return json.dumps({"success": True, "action": act, "posts": summary, "raw": data})
    except GhostCmsError as exc:
        return json.dumps({"success": False, "error": str(exc)})
    except Exception as exc:
        return json.dumps({"success": False, "error": f"{type(exc).__name__}: {exc}"})


registry.register(
    name="ghost_publish",
    toolset="skills",
    schema={
        "name": "ghost_publish",
        "description": (
            "Create, publish, schedule, or update blog posts (native SQLite CMS by default; "
            "optional external Ghost when GHOST_URL is set and LUMINARA_CMS_MODE=auto|ghost). "
            "Use for SEO articles, case studies, and agency insights after content is written."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["create", "draft", "publish", "schedule", "update", "list", "get"],
                    "description": "Operation to perform",
                },
                "title": {"type": "string", "description": "Post title"},
                "html": {"type": "string", "description": "Post body as HTML"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names (e.g. SEO, case-study)",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["public", "members", "paid"],
                    "description": "public for case studies; members for playbooks",
                },
                "status": {
                    "type": "string",
                    "description": "draft, published, scheduled, or all (for list)",
                },
                "post_id": {"type": "string", "description": "Ghost post id for update/get"},
                "custom_excerpt": {"type": "string"},
                "meta_title": {"type": "string", "description": "SEO meta title"},
                "meta_description": {"type": "string", "description": "SEO meta description"},
                "feature_image": {"type": "string", "description": "Featured image URL"},
                "published_at": {
                    "type": "string",
                    "description": "ISO8601 schedule time for schedule action",
                },
                "limit": {"type": "integer", "description": "Max posts for list (default 10)"},
            },
            "required": ["action"],
        },
    },
    handler=lambda args, **kw: ghost_publish(
        action=args.get("action", "create"),
        title=args.get("title", ""),
        html=args.get("html", ""),
        tags=args.get("tags"),
        visibility=args.get("visibility", "public"),
        status=args.get("status", "draft"),
        post_id=args.get("post_id", ""),
        custom_excerpt=args.get("custom_excerpt", ""),
        meta_title=args.get("meta_title", ""),
        meta_description=args.get("meta_description", ""),
        feature_image=args.get("feature_image", ""),
        published_at=args.get("published_at", ""),
        limit=int(args.get("limit") or 10),
        task_id=kw.get("task_id"),
    ),
    check_fn=check_requirements,
    requires_env=[],
)
