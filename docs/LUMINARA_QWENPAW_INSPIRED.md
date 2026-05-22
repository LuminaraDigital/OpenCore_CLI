# QwenPaw-inspired agent features (Luminara-native)

Concepts adapted from [QwenPaw](https://github.com/agentscope-ai/QwenPaw) — **not** embedded; implemented on Luminara data and UX.

## 1. Persistent memory

**Path:** `~/.luminara/memory/<profile_id>/`

| File | Purpose |
|------|---------|
| `preferences.json` | Tone, send window, ICP notes |
| `lessons.jsonl` | Lessons learned (reflection loop) |
| `campaign_results.jsonl` | Roll-ups after campaign / bulk apply |
| `session_notes.jsonl` | Morning briefings & session summaries |

**API:** `GET /memory/context`, `POST /memory/preferences`, `POST /memory/lessons`

**Agent:** Injected into copilot system prompt via `format_memory_context()`.

## 2. Autonomous scheduler

| Job | Schedule | Script |
|-----|----------|--------|
| Morning briefing | `0 8 * * *` (configurable) | `scripts/luminara_morning_briefing.py` |
| Sequence follow-ups | `0 9 * * *` | `scripts/luminara_sequence_followups.py` |
| Weekly intel | Mon 07:00 | `scripts/luminara_weekly_intel.py` |

**Backend APScheduler:** `morning_briefing` job uses `LUMINARA_BRIEFING_TZ` (default `Australia/Melbourne`) and `LUMINARA_BRIEFING_HOUR` (default `8`).

**Endpoint:** `POST /intelligence/morning-briefing` — real pipeline counts, queues follow-ups, saves report `morning_briefing`.

## 3. Tool confirmation guard

**Env:** `LUMINARA_TOOL_GUARD=1` (default on)

Dangerous chat intents (bulk sequence, launch outreach, queue follow-ups, bulk approve) emit **`requestToolConfirmation`** in the copilot stream. The UI shows **Confirm & run** / **Cancel**; only on approve does `execute_outreach_plan()` run.

Read-only commands (segment, send log, campaign stats) run without the card.

## 4. Reflection loop

After **bulk sequence apply** or **campaign analytics**, `reflect_campaign_run()` writes:

- A lesson line to `lessons.jsonl`
- Campaign snapshots to `campaign_results.jsonl`

No extra LLM call — deterministic summary from real stats.

## Disable / tune

```bash
LUMINARA_TOOL_GUARD=0          # skip confirmation cards
LUMINARA_BRIEFING_CRON="0 8 * * *"
LUMINARA_BRIEFING_TZ=Australia/Melbourne
LUMINARA_BRIEFING_HOUR=8
```
