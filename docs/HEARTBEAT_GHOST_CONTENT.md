# Pillar 2 — HEARTBEAT.md Ghost content scheduler

Autonomous content cadence: **no Ghost Admin UI, no separate calendar** — tasks live in `~/.luminara/HEARTBEAT.md` and sync into the Hermes **cron** store. The desktop backend runs cron ticks every 60s.

## Quick setup

1. Copy the bundled example (first run of setup may do this):
   ```bash
   cp skills/opencore-defaults/HEARTBEAT.md.example ~/.luminara/HEARTBEAT.md
   ```
   Or append blocks from `skills/opencore-defaults/HEARTBEAT.ghost-content.md`.

2. Uncomment a task, set `Enabled: true`, set `Notify: telegram:<your_chat_id>`.

3. Ensure Ghost CMS keys in `~/.luminara/.env` (see `docs/GHOST_CMS_PUBLISHING.md`).

4. Restart Luminara backend — sync runs on startup via `register_default_luminara_jobs()`.

5. Optional: `POST http://127.0.0.1:8742/heartbeat/sync` or `GET /heartbeat/status`.

## Default Ghost tasks (commented in example)

| Slug | Schedule | Purpose |
|------|----------|---------|
| `ghost-weekly-seo-post` | Every Monday 7am | 1200w SEO article → Ghost |
| `ghost-case-study-monthly` | First Tuesday 9am | Case study from MEMORY.md |
| `ghost-newsletter-digest` | Every Thursday 10am | Weekly digest for members |

## Schedule phrases

- `every monday at 7am`
- `first tuesday of month at 9am` → cron `0 9 1-7 * 2`
- `daily at 08:00`, `every 4 hours`, `0 9 * * *`

## What runs the agent

Synced cron jobs get:

- Enriched prompt (Ghost + `ghost_publish` instructions)
- Skills: `ghost-publisher`, `seo-aeo-geo`, `luminara-agency`
- Toolsets: `skills`, `web`, `search`, `file`, `memory`, `terminal`
- Delivery via `Notify:` (e.g. `telegram:123456789`)

## ROI

Consistent AU/SEA content machine: research → write → publish → Telegram summary — without a full-time content manager.

## Gateway vs desktop

- **Gateway** also syncs HEARTBEAT every ~15 min on its cron ticker.
- **Luminara Desktop backend** syncs on startup + every 15 min + runs `cron.tick` every 60s (no gateway required).

## Code

- `agent/heartbeat.py` — parse, normalize schedules, sync, Ghost enrichment
- `hermes_cli/luminara_cron.py` — `sync_luminara_heartbeat_jobs()`
- `apps/backend/app/jobs/scheduler.py` — `heartbeat_sync` + `hermes_cron_tick` jobs
