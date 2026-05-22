# Pillar 5 — AI Employee Content Assignment

The CEO (main Luminara session) assigns content briefs to **content-publisher**, who researches, writes, and publishes to Ghost CMS — with **Task Brain** tracking (cost, status, published URL) and monthly budget caps.

## content-publisher employee

Defined in `employees.yaml.example`. Copy to `~/.luminara/employees.yaml` if you have not already.

| Field | Value |
|-------|--------|
| Model | `groq/llama-3.3-70b` |
| Budget | $25 USD / month |
| Skills | `ghost-publisher`, `seo-aeo-geo` |
| Toolsets | `file`, `web`, `search`, `skills` (includes `ghost_publish`) |

## Delegate a brief (CLI)

```bash
luminara employees ask content-publisher "Write and publish a 1000-word article about why Melbourne SMEs are losing leads from slow websites. Target keyword: website speed Melbourne SME. Tags: seo, web-performance, melbourne."
```

Output includes:

- **Task id** — row in `~/.luminara/opencore_tasks.db`
- **Cost** — USD for the run (counts toward $25/mo budget)
- **Published URL** — when the agent ends with `Published URL: https://...`

Inspect the task:

```bash
luminara tasks list
luminara tasks show <task-id>
```

## CEO delegation (in session)

```
delegate_task goal="Assign content-publisher: <brief>" ...
```

Or natural language: *"Ask content-publisher to publish the Melbourne website speed article."*

## Workflow

```mermaid
flowchart LR
  CEO[CEO / main agent]
  CP[content-publisher]
  TB[Task Brain]
  Ghost[Ghost CMS]
  CEO -->|employees ask / delegate| CP
  CP -->|web search| Research
  CP -->|ghost_publish| Ghost
  CP --> TB
  TB -->|cost status published_url| CEO
```

1. CEO or **seo-specialist** supplies brief (keyword, angle, tags, visibility).
2. **content-publisher** researches via `web_search` / `web_extract`.
3. Writes HTML article with H1, sections, CTA to luminaradigital.io.
4. Publishes with `ghost_publish` (draft or publish per brief).
5. Logs URL to `~/.luminara/agents/content-publisher/memories/MEMORY.md`.
6. Task Brain stores `published_url` in `result` JSON.

## Prerequisites

- `GHOST_URL` + `GHOST_ADMIN_API_KEY` in `~/.luminara/.env`
- Groq (or configured provider) API key for `groq/llama-3.3-70b`
- Skills toolset enabled for the employee (default for content-publisher)

## Related pillars

| Pillar | Integration |
|--------|-------------|
| 1 | `ghost-publisher` skill + `ghost_publish` tool |
| 3 | Member webhooks when readers subscribe |
| 4 | Paid tiers + gated playbooks (`visibility: paid`) |
| 5 | This employee + Task Brain |

## Skills

- `skills/ghost-publisher/` — publish procedure
- `skills/seo-aeo-geo/` — keyword + schema guidance
- `skills/content-assignment/` — CEO playbook for briefs
