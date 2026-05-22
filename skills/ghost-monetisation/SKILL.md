---
name: ghost-monetisation
description: Ghost paid tiers, MRR tracking, and weekly Telegram.
version: "1.0.0"
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [ghost, stripe, mrr, monetisation, newsletter]
---

# Ghost Monetisation Skill

Runs the Luminara Digital Knowledge Hub revenue layer: Ghost membership tiers (Stripe), paid post gating, MRR/churn metrics, and weekly Telegram summaries.

## When to Use

- First-time setup of paid tiers after Stripe is connected in Ghost Admin.
- Checking MRR, paid member count, or 7-day churn.
- Gating a playbook or template post to paid members.
- Triggering or debugging the weekly revenue Telegram report.

## Prerequisites

- `GHOST_URL` and `GHOST_ADMIN_API_KEY` in `~/.luminara/.env`
- Stripe connected: Ghost Admin → Settings → Membership → Connect Stripe
- For Telegram reports: `TELEGRAM_BOT_TOKEN` + `LUMINARA_GHOST_REVENUE_TELEGRAM_CHAT_ID`

## Product tiers (catalog)

| Tier | AUD/mo | Notes |
|------|--------|-------|
| Free Member | $0 | Newsletter — Ghost default, not API-created |
| Luminara Insider | $29 | Playbooks, audits, case studies |
| Agency Partner | $149 | White-label, strategy call, priority DM |

## How to Run

1. **Setup tiers** (once): `ghost_monetisation` with `action=setup_tiers`
2. **Gate content**: `action=gate_post` + `post_id`, or `ghost_publish` with `visibility=paid`
3. **Metrics**: `action=metrics`
4. **Weekly report**: `action=weekly_report` (or wait for Monday cron)

Script: `skills/ghost-monetisation/scripts/setup_tiers.py` (non-interactive).

## Quick Reference

| action | Purpose |
|--------|---------|
| `catalog` | Show tier definitions |
| `setup_tiers` | Create Insider + Partner in Ghost |
| `list_tiers` | List tiers from Admin API |
| `metrics` | MRR, counts, tier breakdown |
| `weekly_report` | Telegram + MEMORY.md |
| `gate_post` | Set post visibility paid |

## Procedure

1. Confirm Stripe is connected in Ghost Admin before `setup_tiers`.
2. Run `setup_tiers`; fix any API errors (currency, duplicate names).
3. Publish playbooks with `ghost_publish` and `visibility=paid` or gate existing posts.
4. Pair with `ghost-member-intelligence` webhooks for signup follow-up.
5. Verify `memories/MEMORY.md` has `## [Ghost Revenue]` after first weekly report.

## Pitfalls

- Paid tiers without Stripe show in Admin but cannot checkout.
- MRR is estimated from member subscription amounts in Ghost Admin API.
- Churn needs at least two weekly snapshots in `ghost_revenue_snapshots.jsonl`.

## Verification

```bash
curl http://127.0.0.1:8742/ghost-monetisation/status
curl http://127.0.0.1:8742/ghost-monetisation/metrics
```
