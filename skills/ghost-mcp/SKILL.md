---
name: ghost-mcp
description: Ghost CMS via MCP — 47 Admin API tools.
version: "1.0.0"
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [ghost, mcp, cms, members]
---

# Ghost MCP Skill

Use the **ghost-cms** MCP server for full Ghost Admin API access mid-conversation (posts, members, tags, tiers, webhooks).

## When to Use

- Browse or edit Ghost content without `ghost_publish` only.
- Member counts, tiers, newsletters, webhooks from chat.
- Prefer MCP `posts_*`, `members_*` tools over reimplementing Admin API calls.

## Prerequisites

- `mcp_servers.ghost-cms` in config — run `hermes mcp add ghost-cms --preset ghost-cms`
- `GHOST_URL` and `GHOST_ADMIN_API_KEY` in `~/.luminara/.env`
- `hermes mcp test ghost-cms` passes

## How to Run

1. Confirm MCP connected: toolset includes `mcp_ghost_cms` tools.
2. Use MCP tool names (e.g. `posts_browse`, `members_browse`, `posts_add`).
3. For Luminara-specific flows (llms.txt, tier setup), use `ghost_seo` / `ghost_monetisation` instead.

## Quick Reference

| Task | MCP tool |
|------|----------|
| List posts | `posts_browse` |
| Read post | `posts_read` |
| Create/publish | `posts_add` / `posts_edit` |
| Members | `members_browse`, `members_read` |
| Tiers | `tiers_browse` |
| Webhooks | `webhooks_browse`, `webhooks_add` |

Resources: `post://{id}`, `blog://info`, etc.

## Procedure

1. Load skill when user asks about Ghost data in chat.
2. Call MCP tools; do not duplicate with `terminal` curl unless MCP unavailable.
3. For SEO audit of public site, use `seo-aeo-geo` + `ghost_seo` alongside MCP reads.

## Pitfalls

- Env vars are `GHOST_API_URL` / `GHOST_ADMIN_API_KEY` inside MCP (mapped from `GHOST_URL`).
- MCP is stdio via `npx`; not the same as Pillar 3 HTTP webhooks.
- Destructive tools (`*_delete`) need explicit user approval.

## Verification

```bash
hermes mcp list
hermes mcp test ghost-cms
```
