---
name: ghost-publisher
description: "Publish blog posts via native CMS or Ghost."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ghost, cms, seo, content, blog, luminara]
    category: marketing
    related_skills: [seo-aeo-geo, luminara-agency]
    config:
      - GHOST_URL
      - GHOST_ADMIN_API_KEY
      - GHOST_CONTENT_API_KEY
---

# Ghost Publisher Skill

Publish, update, and schedule content with **`ghost_publish`**. Default engine is **native SQLite CMS** (`LUMINARA_CMS_MODE=native`) — no Ghost VPS. Optional external Ghost uses the [Admin API](https://ghost.org/docs/admin-api/). Use after research and drafting — not instead of quality writing.

## When to Use

- **seo-specialist** or **content-strategist** finished an SEO article, case study, or agency insight
- User asks to **publish a blog post**, **schedule content**, or **update Ghost**
- **marketing-manager** coordinates a content launch (delegate write → publish)

Do **not** use for cold email (use `cold-email-personaliser`) or Ghost.build Postgres (different product — see `docs/GHOST_BUILD.md`).

## Prerequisites

1. In `~/.luminara/.env` (or run `python scripts/apply_native_cms_env.py`):

```env
LUMINARA_CMS_MODE=native
```

2. Enable tool `ghost_publish` (included in **skills** toolset). Posts live in `~/.luminara/cms/luminara_cms.db`.

**Optional external Ghost:** set `LUMINARA_CMS_MODE=auto` or `ghost`, then `GHOST_URL` + `GHOST_ADMIN_API_KEY` from Ghost Admin → Integrations. See `docs/LUMINARA_CMS.md`.

## How to Run

### Preferred: `ghost_publish` tool

| Action | Use when |
|--------|----------|
| `draft` / `create` | Save HTML for review |
| `publish` | Go live immediately |
| `schedule` | Set `published_at` (ISO8601 UTC) |
| `update` | Revise title/body/tags (`post_id` required) |
| `list` / `get` | Audit what is live |

**Visibility**

| Content | `visibility` |
|---------|----------------|
| Client case studies, SEO articles | `public` |
| Agency playbooks, member resources | `members` |
| Paid newsletter tier | `paid` |

Always set **tags** (e.g. `SEO`, `case-study`, `melbourne`) and **meta_title** / **meta_description** for SEO posts.

### Script (non-agent / CI)

```bash
python skills/ghost-publisher/scripts/publish_post.py \
  --title "How local clinics win on Google Maps" \
  --html-file ./draft.html \
  --tags SEO,healthcare \
  --action publish \
  --visibility public
```

## Quick Reference

| Field | Guideline |
|-------|-----------|
| Title | 50–60 chars where possible; primary keyword |
| Meta description | 150–160 chars |
| HTML | Semantic `<h2>`, `<p>`, lists; inline styles only if needed for email-like blocks |
| Feature image | HTTPS URL; 1200×630 recommended |
| Schedule | `published_at` like `2026-06-01T09:00:00.000Z` |

## Procedure

1. **Draft** in agent context (or load `seo-aeo-geo` templates).
2. **SEO pass** — meta title, description, slug-friendly title, internal link to luminaradigital.io where relevant.
3. **`ghost_publish` action `draft`** — confirm JSON returns post `id` and `url`.
4. **Human or CEO approval** for client-facing case studies if policy requires.
5. **`publish`** or **`schedule`** — record URL in kanban comment or client report.

## Pitfalls

- Rotating API keys after testing on shared machines.
- Publishing without `meta_description` on SEO pillar content.
- Confusing **Ghost CMS** (this skill) with **ghost.build** (Postgres CLI).
- `update` without fetching latest post first — tool auto-loads `updated_at`.

## Verification

- `ghost_publish` action `list` shows post with expected `status` and `url`.
- Open public URL in `browser_navigate` (incognito) when `visibility` is `public`.
- Content API: optional `GHOST_CONTENT_API_KEY` for read-only listing in scripts.
