---
name: seo-aeo-geo
description: "SEO, AEO, and GEO audits plus deliverable templates."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [seo, aeo, geo, search, schema, llms-txt, luminara]
    category: productivity
    related_skills: [luminara-agency, opencore-ceo, ghost-publisher, ghost-monetisation, content-assignment, ghost-mcp]
---

# SEO / AEO / GEO Skill

OpenCore's flagship search visibility skill. Covers **technical SEO** (crawl, speed, structure), **AEO** (answer boxes and featured snippets), and **GEO** (generative / LLM-powered search). Use native tools: `read_file`, `patch`, `search_files`, `web_extract`, `browser_navigate`, `terminal` — not raw `curl`/`grep` unless the host lacks tooling.

## When to Use

Activate when the user:

- Mentions **SEO**, **AEO**, **GEO**, **search rankings**, or **Google traffic**
- Wants to be found on **Google**, **Bing**, or **AI search** (ChatGPT, Perplexity, Gemini, etc.)
- Asks about **llms.txt**, **schema markup**, or **structured data**
- Wants to **improve website visibility** or audit a site

**Example triggers:** "audit my SEO", "featured snippet", "llms.txt", "Core Web Vitals", "schema for FAQ".

## Prerequisites

- Site URL or repo path for audits.
- Templates live in `skills/seo-aeo-geo/templates/` — copy and customise per client.
- For live checks: `web_extract` or `browser_navigate` on public URLs; validators linked below.
- Delegate heavy content rewrites to `seo-specialist` employee if configured (`opencore employees ask seo-specialist …`).

## Quick Reference

| Goal | Section | Key deliverable |
|------|---------|-----------------|
| Site health | §1 Technical audit | Checklist report |
| Ghost CMS | §1b Ghost workflow | Sitemap + API audit + patches |
| Snippets / voice | §2 AEO | FAQ schema + concise answers |
| LLM citations | §3 GEO | `llms.txt`, entity markup, authority |
| Files to ship | §4 Templates | `templates/*.template` |

---

## Ghost CMS SEO Workflow

When auditing a **Ghost** site (e.g. luminaradigital.io), use `ghost_seo` or `services/ghost_cms/seo_feed.py` — not raw `curl`.

### Audit procedure

1. **Sitemap** — `GET {GHOST_URL}/sitemap.xml` (parsed automatically by `ghost_seo action=audit`).
2. **Posts** — Admin API published posts (`include` tags, authors) or Content API:
   `GET {GHOST_URL}/ghost/api/content/posts/?key={GHOST_CONTENT_API_KEY}&include=tags,authors`
3. **Per-post checks:**
   - `custom_excerpt` or `meta_description` (meta description)
   - `meta_title` (OG title)
   - `feature_image` (OG image)
   - `codeinjection_head` contains Article JSON-LD (`@type` Article)
4. **Site settings** — Admin `GET /ghost/api/admin/settings/` for site title, description, default OG image, Twitter card.
5. **Output** — SEO audit report, posts needing updates, Admin API patch objects (`custom_excerpt`, `meta_title`, `codeinjection_head`).

```bash
# Agent tool
ghost_seo action=audit
ghost_seo action=audit apply_patches=true max_patches=5

# API
curl -X POST http://127.0.0.1:8742/ghost-cms/seo/audit
```

Patch one post: `ghost_seo action=apply_patch post_id=<uuid-or-slug>`.

Templates: `templates/article-schema.jsonld.template` — filled by `generate_article_schema_jsonld()`.

### llms.txt from Ghost posts

1. Pull all published posts (Admin or Content API).
2. Format:

```markdown
# Luminara Digital
## Posts
- [Title](url): excerpt
```

3. Publish as Ghost **page** slug `llms-txt`, visibility `public`:

```bash
ghost_seo action=llms_txt
# or: curl -X POST http://127.0.0.1:8742/ghost-cms/seo/llms-txt
```

Map `/llms.txt` → `/llms-txt/` via CDN or Ghost redirect if crawlers expect the root path.

Script: `skills/seo-aeo-geo/scripts/ghost_seo_audit.py` (non-interactive audit JSON).

Pair with **content-publisher** for rewrites and **ghost_publish** for meta fixes on new posts.

For live Ghost Admin operations in chat (browse members, create posts), use **ghost-mcp** MCP tools (`posts_browse`, `members_browse`, …) — see `docs/GHOST_MCP.md`.

---

## Section 1: Technical SEO Audit Checklist

When asked to **audit a site**, work through this list in order. Record **Pass / Fail / N/A** plus one-line fix per item.

Use `read_file` on HTML/templates, `search_files` for `robots.txt` / `sitemap.xml`, and `web_extract` or `browser_navigate` for production URLs.

### 1. Crawlability

- `robots.txt` exists, returns 200, does not block critical paths.
- `sitemap.xml` (or index) submitted; URLs match canonical site section.
- No accidental `noindex` on money pages; staging blocked from index.

### 2. Core Web Vitals

| Metric | Good target | Common fixes |
|--------|-------------|--------------|
| LCP | ≤ 2.5s | Optimise hero image, preload LCP element, reduce TTFB |
| INP (replaces FID) | ≤ 200ms | Break long JS tasks, defer non-critical scripts |
| CLS | ≤ 0.1 | Set width/height on images/embeds, reserve ad space |

Measure with PageSpeed Insights / CrUX; fix in theme, CDN, or hosting.

### 3. Meta tags

- **Title:** 50–60 characters, primary keyword, unique per URL.
- **Meta description:** 150–160 characters, compelling + keyword where natural.
- **Canonical:** one canonical per indexable URL; no conflicting chains.

### 4. Heading structure

- One **H1** per page, aligned with intent.
- Logical **H2–H6** hierarchy (no skipped levels for styling only).

### 5. Internal linking

- Important pages within **≤ 3 clicks** from home.
- Descriptive **anchor text** (not only "click here").
- Find **orphan pages** via crawl or `search_files` + sitemap compare.

### 6. Schema markup

Add JSON-LD where content supports it (see §4 templates):

- **Article** — blog posts, news.
- **FAQPage** — FAQ sections (pairs with AEO).
- **LocalBusiness** — location businesses.
- **Product** — e-commerce PDPs.

### 7. Mobile

- Viewport meta present.
- Tap targets ≥ 48px; readable font sizes without horizontal scroll.

### 8. Page speed

- Compress images (WebP/AVIF where supported).
- **Lazy-load** below-fold media.
- **CDN** + browser/server **caching** headers.

### 9. HTTPS

- Full site on HTTPS; fix **mixed content**.
- Short **redirect chains** (http→https→www ideally one hop).

### 10. Structured data testing

Validate after changes:

- Google Rich Results Test: https://search.google.com/test/rich-results
- Schema.org validator: https://validator.schema.org/

Deliverable: markdown audit table (10 rows) + prioritised fix list (P0–P2).

---

## Section 2: AEO Implementation

**Answer Engine Optimisation** targets featured snippets, People Also Ask, and voice answers.

For each page that should win answer-box traffic:

1. **Identify the primary question** the page answers (one per page or section).
2. **Add FAQ schema** — use `templates/faqpage-schema.jsonld.template`.
3. **Write a concise answer (40–60 words)** at the top of the main content (direct, factual).
4. **Structure:** question as **H2**, answer in the next paragraph (no fluff before the answer).
5. **Title tag:** include the question (or close variant) naturally.

**Quality bar:** answer must stand alone if read aloud; avoid "In this article we will…".

Verify with Rich Results Test after `patch` deploys.

---

## Section 3: GEO Implementation (LLM search)

**Generative Engine Optimisation** improves how LLMs retrieve and cite your brand.

| Action | Detail |
|--------|--------|
| **llms.txt** | Machine-readable site map for AI crawlers — `templates/llms.txt.template` |
| **AI-readable structured data** | Same JSON-LD as SEO; prefer explicit `Organization`, `Person`, `WebSite` |
| **Direct answers** | Lead with definitions, steps, and facts (LLMs quote concise blocks) |
| **Entity markup** | `Person`, `Organization`, `Place` where relevant |
| **/about page** | Who you are, founders, location, founding date, verifiable facts for citation |
| **Authority signals** | Consistent NAP, LinkedIn, industry directories, earned Wikipedia/Wikidata where eligible |

**robots.txt:** allow or disallow AI bots explicitly — see `templates/robots.txt.template` (GPTBot, ClaudeBot, Google-Extended, etc.). Match client policy.

Do not claim rankings on AI engines; GEO is emerging — measure via branded search in AI tools and referral logs.

---

## Section 4: Deliverable Templates

Copy from `skills/seo-aeo-geo/templates/`, replace `{{PLACEHOLDERS}}`, deploy to site root or theme.

| File | Purpose |
|------|---------|
| `llms.txt.template` | AI crawler guidance |
| `local-business-schema.jsonld.template` | Local SEO |
| `article-schema.jsonld.template` | Blog / editorial |
| `faqpage-schema.jsonld.template` | FAQ + AEO |
| `robots.txt.template` | Crawlers + optional LLM rules |

After editing, use `read_file` to verify paths and `patch` to commit in the client repo.

---

## Procedure

1. Clarify URL, market (country/language), and business type.
2. Run **§1 audit** (or subset if user asked narrowly).
3. If snippets/voice → apply **§2** on priority URLs.
4. If AI visibility → apply **§3** + ship `llms.txt`.
5. Output: audit summary, files changed, validation links, 30-day next steps.

## Pitfalls

- Do not block all AI bots without client approval (may reduce GEO reach).
- Do not stuff keywords in schema invisible to users (spam risk).
- Do not copy competitor schema blindly — match on-page content.
- H1 multiple times or empty titles fail audits silently in CMS exports.

## Verification

- [ ] All 10 audit items addressed or marked N/A
- [ ] Schema validates (Rich Results / Schema.org)
- [ ] `llms.txt` reachable at `/llms.txt` if GEO requested
- [ ] AEO pages have 40–60 word answer + FAQ JSON-LD
- [ ] `robots.txt` and sitemap consistent with index strategy
