---
name: content-assignment
description: CEO briefs for content-publisher and Task Brain.
version: "1.0.0"
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [content, employees, ghost, delegation]
---

# Content Assignment Skill

How the CEO assigns Ghost CMS content work to **content-publisher** with Task Brain tracking and budget controls.

## When to Use

- Publishing SEO articles, case studies, or newsletter posts to Ghost.
- Handing off a content brief from the main session without writing the article yourself.
- Auditing what was published, spend, or URLs from past assignments.

## Prerequisites

- `~/.luminara/employees.yaml` includes `content-publisher` (see repo `employees.yaml.example`).
- Ghost Admin API keys configured.
- Provider key for the employee model (e.g. `GROQ_API_KEY`).

## How to Run

**CLI (tracked task):**

```bash
opencore employees ask content-publisher "Write and publish … Target keyword: …. Tags: seo, melbourne."
```

**From CEO agent:**

Use `delegate_task` or ask the user to run the CLI above; prefer **content-publisher** for full write+publish, **seo-specialist** for audits/briefs only.

## Brief template

Include in every assignment:

1. Topic + target keyword
2. Word count (~800–1200)
3. Tags (comma-separated)
4. Visibility: `public`, `members`, or `paid`
5. CTA (default: luminaradigital.io contact)

## Quick Reference

| Role | Use for |
|------|---------|
| seo-specialist | Audits, briefs, schema, no full publish |
| content-strategist | Sequences, calendars, copy drafts |
| content-publisher | Research + write + `ghost_publish` |

| Command | Purpose |
|---------|---------|
| `opencore employees status` | Budget remaining |
| `opencore tasks show <id>` | Cost + published_url |

## Procedure

1. Confirm content-publisher is enabled and under budget.
2. Send brief via `employees ask` with keyword and tags.
3. Verify stderr line: `task <uuid> · $cost · <url>`.
4. `opencore tasks show <uuid>` — `result.published_url` should be set.
5. Optional: read `agents/content-publisher/memories/MEMORY.md`.

## Pitfalls

- Exceeding $25/mo budget blocks delegation until next month.
- Without Ghost env vars, publish step fails — check `ghost_publish` tool availability.
- Draft vs publish: say "publish live" or "draft only" explicitly in the brief.

## Verification

```bash
opencore employees list | findstr content-publisher
opencore employees status
```
