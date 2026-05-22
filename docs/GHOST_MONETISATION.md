# Ghost monetisation — Luminara Knowledge Hub (Pillar 4)

Turn agency IP into recurring revenue: **Ghost CMS + Stripe** for paid playbooks, templates, and courses aimed at AU/SEA SMEs.

## Product tiers

| Tier | Price | Included |
|------|-------|----------|
| **Free Member** | $0 | Weekly SEO tips, agency insights newsletter |
| **Luminara Insider** | $29 AUD/mo | Full playbook library, audit templates, case studies |
| **Agency Partner** | $149 AUD/mo | White-label templates, monthly strategy call, priority DM |

Free signup is Ghost’s default newsletter flow. Paid tiers are created via Admin API (`ghost_monetisation` tool or API).

## Setup checklist

### 1. Connect Stripe (required for paid checkout)

Ghost Admin → **Settings → Membership → Connect Stripe**

Complete Stripe onboarding for AUD (or your settlement currency). Without this, tiers can exist but checkout will fail.

### 2. Environment

```bash
GHOST_URL=https://blog.luminaradigital.io
GHOST_ADMIN_API_KEY=<id:secret>
TELEGRAM_BOT_TOKEN=<from @BotFather>
LUMINARA_GHOST_REVENUE_TELEGRAM_CHAT_ID=<your chat id>
```

Optional:

```bash
LUMINARA_GHOST_REVENUE_CRON=0 8 * * 1          # Hermes cron (Mon 08:00)
LUMINARA_GHOST_REVENUE_TZ=Australia/Melbourne  # APScheduler duplicate
GHOST_REVENUE_SEND_TELEGRAM=1
```

### 3. Create paid tiers

**Agent / CLI:**

```
ghost_monetisation action=setup_tiers
```

**API:**

```bash
curl -X POST http://127.0.0.1:8742/ghost-monetisation/setup-tiers \
  -H "Content-Type: application/json" \
  -d '{"currency":"aud"}'
```

**Python (same as your spec):**

```python
from services.ghost_cms.client import GhostCmsClient
from services.ghost_cms.tiers import ensure_luminara_tiers

ensure_luminara_tiers(GhostCmsClient(), currency="aud")
```

### 4. Gate paid content (batch)

Gate five existing public posts:

```bash
python scripts/ghost_gate_posts.py --limit 5
# or
curl -X POST http://127.0.0.1:8742/ghost-monetisation/gate-posts \
  -H "Content-Type: application/json" \
  -d '{"limit":5}'
```

### 5. Gate paid content (single)

Per post in Ghost Admin: **Access → Paid members only**, or:

```
ghost_monetisation action=gate_post post_id=<uuid>
```

Or when publishing:

```
ghost_publish action=publish visibility=paid ...
```

### 5. Member intelligence (Pillar 3)

Webhooks from Pillar 3 still feed MEMORY.md and CRM when members join or upgrade. See `docs/GHOST_MEMBER_WEBHOOKS.md`.

### 6. Weekly revenue Telegram

Automatic:

- Hermes cron: `scripts/luminara_ghost_revenue_weekly.py` (registered on backend startup)
- APScheduler: Monday 08:00 Melbourne (configurable)

Manual:

```bash
curl -X POST http://127.0.0.1:8742/ghost-monetisation/weekly-report
```

Or `ghost_monetisation action=weekly_report`.

Reports include MRR, ARR estimate, paid/free counts, 7-day new paid vs churn, tier breakdown. A line is appended to `MEMORY.md` under `## [Ghost Revenue]`.

## API routes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/ghost-monetisation/status` | Catalog + config hints |
| POST | `/ghost-monetisation/setup-tiers` | Create Insider + Partner tiers |
| GET | `/ghost-monetisation/metrics` | Live MRR + churn |
| POST | `/ghost-monetisation/weekly-report` | Run report + Telegram |
| POST | `/ghost-monetisation/gate-post` | Set post `visibility=paid` |

## Tools & skills

| Asset | Role |
|-------|------|
| `ghost_monetisation` | Agent tool (skills toolset) |
| `ghost_publish` | Posts with `visibility=paid` |
| `skills/ghost-monetisation/` | Playbook for operators |
| `skills/ghost-member-intelligence/` | Signup/upgrade webhooks |

## ROI

Recurring product revenue on top of agency services — Knowledge Hub subscribers are scored and nurtured automatically (Pillar 3) while finance gets a weekly Telegram pulse (Pillar 4).
