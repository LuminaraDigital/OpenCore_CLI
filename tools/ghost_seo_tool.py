"""Ghost CMS SEO / AEO / GEO audit and llms.txt publishing."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from tools.registry import registry

try:
    from services.ghost_cms.client import GhostCmsError
    from services.ghost_cms.seo_feed import (
        build_llms_txt,
        publish_llms_txt_page,
        run_ghost_seo_audit,
    )
    from services.luminara_cms.facade import cms_available, get_cms_client
except ImportError:
    cms_available = lambda: False  # type: ignore[misc, assignment]
    get_cms_client = None  # type: ignore[misc, assignment]
    GhostCmsError = RuntimeError  # type: ignore[misc, assignment]


def check_requirements() -> bool:
    return cms_available()


def ghost_seo(
    action: str,
    *,
    post_id: str = "",
    apply_patches: bool = False,
    max_patches: int = 5,
    site_name: str = "Luminara Digital",
    publisher_name: str = "Luminara Digital",
    task_id: str = None,
) -> str:
    _ = task_id
    if not cms_available():
        return json.dumps(
            {
                "success": False,
                "error": "Ghost not configured. Set GHOST_URL, GHOST_ADMIN_API_KEY, GHOST_CONTENT_API_KEY.",
            }
        )
    act = (action or "audit").strip().lower()
    try:
        client = get_cms_client()
        if act == "audit":
            report = run_ghost_seo_audit(client, publisher_name=publisher_name)
            applied: List[Dict[str, Any]] = []
            if apply_patches and report.get("patches"):
                for patch in report["patches"][: max(1, min(max_patches, 20))]:
                    try:
                        applied.append(
                            {
                                "slug": patch.get("slug"),
                                "result": client.apply_post_seo_patch(patch),
                            }
                        )
                    except GhostCmsError as exc:
                        applied.append({"slug": patch.get("slug"), "error": str(exc)})
                report["applied_patches"] = applied
            return json.dumps({"success": True, "action": act, "report": report}, default=str)
        if act == "llms_txt":
            if post_id == "preview":
                from services.ghost_cms.seo_feed import fetch_all_admin_posts

                posts = fetch_all_admin_posts(client)
                text = build_llms_txt(
                    posts, site_name=site_name, site_url=client.base_url
                )
                return json.dumps({"success": True, "llms_txt": text})
            result = publish_llms_txt_page(client, site_name=site_name)
            return json.dumps({"success": True, **result})
        if act == "apply_patch":
            if not post_id:
                return json.dumps({"success": False, "error": "post_id required"})
            from services.ghost_cms.seo_feed import (
                admin_patch_for_post,
                audit_post,
                fetch_all_admin_posts,
            )

            posts = fetch_all_admin_posts(client)
            match = next(
                (p for p in posts if str(p.get("id")) == post_id or p.get("slug") == post_id),
                None,
            )
            if not match:
                return json.dumps({"success": False, "error": "post not found"})
            domain = client.base_url.replace("https://", "").replace("http://", "")
            aud = audit_post(match)
            patch = admin_patch_for_post(match, aud, domain=domain, publisher_name=publisher_name)
            data = client.apply_post_seo_patch(patch)
            return json.dumps({"success": True, "patch": patch, "result": data}, default=str)
        return json.dumps({"success": False, "error": f"Unknown action: {action}"})
    except GhostCmsError as exc:
        return json.dumps({"success": False, "error": str(exc)})
    except Exception as exc:
        return json.dumps({"success": False, "error": f"{type(exc).__name__}: {exc}"})


registry.register(
    name="ghost_seo",
    toolset="skills",
    schema={
        "name": "ghost_seo",
        "description": (
            "Audit Ghost CMS SEO (sitemap, meta, OG, Article JSON-LD), publish llms.txt page, "
            "and apply Admin API patches for luminaradigital.io."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["audit", "llms_txt", "apply_patch"],
                    "description": "audit site, publish llms.txt page, or fix one post",
                },
                "post_id": {
                    "type": "string",
                    "description": "Post id or slug for apply_patch; use preview for llms_txt text only",
                },
                "apply_patches": {
                    "type": "boolean",
                    "description": "When auditing, auto-apply up to max_patches fixes",
                },
                "max_patches": {
                    "type": "integer",
                    "description": "Max posts to patch when apply_patches=true (default 5)",
                },
                "site_name": {"type": "string", "description": "Site name for llms.txt header"},
                "publisher_name": {
                    "type": "string",
                    "description": "Publisher name in Article schema",
                },
            },
            "required": ["action"],
        },
    },
    handler=lambda args, **kw: ghost_seo(
        action=args.get("action", "audit"),
        post_id=args.get("post_id", ""),
        apply_patches=bool(args.get("apply_patches", False)),
        max_patches=int(args.get("max_patches") or 5),
        site_name=args.get("site_name", "Luminara Digital"),
        publisher_name=args.get("publisher_name", "Luminara Digital"),
        task_id=kw.get("task_id"),
    ),
    check_fn=check_requirements,
    requires_env=[],
)
