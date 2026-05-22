# Luminara CMS (built-in)

You do **not** need a Ghost VPS to use CMS features in Luminara. The repo ships a **native CMS** with Ghost-compatible tools (`ghost_publish`, `ghost_seo`, `ghost_monetisation`) plus Luminara-only enhancements (MEMORY, Telegram, employees, leads).

## Modes (`LUMINARA_CMS_MODE`)

| Mode | Behavior |
|------|----------|
| `native` (default) | Always use `~/.luminara/cms/luminara_cms.db` — **no Ghost VPS** |
| `auto` | Use external Ghost if `GHOST_URL` + `GHOST_ADMIN_API_KEY` are set; otherwise native |
| `ghost` | Require external Ghost (self-hosted fork or ghost.org) |

```env
# Default — agents use ghost_publish without GHOST_URL
LUMINARA_CMS_MODE=native
```

## What native CMS includes (Ghost “superpowers”)

- Posts: draft, publish, schedule fields, visibility (`public` / `paid`), tags, SEO meta
- Members + tiers (SQLite; Stripe checkout still needs external Ghost or future Luminara billing)
- **Enhancements:** on publish → `MEMORY.md`, `post.published` intelligence; on member → Telegram + `sales-coach` (same as webhooks)
- Same agent tools and API routes — engine reported in `/ghost-cms/status`

## External Ghost (optional)

Fork [TryGhost/Ghost](https://github.com/TryGhost/Ghost) (MIT), customize, self-host, then point:

```env
LUMINARA_CMS_MODE=ghost
GHOST_URL=https://blog.example.com
GHOST_ADMIN_API_KEY=id:secret
```

See `docs/GHOST_CMS_FORK.md` for fork workflow and attribution.

## Ghost.build (separate)

**Ghost.build** = managed Postgres forks for dev/DB (`/ghost/*` API, Settings → Ghost.build). Already implemented. Not the blog CMS.

## Data location

Native DB: `~/.luminara/cms/luminara_cms.db` (profile-aware via `HERMES_HOME`).
