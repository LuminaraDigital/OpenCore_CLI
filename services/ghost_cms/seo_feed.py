"""Ghost CMS SEO / AEO / GEO audit and llms.txt feed for OpenCore."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from services.ghost_cms.client import GhostCmsClient, GhostCmsError

_TEMPLATE_ROOT = (
    Path(__file__).resolve().parent.parent.parent / "skills" / "seo-aeo-geo" / "templates"
)


def _strip_html(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", text).strip()


def _word_count(html: str) -> int:
    return len(_strip_html(html).split())


def _has_article_schema(code: str) -> bool:
    if not code:
        return False
    low = code.lower()
    return "@type" in low and "article" in low


def fetch_sitemap_urls(base_url: str, *, timeout: float = 30.0) -> Dict[str, Any]:
    """GET {GHOST_URL}/sitemap.xml and parse <loc> URLs."""
    url = f"{base_url.rstrip('/')}/sitemap.xml"
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url)
        if resp.status_code >= 400:
            return {"ok": False, "url": url, "error": f"HTTP {resp.status_code}"}
        root = ET.fromstring(resp.text)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [
            el.text.strip()
            for el in root.findall(".//sm:loc", ns) or root.findall(".//{*}loc")
            if el.text
        ]
        if not locs:
            locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc") and el.text]
        return {"ok": True, "url": url, "count": len(locs), "urls": locs[:500]}
    except ET.ParseError as exc:
        return {"ok": False, "url": url, "error": f"Invalid XML: {exc}"}
    except Exception as exc:
        return {"ok": False, "url": url, "error": str(exc)}


def fetch_all_admin_posts(
    client: GhostCmsClient, *, max_pages: int = 20, status: str = "published"
) -> List[Dict[str, Any]]:
    """Paginate Admin API posts (includes codeinjection_head, meta fields)."""
    posts: List[Dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        data = client.list_posts(limit=50, status=status, page=page)
        batch = data.get("posts") or []
        if not batch:
            break
        posts.extend([p for p in batch if isinstance(p, dict)])
        meta = data.get("meta") or {}
        pagination = meta.get("pagination") or {}
        if page >= int(pagination.get("pages") or 1):
            break
        page += 1
    return posts


def fetch_all_content_posts(client: GhostCmsClient, *, max_pages: int = 20) -> List[Dict[str, Any]]:
    """Paginate Content API published posts."""
    if not client.content_api_key:
        raise GhostCmsError("GHOST_CONTENT_API_KEY required for Content API audit")
    posts: List[Dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        url = f"{client.base_url}/ghost/api/content/posts/"
        params = {
            "key": client.content_api_key,
            "limit": 100,
            "page": page,
            "include": "tags,authors",
            "fields": "id,uuid,title,slug,url,custom_excerpt,html,feature_image,"
            "meta_title,meta_description,published_at,updated_at,codeinjection_head",
        }
        with httpx.Client(timeout=client.timeout) as http:
            resp = http.get(url, params=params)
        if resp.status_code >= 400:
            raise GhostCmsError(f"Content API {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        batch = data.get("posts") or []
        if not batch:
            break
        posts.extend([p for p in batch if isinstance(p, dict)])
        meta = data.get("meta") or {}
        pagination = meta.get("pagination") or {}
        if page >= int(pagination.get("pages") or 1):
            break
        page += 1
    return posts


def audit_post(post: Dict[str, Any]) -> Dict[str, Any]:
    """Per-post SEO checks for Ghost-published content."""
    issues: List[str] = []
    title = (post.get("title") or "").strip()
    excerpt = (post.get("custom_excerpt") or "").strip()
    meta_desc = (post.get("meta_description") or "").strip()
    meta_title = (post.get("meta_title") or "").strip()
    feature_image = (post.get("feature_image") or "").strip()
    code_head = (post.get("codeinjection_head") or "").strip()
    slug = post.get("slug") or ""
    url = post.get("url") or ""

    if not excerpt and not meta_desc:
        issues.append("missing_meta_description")
    if len(excerpt) > 320 or (meta_desc and len(meta_desc) > 320):
        issues.append("meta_description_too_long")
    if not meta_title:
        issues.append("missing_og_title_meta_title")
    if not feature_image:
        issues.append("missing_og_image_feature_image")
    if not _has_article_schema(code_head):
        issues.append("missing_article_json_ld")
    if not title:
        issues.append("missing_title")

    return {
        "id": post.get("id"),
        "uuid": post.get("uuid"),
        "title": title,
        "slug": slug,
        "url": url,
        "issues": issues,
        "ok": len(issues) == 0,
    }


def load_article_schema_template() -> str:
    path = _TEMPLATE_ROOT / "article-schema.jsonld.template"
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def generate_article_schema_jsonld(
    post: Dict[str, Any],
    *,
    domain: str,
    publisher_name: str = "Luminara Digital",
    logo_path: str = "content/images/logo.png",
    language: str = "en-AU",
) -> str:
    """Fill article-schema template from Ghost post fields."""
    tpl = load_article_schema_template()
    if not tpl:
        return json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": post.get("title") or "",
                "description": post.get("custom_excerpt") or post.get("meta_description") or "",
                "image": post.get("feature_image") or "",
                "datePublished": post.get("published_at") or "",
                "dateModified": post.get("updated_at") or post.get("published_at") or "",
            },
            indent=2,
        )
    slug = post.get("slug") or ""
    author = ""
    authors = post.get("authors") or []
    if authors and isinstance(authors[0], dict):
        author = authors[0].get("name") or ""
    featured_path = ""
    fi = post.get("feature_image") or ""
    if fi and domain in fi:
        featured_path = fi.split(domain, 1)[-1].lstrip("/")
    replacements = {
        "{{DOMAIN}}": domain.replace("https://", "").replace("http://", ""),
        "{{ARTICLE_SLUG}}": slug,
        "{{ARTICLE_TITLE}}": (post.get("title") or "").replace('"', '\\"'),
        "{{META_DESCRIPTION}}": (
            (post.get("custom_excerpt") or post.get("meta_description") or "")[:300]
        ).replace('"', '\\"'),
        "{{FEATURED_IMAGE_PATH}}": featured_path or "content/images/featured.jpg",
        "{{ISO_DATE_PUBLISHED}}": (post.get("published_at") or "")[:19],
        "{{ISO_DATE_MODIFIED}}": (post.get("updated_at") or post.get("published_at") or "")[:19],
        "{{AUTHOR_NAME}}": author or publisher_name,
        "{{AUTHOR_URL}}": f"https://{domain.replace('https://', '').replace('http://', '')}/about",
        "{{PUBLISHER_NAME}}": publisher_name,
        "{{LOGO_PATH}}": logo_path,
        "{{SECTION_NAME}}": "Blog",
        "{{WORD_COUNT}}": str(_word_count(post.get("html") or "")),
        "{{LANGUAGE_CODE}}": language,
    }
    out = tpl
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def admin_patch_for_post(
    post: Dict[str, Any],
    audit: Dict[str, Any],
    *,
    domain: str,
    publisher_name: str = "Luminara Digital",
) -> Dict[str, Any]:
    """Suggested Admin API fields to fix audit issues."""
    patch: Dict[str, Any] = {"post_id": audit.get("id") or post.get("id"), "slug": audit.get("slug")}
    issues = set(audit.get("issues") or [])
    excerpt = (post.get("custom_excerpt") or "").strip()
    if "missing_meta_description" in issues:
        desc = excerpt or _strip_html(post.get("html") or "")[:155]
        patch["custom_excerpt"] = desc
        patch["meta_description"] = desc
    if "missing_og_title_meta_title" in issues and post.get("title"):
        patch["meta_title"] = (post.get("title") or "")[:60]
    if "missing_article_json_ld" in issues:
        schema = generate_article_schema_jsonld(post, domain=domain, publisher_name=publisher_name)
        patch["codeinjection_head"] = (
            f'<script type="application/ld+json">\n{schema}\n</script>'
        )
    patch["admin_api_hint"] = (
        f"PUT /ghost/api/admin/posts/{patch.get('post_id')}/ with posts:[{json.dumps({k: v for k, v in patch.items() if k not in ('post_id', 'slug', 'admin_api_hint')})}]"
    )
    return patch


def audit_site_settings(settings_payload: Dict[str, Any], base_url: str) -> Dict[str, Any]:
    """Check Ghost site settings for OG / Twitter / canonical hints."""
    settings_list = settings_payload.get("settings") or []
    row = settings_list[0] if settings_list else {}
    issues: List[str] = []
    title = (row.get("title") or "").strip()
    description = (row.get("description") or "").strip()
    if not title:
        issues.append("missing_site_title")
    if not description:
        issues.append("missing_site_description")
    og_image = (row.get("og_image") or row.get("cover_image") or "").strip()
    if not og_image:
        issues.append("missing_default_og_image")
    twitter = row.get("twitter") or row.get("twitter_title") or ""
    if not twitter and not row.get("twitter_image"):
        issues.append("review_twitter_card_settings")
    return {
        "site_title": title,
        "site_description": description,
        "og_image": og_image,
        "canonical_base": base_url.rstrip("/"),
        "issues": issues,
        "note": "Ghost emits og:site_name and twitter:card from theme + settings; verify in page source.",
    }


def run_ghost_seo_audit(
    client: Optional[GhostCmsClient] = None,
    *,
    publisher_name: str = "Luminara Digital",
) -> Dict[str, Any]:
    """Full Ghost SEO audit: sitemap, posts, settings, patches."""
    cli = client or GhostCmsClient()
    base = cli.base_url
    domain = base.replace("https://", "").replace("http://", "")

    sitemap = fetch_sitemap_urls(base)
    posts = fetch_all_admin_posts(cli)
    post_audits = [audit_post(p) for p in posts]
    needs_work = [a for a in post_audits if not a.get("ok")]
    patches = [
        admin_patch_for_post(p, a, domain=domain, publisher_name=publisher_name)
        for p, a in zip(posts, post_audits)
        if not a.get("ok")
    ]

    settings_audit: Dict[str, Any] = {}
    try:
        settings_raw = cli.get_settings()
        settings_audit = audit_site_settings(settings_raw, base)
    except GhostCmsError as exc:
        settings_audit = {"error": str(exc)}

    sitemap_urls = set(sitemap.get("urls") or [])
    post_urls = {p.get("url") for p in posts if p.get("url")}
    orphan_posts = [p.get("url") for p in posts if p.get("url") and p.get("url") not in sitemap_urls]

    return {
        "ghost_url": base,
        "sitemap": sitemap,
        "settings": settings_audit,
        "posts_total": len(posts),
        "posts_passing": len(posts) - len(needs_work),
        "posts_needing_updates": len(needs_work),
        "post_audits": post_audits,
        "patches": patches[:50],
        "orphan_in_sitemap": orphan_posts[:20],
        "summary": (
            f"{len(needs_work)} of {len(posts)} posts need SEO fixes; "
            f"sitemap has {sitemap.get('count', 0)} URLs."
        ),
    }


def build_llms_txt(
    posts: List[Dict[str, Any]],
    *,
    site_name: str = "Luminara Digital",
    site_url: str = "",
    tagline: str = "Digital growth for AU and SEA SMEs.",
) -> str:
    """Build llms.txt body from published Ghost posts."""
    lines = [
        f"# {site_name}",
        "",
        f"> {site_name} is {tagline}",
        "",
        "## About",
        "",
        f"Website: {site_url.rstrip('/')}/",
        "",
        "## Posts",
        "",
    ]
    for post in posts:
        title = (post.get("title") or "Untitled").strip()
        url = (post.get("url") or "").strip()
        excerpt = (post.get("custom_excerpt") or _strip_html(post.get("html") or ""))[:200]
        if url:
            lines.append(f"- [{title}]({url}): {excerpt}")
        else:
            lines.append(f"- {title}: {excerpt}")
    lines.extend(["", "# End of llms.txt", ""])
    return "\n".join(lines)


def publish_llms_txt_page(
    client: Optional[GhostCmsClient] = None,
    *,
    site_name: str = "Luminara Digital",
    slug: str = "llms-txt",
) -> Dict[str, Any]:
    """
    Create or update a public Ghost **page** with llms.txt content.

    Note: URL is typically /llms-txt/ — map /llms.txt via CDN or Ghost redirect if required.
    """
    cli = client or GhostCmsClient()
    posts = fetch_all_admin_posts(cli)
    body = build_llms_txt(posts, site_name=site_name, site_url=cli.base_url)
    html = f"<pre>{escape(body)}</pre>"
    existing = cli.find_page_by_slug(slug)
    if existing:
        page_id = existing.get("id")
        data = cli.update_page(
            page_id,
            html=html,
            title="llms.txt (AI site guide)",
            status="published",
        )
        action = "updated"
    else:
        data = cli.create_page(
            title="llms.txt (AI site guide)",
            html=html,
            slug=slug,
            status="published",
            visibility="public",
        )
        action = "created"
    pages = data.get("pages") or []
    page_url = pages[0].get("url") if pages else None
    return {
        "action": action,
        "slug": slug,
        "page_url": page_url,
        "post_count": len(posts),
        "llms_txt_preview": body[:1500],
        "redirect_hint": f"Add redirect /llms.txt → {page_url or '/' + slug + '/'} if crawlers expect root path.",
    }
