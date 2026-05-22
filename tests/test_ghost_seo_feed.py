"""Ghost SEO feed unit tests (no live API)."""

from __future__ import annotations

import json

import pytest

from services.ghost_cms.seo_feed import (
    _has_article_schema,
    audit_post,
    audit_site_settings,
    build_llms_txt,
    generate_article_schema_jsonld,
    admin_patch_for_post,
)


def test_audit_post_all_issues():
    post = {"title": "Hi", "slug": "hi", "url": "https://x.com/hi/"}
    out = audit_post(post)
    assert "missing_meta_description" in out["issues"]
    assert "missing_og_image_feature_image" in out["issues"]
    assert out["ok"] is False


def test_audit_post_pass():
    post = {
        "title": "OK",
        "custom_excerpt": "Short desc",
        "meta_title": "OK",
        "feature_image": "https://x.com/img.jpg",
        "codeinjection_head": '<script>{"@type":"Article"}</script>',
    }
    assert audit_post(post)["ok"] is True


def test_has_article_schema():
    assert _has_article_schema('{"@type": "Article"}') is True
    assert _has_article_schema("") is False


def test_build_llms_txt():
    posts = [
        {
            "title": "Speed",
            "url": "https://blog.example.com/speed/",
            "custom_excerpt": "Why fast sites win.",
        }
    ]
    text = build_llms_txt(posts, site_name="Luminara Digital", site_url="https://blog.example.com")
    assert "Luminara Digital" in text
    assert "[Speed]" in text
    assert "Why fast sites win" in text


def test_generate_article_schema():
    post = {
        "title": "Test",
        "slug": "test",
        "custom_excerpt": "Desc",
        "published_at": "2026-01-01T00:00:00.000Z",
        "html": "<p>word " * 50,
    }
    schema = generate_article_schema_jsonld(post, domain="blog.example.com")
    assert "Article" in schema or "article" in schema.lower()


def test_admin_patch_includes_schema():
    post = {"id": "1", "title": "T", "html": "<p>x</p>", "slug": "t"}
    aud = audit_post(post)
    patch = admin_patch_for_post(post, aud, domain="example.com")
    assert "codeinjection_head" in patch or "custom_excerpt" in patch


def test_audit_site_settings():
    raw = {"settings": [{"title": "Site", "description": "About us"}]}
    out = audit_site_settings(raw, "https://example.com")
    assert out["site_title"] == "Site"
    assert "missing_default_og_image" in out["issues"]
