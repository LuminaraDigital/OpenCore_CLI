"""Ghost CMS Admin + Content API client (https://ghost.org/docs/admin-api/)."""

from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

import httpx
import jwt

GHOST_URL_ENV = "GHOST_URL"
GHOST_ADMIN_API_KEY_ENV = "GHOST_ADMIN_API_KEY"
GHOST_CONTENT_API_KEY_ENV = "GHOST_CONTENT_API_KEY"


class GhostCmsError(RuntimeError):
    pass


def ghost_configured() -> bool:
    return bool(
        os.environ.get(GHOST_URL_ENV, "").strip()
        and os.environ.get(GHOST_ADMIN_API_KEY_ENV, "").strip()
    )


def ghost_admin_token(api_key: str, *, ttl_sec: int = 300) -> str:
    """JWT for Ghost Admin API (`id:secret` hex secret)."""
    if ":" not in api_key:
        raise GhostCmsError("GHOST_ADMIN_API_KEY must be id:secret from Ghost Integrations")
    key_id, secret = api_key.split(":", 1)
    now = int(time.time())
    payload = {"iat": now, "exp": now + ttl_sec, "aud": "/admin/"}
    token = jwt.encode(
        payload,
        bytes.fromhex(secret),
        algorithm="HS256",
        headers={"kid": key_id},
    )
    return token if isinstance(token, str) else token.decode("utf-8")


class GhostCmsClient:
    def __init__(
        self,
        *,
        base_url: Optional[str] = None,
        admin_api_key: Optional[str] = None,
        content_api_key: Optional[str] = None,
        timeout: float = 60.0,
    ) -> None:
        raw_url = (base_url or os.environ.get(GHOST_URL_ENV, "")).strip().rstrip("/")
        if not raw_url:
            raise GhostCmsError(f"{GHOST_URL_ENV} is not set")
        self.base_url = raw_url
        self.admin_api_key = (admin_api_key or os.environ.get(GHOST_ADMIN_API_KEY_ENV, "")).strip()
        if not self.admin_api_key:
            raise GhostCmsError(f"{GHOST_ADMIN_API_KEY_ENV} is not set")
        self.content_api_key = (
            content_api_key or os.environ.get(GHOST_CONTENT_API_KEY_ENV, "")
        ).strip()
        self.timeout = timeout

    def _admin_headers(self) -> Dict[str, str]:
        token = ghost_admin_token(self.admin_api_key)
        return {
            "Authorization": f"Ghost {token}",
            "Content-Type": "application/json",
            "Accept-Version": "v5.0",
        }

    def _admin_url(self, path: str) -> str:
        p = path if path.startswith("/") else f"/{path}"
        return f"{self.base_url}/ghost/api/admin{p}"

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = self._admin_url(path)
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.request(
                method,
                url,
                headers=self._admin_headers(),
                json=json_body,
                params=params,
            )
        if resp.status_code >= 400:
            raise GhostCmsError(f"Ghost API {resp.status_code}: {resp.text[:500]}")
        if not resp.content:
            return {}
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    @staticmethod
    def _normalize_tags(tags: Optional[List[str]]) -> List[Dict[str, str]]:
        out: List[Dict[str, str]] = []
        for t in tags or []:
            name = str(t).strip().lstrip("#")
            if name:
                out.append({"name": name})
        return out

    def create_post(
        self,
        *,
        title: str,
        html: str,
        tags: Optional[List[str]] = None,
        status: str = "draft",
        visibility: str = "public",
        custom_excerpt: str = "",
        feature_image: str = "",
        meta_title: str = "",
        meta_description: str = "",
        published_at: Optional[str] = None,
        authors: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        post: Dict[str, Any] = {
            "title": title,
            "html": html,
            "tags": self._normalize_tags(tags),
            "status": status,
            "visibility": visibility,
        }
        if custom_excerpt:
            post["custom_excerpt"] = custom_excerpt
        if feature_image:
            post["feature_image"] = feature_image
        if meta_title:
            post["meta_title"] = meta_title
        if meta_description:
            post["meta_description"] = meta_description
        if published_at:
            post["published_at"] = published_at
        if authors:
            post["authors"] = authors
        return self._request("POST", "/posts/", json_body={"posts": [post]})

    def update_post(
        self,
        post_id: str,
        *,
        title: Optional[str] = None,
        html: Optional[str] = None,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        visibility: Optional[str] = None,
        custom_excerpt: Optional[str] = None,
        meta_title: Optional[str] = None,
        meta_description: Optional[str] = None,
        feature_image: Optional[str] = None,
        codeinjection_head: Optional[str] = None,
        published_at: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not updated_at:
            existing = self.get_post(post_id)
            posts = existing.get("posts") or []
            if posts and isinstance(posts[0], dict):
                updated_at = posts[0].get("updated_at")
        post: Dict[str, Any] = {"id": post_id}
        if title is not None:
            post["title"] = title
        if html is not None:
            post["html"] = html
        if tags is not None:
            post["tags"] = self._normalize_tags(tags)
        if status is not None:
            post["status"] = status
        if visibility is not None:
            post["visibility"] = visibility
        if custom_excerpt is not None:
            post["custom_excerpt"] = custom_excerpt
        if meta_title is not None:
            post["meta_title"] = meta_title
        if meta_description is not None:
            post["meta_description"] = meta_description
        if feature_image is not None:
            post["feature_image"] = feature_image
        if codeinjection_head is not None:
            post["codeinjection_head"] = codeinjection_head
        if published_at is not None:
            post["published_at"] = published_at
        params = {}
        if updated_at:
            params["updated_at"] = updated_at
        return self._request(
            "PUT",
            f"/posts/{post_id}/",
            json_body={"posts": [post]},
            params=params or None,
        )

    def apply_post_seo_patch(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        """Apply a patch dict from ``seo_feed.admin_patch_for_post``."""
        post_id = patch.get("post_id") or patch.get("id")
        if not post_id:
            raise GhostCmsError("patch missing post_id")
        fields = {
            k: patch[k]
            for k in (
                "custom_excerpt",
                "meta_title",
                "meta_description",
                "feature_image",
                "codeinjection_head",
            )
            if k in patch and patch[k] is not None
        }
        return self.update_post(post_id, **fields)

    def get_settings(self) -> Dict[str, Any]:
        return self._request("GET", "/settings/")

    def list_pages(
        self,
        *,
        limit: int = 50,
        filter_query: str = "",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"limit": min(max(limit, 1), 50)}
        if filter_query:
            params["filter"] = filter_query
        return self._request("GET", "/pages/", params=params)

    def find_page_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        data = self.list_pages(filter_query=f"slug:{slug}")
        for page in data.get("pages") or []:
            if isinstance(page, dict) and (page.get("slug") or "") == slug:
                return page
        return None

    def create_page(
        self,
        *,
        title: str,
        html: str,
        slug: str = "",
        status: str = "published",
        visibility: str = "public",
    ) -> Dict[str, Any]:
        page: Dict[str, Any] = {
            "title": title,
            "html": html,
            "status": status,
            "visibility": visibility,
        }
        if slug:
            page["slug"] = slug
        return self._request("POST", "/pages/", json_body={"pages": [page]})

    def update_page(
        self,
        page_id: str,
        *,
        title: Optional[str] = None,
        html: Optional[str] = None,
        status: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not updated_at:
            existing = self.get_page(page_id)
            pages = existing.get("pages") or []
            if pages and isinstance(pages[0], dict):
                updated_at = pages[0].get("updated_at")
        page: Dict[str, Any] = {"id": page_id}
        if title is not None:
            page["title"] = title
        if html is not None:
            page["html"] = html
        if status is not None:
            page["status"] = status
        params = {}
        if updated_at:
            params["updated_at"] = updated_at
        return self._request(
            "PUT",
            f"/pages/{page_id}/",
            json_body={"pages": [page]},
            params=params or None,
        )

    def get_page(self, page_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/pages/{page_id}/")

    def publish_post(
        self,
        *,
        title: str,
        html: str,
        tags: Optional[List[str]] = None,
        visibility: str = "public",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        return self.create_post(
            title=title,
            html=html,
            tags=tags,
            status="published",
            visibility=visibility,
            **kwargs,
        )

    def list_posts(
        self,
        *,
        limit: int = 15,
        status: str = "all",
        filter_query: str = "",
        page: int = 1,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": min(max(limit, 1), 50),
            "status": status,
            "page": max(page, 1),
        }
        if filter_query:
            params["filter"] = filter_query
        return self._request("GET", "/posts/", params=params)

    def get_post(self, post_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/posts/{post_id}/")

    def list_tiers(self, *, limit: int = 50) -> Dict[str, Any]:
        params = {
            "limit": min(max(limit, 1), 100),
            "include": "monthly_price,yearly_price,benefits",
        }
        return self._request("GET", "/tiers/", params=params)

    def create_tier(
        self,
        *,
        name: str,
        monthly_price: int,
        description: str = "",
        visibility: str = "public",
        currency: str = "aud",
        benefits: Optional[List[str]] = None,
        yearly_price: Optional[int] = None,
        welcome_page_url: str = "",
    ) -> Dict[str, Any]:
        """Create a membership tier. ``monthly_price`` is in cents (e.g. 2900 = $29)."""
        tier: Dict[str, Any] = {
            "name": name,
            "description": description,
            "visibility": visibility,
            "monthly_price": monthly_price,
            "currency": currency.lower(),
        }
        if benefits:
            tier["benefits"] = benefits
        if yearly_price is not None:
            tier["yearly_price"] = yearly_price
        if welcome_page_url:
            tier["welcome_page_url"] = welcome_page_url
        return self._request("POST", "/tiers/", json_body={"tiers": [tier]})

    def update_tier(
        self,
        tier_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        monthly_price: Optional[int] = None,
        benefits: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        tier: Dict[str, Any] = {"id": tier_id}
        if name is not None:
            tier["name"] = name
        if description is not None:
            tier["description"] = description
        if monthly_price is not None:
            tier["monthly_price"] = monthly_price
        if benefits is not None:
            tier["benefits"] = benefits
        return self._request("PUT", f"/tiers/{tier_id}/", json_body={"tiers": [tier]})

    def list_members(
        self,
        *,
        limit: int = 50,
        page: int = 1,
        filter_query: str = "",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": min(max(limit, 1), 100),
            "page": max(page, 1),
            "include": "products,labels,newsletters",
        }
        if filter_query:
            params["filter"] = filter_query
        return self._request("GET", "/members/", params=params)

    def gate_post_paid(self, post_id: str) -> Dict[str, Any]:
        """Set post visibility to paid (members-only paid tier content)."""
        return self.update_post(post_id, visibility="paid")

    def content_api_posts(self, *, limit: int = 10) -> Dict[str, Any]:
        """Read published posts via Content API (optional key)."""
        if not self.content_api_key:
            raise GhostCmsError(f"{GHOST_CONTENT_API_KEY_ENV} is not set")
        url = f"{self.base_url}/ghost/api/content/posts/"
        params = {
            "key": self.content_api_key,
            "limit": limit,
            "include": "tags,authors",
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(url, params=params)
        if resp.status_code >= 400:
            raise GhostCmsError(f"Ghost Content API {resp.status_code}: {resp.text[:500]}")
        return resp.json()
