---
name: luminara-outreach-ops
description: Luminara cold outreach ops — sequences, deliverability, memory.
version: 1.0.0
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [outreach, cold-email, leads]
---

# Luminara Outreach Ops Skill

Operational playbook for the **Luminara desktop agent** (not a third-party ESP).

## When to Use

- Bulk sequences, follow-ups, campaign analytics, send log
- Deliverability preflight before approve/send
- List quality before bulk apply

## Agent commands (chat)

| Intent | Example |
|--------|---------|
| Apply sequence | `Apply legal sequence to 12 leads` (confirmation card) |
| Campaign stats | `Explain campaign performance` |
| Segment | `Show warm leads in dental` |
| Follow-ups | `Queue due follow-ups` |
| Send log | `Show outreach send log` |
| Spam check | `Spam check my draft` |
| List quality | `List quality scorecard` |
| Domain doctor | `Domain doctor you@company.com` |
| Schedule preview | `Preview campaign schedule legal` |
| Outreach tick | `Run outreach tick` |
| Blacklist | `Blacklist status` |

## Gmail — two paths

| User type | Path | Where |
|-----------|------|--------|
| **Non-technical** (recommended) | Gmail + app password | Settings → Google & Gmail → Step 1 |
| **Technical** | Google OAuth | Settings → Step 2 + Connectors |

Direct outreach users to **app password** only. Mention OAuth for GA4/Ads/GSC or API Gmail — not for typical cold email setup.

## Rules

1. Use `web_search` / `read_file` for research — never invent emails.
2. Dangerous bulk actions require user confirmation in the app.
3. On **reply**, sequences stop automatically (reply-stop).
4. Follow-ups only queue inside **send window** (default 09:00–17:00 profile TZ).
5. Optional open/click tracking: set `LUMINARA_TRACKING_BASE_URL` (public HTTPS).

## APIs

- `POST /leads/{id}/check-draft` — spam/deliverability score
- `GET /leads/quality-scorecard?profile_id=`
- `GET /outreach/tracking/open/{token}.png` — open pixel
- `GET /memory/context` — persistent lessons & preferences
- `POST /leads/domain-doctor` — MX/SPF/DMARC/DKIM (cold-cli doctor)
- `POST /leads/campaigns/preview` — eager send_at timeline before activate
- `POST /leads/outreach/tick` — unified tick (window + blacklist + follow-ups)
- `GET/POST /leads/blacklist` — global do-not-contact list

## Procedure

1. Segment or score list → bulk apply sequence (confirmed).
2. Review drafts → check-draft → approve sends.
3. Cron queues day-3+ follow-ups inside send window.
4. Record replies via engagement API → auto stop sequence.
5. Weekly: campaign stats + memory reflection.
