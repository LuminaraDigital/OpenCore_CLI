"""Ghost Admin API-compatible client backed by Luminara SQLite CMS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.ghost_cms.client import GhostCmsError
from services.luminara_cms.store import CmsStore


class LuminaraNativeCmsClient:
    """Drop-in subset for tools that use GhostCmsClient."""

    engine = "luminara-native"

    def __init__(self) -> None:
        self._store = CmsStore()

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
        _ = authors
        data = self._store.create_post(
            title=title,
            html=html,
            tags=tags,
            status=status,
            visibility=visibility,
            custom_excerpt=custom_excerpt,
            feature_image=feature_image,
            meta_title=meta_title,
            meta_description=meta_description,
            published_at=published_at,
        )
        if status == "published":
            posts = data.get("posts") or []
            if posts:
                from services.luminara_cms.enhancements import on_post_published

                on_post_published(posts[0])
        return data

    def update_post(self, post_id: str, **kwargs: Any) -> Dict[str, Any]:
        try:
            return self._store.update_post(post_id, **kwargs)
        except KeyError as exc:
            raise GhostCmsError(str(exc)) from exc

    def apply_post_seo_patch(self, patch: Dict[str, Any]) -> Dict[str, Any]:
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
        _ = page
        return self._store.list_posts(
            limit=limit, status=status, filter_query=filter_query
        )

    def get_post(self, post_id: str) -> Dict[str, Any]:
        try:
            return self._store.get_post(post_id)
        except KeyError as exc:
            raise GhostCmsError(str(exc)) from exc

    def gate_post_paid(self, post_id: str) -> Dict[str, Any]:
        return self.update_post(post_id, visibility="paid")

    def list_tiers(self, *, limit: int = 50) -> Dict[str, Any]:
        return self._store.list_tiers(limit=limit)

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
        _ = yearly_price, welcome_page_url
        return self._store.create_tier(
            name=name,
            monthly_price=monthly_price,
            description=description,
            visibility=visibility,
            currency=currency,
            benefits=benefits,
        )

    def update_tier(self, tier_id: str, **kwargs: Any) -> Dict[str, Any]:
        _ = tier_id, kwargs
        raise GhostCmsError("update_tier not implemented for native CMS yet")

    def list_members(
        self,
        *,
        limit: int = 50,
        page: int = 1,
        filter_query: str = "",
    ) -> Dict[str, Any]:
        _ = page, filter_query
        return self._store.list_members(limit=limit)

    def get_settings(self) -> Dict[str, Any]:
        return {
            "settings": [
                {
                    "key": "title",
                    "value": "Luminara Knowledge Hub",
                },
                {
                    "key": "description",
                    "value": "Native CMS — export or sync to self-hosted Ghost when ready.",
                },
            ]
        }

    def list_pages(self, *, limit: int = 50, filter_query: str = "") -> Dict[str, Any]:
        _ = limit, filter_query
        return {"pages": []}

    def find_page_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        _ = slug
        return None

    def create_page(self, **kwargs: Any) -> Dict[str, Any]:
        _ = kwargs
        raise GhostCmsError("Pages: use posts or connect external Ghost CMS")

    def update_page(self, page_id: str, **kwargs: Any) -> Dict[str, Any]:
        _ = page_id, kwargs
        raise GhostCmsError("Pages: use posts or connect external Ghost CMS")

    def get_page(self, page_id: str) -> Dict[str, Any]:
        _ = page_id
        raise GhostCmsError("Pages: use posts or connect external Ghost CMS")

    def content_api_posts(self, *, limit: int = 10) -> Dict[str, Any]:
        data = self.list_posts(limit=limit, status="published")
        return {"posts": data.get("posts") or []}
