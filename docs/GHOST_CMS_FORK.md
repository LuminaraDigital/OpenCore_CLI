# Forking Ghost CMS (MIT) for Luminara

[TryGhost/Ghost](https://github.com/TryGhost/Ghost) is **MIT licensed**. You may fork, modify, and redistribute with license + copyright notice preserved.

Luminara’s default path is the **built-in native CMS** (`docs/LUMINARA_CMS.md`) so agents work without Node blog infrastructure. When you want the full Ghost theme stack, membership UI, and Stripe-native checkout on your own domain, use a **self-hosted fork**.

## Recommended workflow

1. Fork `https://github.com/TryGhost/Ghost` to `LuminaraDigital/ghost` (or your org).
2. Apply branding/theme changes in the fork; deploy with `ghost-cli` on your VPS (`docs/GHOST_CMS_PUBLISHING.md`).
3. Create a Ghost **custom integration** → Admin API key.
4. Point Luminara at the fork:

```env
LUMINARA_CMS_MODE=ghost
GHOST_URL=https://blog.luminaradigital.io
GHOST_ADMIN_API_KEY=<id>:<secret>
```

5. Register webhooks to Luminara (`docs/GHOST_MEMBER_WEBHOOKS.md`).

## What stays in OpenCore / Luminara repo

| In repo | Role |
|---------|------|
| `services/luminara_cms/` | Native CMS + enhancements |
| `services/ghost_cms/` | Admin API client, SEO, monetisation, webhooks |
| `tools/ghost_*.py` | Agent tools (facade picks native vs external) |
| Ghost.build CLI | Postgres forks (`services/ghost_build/`) |

We do **not** vendor the full Ghost Node monorepo inside OpenCore_CLI (size, release cadence). The fork lives in its **own repository**; Luminara integrates via API.

## MIT attribution

When distributing a Ghost fork, include Ghost’s `LICENSE` and copyright. Luminara’s own NOTICE already credits upstream Hermes; add Ghost CMS credit in your fork’s README if you ship a branded distribution.

## Enhancements vs stock Ghost

Luminara adds regardless of engine:

- Employee publishing (`seo-specialist`, `content-publisher`)
- `MEMORY.md` member/publish logs
- Instant Telegram on signup/conversion
- Lead CRM upsert
- SEO audit / `llms.txt` / batch gating tools
- HEARTBEAT content + MRR schedules
- Optional Ghost MCP preset

Native mode runs these without external Ghost; external mode adds Ghost themes + Stripe membership UI on your site.
