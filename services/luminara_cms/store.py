"""SQLite store for Luminara-native CMS (Ghost Admin API shape)."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from hermes_constants import get_hermes_home


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "post"
    return base[:120]


def cms_db_path() -> Path:
    return get_hermes_home() / "cms" / "luminara_cms.db"


@contextmanager
def cms_connection() -> Generator[sqlite3.Connection, None, None]:
    path = cms_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        _ensure_schema(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS cms_posts (
            id TEXT PRIMARY KEY,
            uuid TEXT NOT NULL,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            html TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft',
            visibility TEXT NOT NULL DEFAULT 'public',
            custom_excerpt TEXT DEFAULT '',
            meta_title TEXT DEFAULT '',
            meta_description TEXT DEFAULT '',
            feature_image TEXT DEFAULT '',
            codeinjection_head TEXT DEFAULT '',
            tags_json TEXT DEFAULT '[]',
            published_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cms_members (
            id TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            name TEXT DEFAULT '',
            tier TEXT DEFAULT 'free',
            tier_label TEXT DEFAULT 'free',
            subscriptions_json TEXT DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cms_tiers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            monthly_price INTEGER NOT NULL DEFAULT 0,
            currency TEXT DEFAULT 'aud',
            visibility TEXT DEFAULT 'public',
            benefits_json TEXT DEFAULT '[]',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_cms_posts_status ON cms_posts(status);
        CREATE INDEX IF NOT EXISTS idx_cms_posts_slug ON cms_posts(slug);
        """
    )


def row_to_post(row: sqlite3.Row) -> Dict[str, Any]:
    tags = json.loads(row["tags_json"] or "[]")
    return {
        "id": row["id"],
        "uuid": row["uuid"],
        "title": row["title"],
        "slug": row["slug"],
        "html": row["html"],
        "status": row["status"],
        "visibility": row["visibility"],
        "custom_excerpt": row["custom_excerpt"] or "",
        "meta_title": row["meta_title"] or "",
        "meta_description": row["meta_description"] or "",
        "feature_image": row["feature_image"] or "",
        "codeinjection_head": row["codeinjection_head"] or "",
        "tags": [{"name": t} if isinstance(t, str) else t for t in tags],
        "published_at": row["published_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "url": f"/{row['slug']}/",
        "feature_image_alt": None,
    }


class CmsStore:
    def create_post(
        self,
        *,
        title: str,
        html: str,
        tags: Optional[List[str]] = None,
        status: str = "draft",
        visibility: str = "public",
        custom_excerpt: str = "",
        meta_title: str = "",
        meta_description: str = "",
        feature_image: str = "",
        published_at: Optional[str] = None,
        slug: str = "",
    ) -> Dict[str, Any]:
        now = _utc_now()
        pid = uuid.uuid4().hex[:24]
        post_slug = slug or _slugify(title)
        tag_list = [str(t).strip().lstrip("#") for t in (tags or []) if str(t).strip()]
        pub_at = published_at if status in ("published", "scheduled") else None
        with cms_connection() as conn:
            conn.execute(
                """
                INSERT INTO cms_posts (
                    id, uuid, title, slug, html, status, visibility,
                    custom_excerpt, meta_title, meta_description, feature_image,
                    tags_json, published_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    str(uuid.uuid4()),
                    title,
                    post_slug,
                    html,
                    status,
                    visibility,
                    custom_excerpt,
                    meta_title,
                    meta_description,
                    feature_image,
                    json.dumps(tag_list),
                    pub_at,
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM cms_posts WHERE id = ?", (pid,)).fetchone()
        return {"posts": [row_to_post(row)]}

    def update_post(self, post_id: str, **fields: Any) -> Dict[str, Any]:
        with cms_connection() as conn:
            row = conn.execute("SELECT * FROM cms_posts WHERE id = ?", (post_id,)).fetchone()
            if not row:
                raise KeyError(f"post not found: {post_id}")
            updates: Dict[str, Any] = {"updated_at": _utc_now()}
            for key in (
                "title",
                "html",
                "status",
                "visibility",
                "custom_excerpt",
                "meta_title",
                "meta_description",
                "feature_image",
                "codeinjection_head",
            ):
                if key in fields and fields[key] is not None:
                    updates[key] = fields[key]
            if "tags" in fields and fields["tags"] is not None:
                updates["tags_json"] = json.dumps(
                    [str(t).strip().lstrip("#") for t in fields["tags"] if str(t).strip()]
                )
            if fields.get("published_at") is not None:
                updates["published_at"] = fields["published_at"]
            sets = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE cms_posts SET {sets} WHERE id = ?",
                (*updates.values(), post_id),
            )
            row = conn.execute("SELECT * FROM cms_posts WHERE id = ?", (post_id,)).fetchone()
        return {"posts": [row_to_post(row)]}

    def list_posts(
        self,
        *,
        limit: int = 15,
        status: str = "all",
        filter_query: str = "",
    ) -> Dict[str, Any]:
        sql = "SELECT * FROM cms_posts WHERE 1=1"
        params: List[Any] = []
        if status and status != "all":
            sql += " AND status = ?"
            params.append(status)
        if filter_query.startswith("slug:"):
            sql += " AND slug = ?"
            params.append(filter_query.split(":", 1)[1])
        if filter_query.startswith("visibility:"):
            sql += " AND visibility = ?"
            params.append(filter_query.split(":", 1)[1])
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(min(max(limit, 1), 50))
        with cms_connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return {"posts": [row_to_post(r) for r in rows]}

    def get_post(self, post_id: str) -> Dict[str, Any]:
        with cms_connection() as conn:
            row = conn.execute("SELECT * FROM cms_posts WHERE id = ?", (post_id,)).fetchone()
        if not row:
            raise KeyError(f"post not found: {post_id}")
        return {"posts": [row_to_post(row)]}

    def add_member(
        self,
        *,
        email: str,
        name: str = "",
        tier: str = "free",
        tier_label: str = "free",
    ) -> Dict[str, Any]:
        now = _utc_now()
        mid = uuid.uuid4().hex[:24]
        with cms_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cms_members
                (id, email, name, tier, tier_label, subscriptions_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, '[]', ?, ?)
                """,
                (mid, email.lower(), name, tier, tier_label, now, now),
            )
        return {
            "members": [
                {
                    "id": mid,
                    "email": email.lower(),
                    "name": name,
                    "tier": tier,
                }
            ]
        }

    def list_members(self, *, limit: int = 50) -> Dict[str, Any]:
        with cms_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM cms_members ORDER BY updated_at DESC LIMIT ?",
                (min(max(limit, 1), 100),),
            ).fetchall()
        return {
            "members": [
                {
                    "id": r["id"],
                    "email": r["email"],
                    "name": r["name"],
                    "subscriptions": json.loads(r["subscriptions_json"] or "[]"),
                }
                for r in rows
            ]
        }

    def list_tiers(self, *, limit: int = 50) -> Dict[str, Any]:
        with cms_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM cms_tiers ORDER BY created_at DESC LIMIT ?",
                (min(max(limit, 1), 100),),
            ).fetchall()
        tiers = []
        for r in rows:
            tiers.append(
                {
                    "id": r["id"],
                    "name": r["name"],
                    "description": r["description"],
                    "monthly_price": r["monthly_price"],
                    "currency": r["currency"],
                    "visibility": r["visibility"],
                    "benefits": json.loads(r["benefits_json"] or "[]"),
                }
            )
        return {"tiers": tiers}

    def create_tier(
        self,
        *,
        name: str,
        monthly_price: int,
        description: str = "",
        visibility: str = "public",
        currency: str = "aud",
        benefits: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        tid = uuid.uuid4().hex[:24]
        now = _utc_now()
        with cms_connection() as conn:
            conn.execute(
                """
                INSERT INTO cms_tiers
                (id, name, description, monthly_price, currency, visibility, benefits_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tid,
                    name,
                    description,
                    monthly_price,
                    currency.lower(),
                    visibility,
                    json.dumps(benefits or []),
                    now,
                ),
            )
        return {
            "tiers": [
                {
                    "id": tid,
                    "name": name,
                    "monthly_price": monthly_price,
                    "currency": currency,
                }
            ]
        }
