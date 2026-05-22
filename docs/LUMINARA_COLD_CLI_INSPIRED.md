# Luminara × cold-cli (patterns only)

Inspired by [andersmyrmel/cold-cli](https://github.com/andersmyrmel/cold-cli) — we adopt **scheduling, deliverability, and agent-friendly ops** without shipping a separate Go binary.

## What we took

| cold-cli idea | Luminara implementation |
|---------------|-------------------------|
| `doctor` (MX/SPF/DKIM/DMARC) | `POST /leads/domain-doctor` · copilot: "domain doctor" |
| Eager `send_at` timeline | `build_eager_schedule()` stored on apply · `POST /leads/campaigns/preview` |
| `{{placeholders}}` + validation | `services/lead_gen/template_placeholders.py` · `POST /leads/templates/validate` |
| Global blacklist | `~/.hermes/outreach/blacklist.json` · `GET/POST/DELETE /leads/blacklist` |
| `stop_on_domain_reply` | Lead meta flag + `cancel_followups_on_domain_reply()` on reply events |
| `send_days` + per-lead timezone | `send_window.is_send_day()` · `meta.schedule_timezone` |
| Send gaps 90–140s | `LUMINARA_SEND_GAP_MIN` / `LUMINARA_SEND_GAP_MAX` between eager steps |
| Unified `tick` | `POST /leads/outreach/tick` · cron `scripts/luminara_outreach_tick.py` every 15m |

## API (desktop backend)

```
POST /leads/outreach/tick          { "profile_id": "default" }
POST /leads/campaigns/preview      { "profile_id", "template_id", "lead_ids"? }
POST /leads/domain-doctor          { "email": "you@domain.com" }
POST /leads/templates/validate     { "template_text": "..." }
GET  /leads/blacklist
POST /leads/blacklist              { "email"? , "domain"? }
DELETE /leads/blacklist?email=&domain=
```

## Copilot phrases

- "domain doctor you@company.com"
- "preview campaign schedule legal"
- "outreach tick"
- "blacklist status"

## Env

See `deploy/luminara-secrets.env.example`:

- `LUMINARA_SEND_GAP_MIN` / `LUMINARA_SEND_GAP_MAX`
- `LUMINARA_OUTREACH_TICK_CRON` (default `*/15 * * * *`)

## Lead meta knobs

```json
{
  "schedule_timezone": "Australia/Melbourne",
  "send_days": "mon,tue,wed,thu,fri",
  "stop_on_domain_reply": true,
  "eager_schedule": [ { "sequence_index": 1, "send_at": "..." } ]
}
```

## YAML sequences (power users)

Drop `*.yaml` in:

- `sequences/` (repo examples)
- `~/.hermes/sequences/` or `~/.luminara/sequences/` (profile home)

See `sequences/example-trades.yaml`. Templates appear in Leads → Campaigns with a **YAML** badge.

## Not ported (yet)

- Multi-account round-robin / account stickiness (needs connector pool design)
- Full Paperclip ticket UI (we use approvals + audit log instead)
