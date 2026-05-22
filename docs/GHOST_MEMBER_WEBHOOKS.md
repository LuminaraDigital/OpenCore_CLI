# Ghost member intelligence (Pillar 3)

When someone joins your Ghost newsletter or upgrades to paid, OpenCore receives a webhook and runs an automated follow-up loop: **MEMORY.md** logging, **audience leads** in Luminara CRM, and background tasks for **sales-coach** and **lead-gen-specialist**.

This is **Ghost CMS** (ghost.org), not **ghost.build** Postgres — see `docs/GHOST_BUILD.md` vs `docs/GHOST_CMS_PUBLISHING.md`.

## Ghost Admin setup

1. Ghost Admin → **Settings → Integrations → Add custom integration** (or use an existing one).
2. **Add webhook** for each event (same signing secret for all three):

| Event | URL path |
|-------|----------|
| `member.added` | `https://YOUR_HOST/opencore/webhooks/ghost/member-added` |
| `member.updated` | `https://YOUR_HOST/opencore/webhooks/ghost/member-updated` |
| `post.published` | `https://YOUR_HOST/opencore/webhooks/ghost/post-published` |

3. Copy the webhook **secret** into `.env` as `GHOST_WEBHOOK_SECRET`.

## Instant Telegram on signup

When `GHOST_MEMBER_NOTIFY_TELEGRAM=1` (default) and `TELEGRAM_BOT_TOKEN` + a chat id are set, `member.added` and paid conversions send an immediate Telegram message before `sales-coach` is delegated.

```bash
GHOST_MEMBER_NOTIFY_TELEGRAM=1
LUMINARA_GHOST_MEMBER_TELEGRAM_CHAT_ID=<chat_id>
# or LUMINARA_GHOST_REVENUE_TELEGRAM_CHAT_ID / LUMINARA_TELEGRAM_CHAT_ID
```

## Environment

```bash
GHOST_URL=https://blog.example.com
GHOST_WEBHOOK_SECRET=<from Ghost webhook UI>
LUMINARA_WEBHOOK_PUBLIC_BASE=https://agent.example.com
LUMINARA_GHOST_PROFILE_ID=my-agency-profile   # optional; first DNA profile if unset
GHOST_WEBHOOK_SYNC_DELEGATE=1                  # delegate sales-coach + lead-gen on each event
GHOST_NOTIFY_POST_PUBLISHED=0                  # set 1 to ping marketing-manager on publish
```

## What runs on each event

### `member.added`

- **Instant Telegram** (when `GHOST_MEMBER_NOTIFY_TELEGRAM=1` and chat id env is set).
- Appends to `~/.luminara/memories/MEMORY.md` under `## [Ghost Members]`:
  - `### [date] New free member: email — joined via [post slug]`
- Upserts an **audience** lead (`source: ghost_newsletter`, `audience: true` in `research_notes`).
- Queues follow-ups and (if enabled) delegates:
  - **sales-coach** — personalised welcome draft (no auto-send).
  - **lead-gen-specialist** — CRM nurture / sequence recommendation.

### `member.updated`

- Detects **free → paid** conversion and logs:
  - `### [date] Paid conversion: email — tier: … — MRR +$X`
- Refreshes lead metadata and triggers **sales-coach** on conversion.

### `post.published`

- Logs publish line in MEMORY.md.
- Optional **marketing-manager** summary when `GHOST_NOTIFY_POST_PUBLISHED=1`.

## API surface

Mounted on the **Luminara Desktop backend** (default `http://127.0.0.1:8742`):

- `POST /opencore/webhooks/ghost/member-added`
- `POST /opencore/webhooks/ghost/member-updated`
- `POST /opencore/webhooks/ghost/post-published`
- `GET /opencore/webhooks/ghost/health`
- `GET /ghost-cms/status` — includes webhook path hints when `LUMINARA_WEBHOOK_PUBLIC_BASE` is set

### VPS / reverse proxy

Expose the backend (or a path prefix) over HTTPS. Example nginx location:

```nginx
location /opencore/webhooks/ghost/ {
    proxy_pass http://127.0.0.1:8742/opencore/webhooks/ghost/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Run the backend alongside your stack:

```bash
cd apps/backend
uvicorn app.main:app --host 127.0.0.1 --port 8742
```

Or use your existing Cloudflare Tunnel hostname as `LUMINARA_WEBHOOK_PUBLIC_BASE`.

## Code map

| Module | Role |
|--------|------|
| `tools/ghost_webhook_handler.py` | FastAPI routes + signature verify |
| `services/ghost_cms/member_intelligence.py` | Parse payloads, MEMORY, delegate employees |
| `services/ghost_cms/memory_log.py` | `## [Ghost Members]` section |
| `apps/backend/app/services/ghost_member_service.py` | Lead upsert in SQLite |
| `skills/ghost-member-intelligence/SKILL.md` | Agent playbook |

## Verification

```bash
curl -s http://127.0.0.1:8742/opencore/webhooks/ghost/health
curl -s http://127.0.0.1:8742/ghost-cms/status
```

Send a test payload (dev only — disable `GHOST_WEBHOOK_SECRET` or sign the body):

```bash
curl -X POST http://127.0.0.1:8742/opencore/webhooks/ghost/member-added \
  -H "Content-Type: application/json" \
  -d '{"member":{"current":{"email":"test@example.com","name":"Test","subscriptions":[]}}}'
```

Check `~/.luminara/memories/MEMORY.md` for a new line under `[Ghost Members]`.
