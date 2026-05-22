"""Batch gate Ghost posts as paid members-only content."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.ghost_cms.client import GhostCmsError
from services.luminara_cms.facade import cms_available, get_cms_client

# Type alias for optional injected client
try:
    from services.ghost_cms.client import GhostCmsClient
except ImportError:
    GhostCmsClient = object  # type: ignore[misc, assignment]


def gate_posts_batch(
    *,
    post_ids: Optional[List[str]] = None,
    slugs: Optional[List[str]] = None,
    limit: int = 5,
    visibility_filter: str = "public",
    client: Optional[GhostCmsClient] = None,
) -> Dict[str, Any]:
    """
    Set up to ``limit`` posts to ``visibility=paid``.

    Provide explicit ``post_ids`` or ``slugs``, or leave both empty to gate the
    first ``limit`` published posts matching ``visibility_filter``.
    """
    if client is None and not cms_available():
        return {
            "success": False,
            "error": "CMS unavailable. Native mode is default; or set GHOST_URL + GHOST_ADMIN_API_KEY.",
            "gated": [],
            "count": 0,
        }

    cli = client or get_cms_client()
    targets: List[Dict[str, str]] = []

    if post_ids:
        for pid in post_ids[:limit]:
            if pid:
                targets.append({"id": str(pid), "slug": ""})
    elif slugs:
        for slug in slugs[:limit]:
            if slug:
                raw = cli.list_posts(limit=1, filter_query=f"slug:{slug}")
                posts = raw.get("posts") or []
                if posts and isinstance(posts[0], dict):
                    targets.append(
                        {"id": str(posts[0].get("id") or ""), "slug": slug}
                    )
    else:
        raw = cli.list_posts(limit=min(limit, 50), status="published")
        for post in raw.get("posts") or []:
            if not isinstance(post, dict):
                continue
            if visibility_filter and (post.get("visibility") or "") != visibility_filter:
                continue
            pid = post.get("id")
            if pid:
                targets.append({"id": str(pid), "slug": str(post.get("slug") or "")})
            if len(targets) >= limit:
                break

    if not targets:
        return {
            "success": False,
            "error": "No posts matched. Pass --post-id, --slug, or publish public posts first.",
            "gated": [],
        }

    gated: List[Dict[str, Any]] = []
    errors: List[str] = []
    for row in targets:
        pid = row["id"]
        try:
            data = cli.gate_post_paid(pid)
            posts = (data.get("posts") or []) if isinstance(data, dict) else []
            vis = posts[0].get("visibility") if posts else "paid"
            gated.append({"id": pid, "slug": row.get("slug") or "", "visibility": vis})
        except GhostCmsError as exc:
            errors.append(f"{pid}: {exc}")

    return {
        "success": len(gated) > 0 and not errors,
        "gated": gated,
        "errors": errors,
        "count": len(gated),
    }
