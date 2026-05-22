# Outreach repo inspirations (Luminara-native only)

Concepts taken from open-source cold-email projects — **no code copied**, no separate apps integrated.

| Source | What we took | Luminara surface |
|--------|----------------|------------------|
| [openoutreach](https://github.com/ahanikotb/openoutreach) | Open pixel, click redirect, reply removes from sequence | `outreach_tracking.py`, `reply_stop.py`, email send path |
| [coldjot](https://github.com/dropocol/coldjot) | Gmail reply notifications, timeline, send window | Send window on follow-up cron; engagement events |
| [claude-coach-kit](https://github.com/krishna-build/claude-coach-kit) | Stop rules on convert, lifecycle memory | Reply-stop + `luminara_memory` lessons |
| [Email-automation](https://github.com/PaulleDemon/Email-automation) | Scheduled sequences, outreach tool patterns | Existing sequences + APScheduler + Hermes cron |
| [coldoutboundskills](https://github.com/growthenginenowoslawski/coldoutboundskills) | Spam checker, list quality, positive reply rate, weekly ops | `spam_checker.py`, `list_quality.py`, copilot commands, skill |

## New modules

- `services/lead_gen/spam_checker.py` — draft grade A–D
- `services/lead_gen/list_quality.py` — pre-bulk scorecard
- `services/lead_gen/reply_stop.py` — cancel follow-ups on reply
- `services/lead_gen/outreach_tracking.py` — pixel + link wrap
- `services/lead_gen/send_window.py` — 09:00–17:00 queue guard
- `services/lead_gen/spintax.py` — `{option A|option B}` in copy

## Env (optional)

```bash
LUMINARA_TRACKING_BASE_URL=https://your-tunnel.example.com
LUMINARA_TRACKING_SECRET=change-me
LUMINARA_SEND_WINDOW_START=09:00
LUMINARA_SEND_WINDOW_END=17:00
LUMINARA_SEND_TZ=Australia/Melbourne
```

## Metrics

Campaign analytics now includes **positive_reply_rate** (replies / sent engagement events) — the metric cold outbound operators optimize for.
