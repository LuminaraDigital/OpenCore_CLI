# Pillar 6 — SEO/AEO/GEO feed from Ghost

Ghost ships sitemaps, Open Graph, and theme-level structured data. OpenCore **audits and enhances** that output: Article JSON-LD, `llms.txt`, meta fixes via Admin API.

## Tools

| Tool | Actions |
|------|---------|
| `ghost_seo` | `audit`, `llms_txt`, `apply_patch` |
| `ghost_publish` | Set `meta_title`, `meta_description`, `custom_excerpt` on new posts |

Skill: `seo-aeo-geo` — § **Ghost CMS SEO Workflow**.

## Quick start

```bash
# Full audit (sitemap + posts + settings + patch suggestions)
ghost_seo action=audit

# Auto-fix up to 5 posts (meta + Article schema in codeinjection_head)
ghost_seo action=audit apply_patches=true max_patches=5

# Publish llms.txt as page /llms-txt/
ghost_seo action=llms_txt

# Fix one post
ghost_seo action=apply_patch post_id=my-post-slug
```

REST:

```bash
curl -X POST http://127.0.0.1:8742/ghost-cms/seo/audit
curl -X POST http://127.0.0.1:8742/ghost-cms/seo/llms-txt
```

## Env

```bash
GHOST_URL=https://blog.luminaradigital.io
GHOST_ADMIN_API_KEY=<id:secret>
GHOST_CONTENT_API_KEY=<optional for public reads>
```

## Audit checks

| Check | Ghost field |
|-------|-------------|
| Meta description | `custom_excerpt` / `meta_description` |
| OG title | `meta_title` |
| OG image | `feature_image` |
| Article schema | `codeinjection_head` JSON-LD |
| Sitemap coverage | Compare post URLs vs `sitemap.xml` |

## ROI

Published Ghost content becomes **AI-discoverable** (GEO/AEO): `llms.txt` for LLM crawlers, Article schema for rich results, consistent OG for social — same playbook as client VitasMMA audits, applied to Luminara’s own site.
