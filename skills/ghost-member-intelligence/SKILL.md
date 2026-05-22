---
name: ghost-member-intelligence
description: Ghost newsletter webhooks to leads and follow-up.
version: "1.0.0"
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [ghost, newsletter, crm, webhooks]
---

# Ghost Member Intelligence Skill

Routes Ghost CMS `member.added`, `member.updated`, and `post.published` webhooks into OpenCore: MEMORY.md audience log, Luminara audience leads, and employee follow-ups.

## When to Use

- Setting up Ghost → OpenCore webhooks on a VPS or local backend.
- Reviewing a new subscriber or paid conversion in MEMORY or the leads pipeline.
- Tuning **sales-coach** / **lead-gen-specialist** welcome or nurture drafts after a Ghost event.

## Prerequisites

- Luminara backend running (`uvicorn app.main:app` on port 8742 or proxied).
- `GHOST_WEBHOOK_SECRET` matching Ghost Admin webhook secret.
- `LUMINARA_WEBHOOK_PUBLIC_BASE` for full webhook URLs in diagnostics.
- Optional: `LUMINARA_GHOST_PROFILE_ID` for CRM profile scoping.

## How to Run

1. Register webhooks in Ghost Admin (see `docs/GHOST_MEMBER_WEBHOOKS.md`).
2. Confirm health: `GET /opencore/webhooks/ghost/health`.
3. On each signup, read `~/.luminara/memories/MEMORY.md` § `[Ghost Members]` and the audience lead in Luminara leads UI.

Employees are delegated automatically when `GHOST_WEBHOOK_SYNC_DELEGATE=1` (default).

## Quick Reference

| Event | MEMORY line | Employees |
|-------|-------------|-----------|
| member.added | New free/paid member | sales-coach, lead-gen-specialist |
| member.updated (paid) | Paid conversion + MRR | sales-coach |
| post.published | Published post title/slug | marketing-manager (optional) |

## Procedure

1. Use `read_file` on `memories/MEMORY.md` and search `[Ghost Members]`.
2. List leads with Ghost source via Luminara API or `hermes` leads tooling; filter `research_notes` for `source: ghost_newsletter`.
3. For manual follow-up, `delegate_task` to **sales-coach** with member email, tier, and latest post slug from the log line.
4. Do not send email without approval — drafts only.

## Pitfalls

- **ghost.build** Postgres is unrelated — do not confuse with Ghost CMS webhooks.
- Webhooks require HTTPS on production; signature verification fails if secret mismatches.
- Empty `LUMINARA_GHOST_PROFILE_ID` uses the first Business DNA profile.

## Verification

- `GET /ghost-cms/status` shows `webhook_urls` when base URL is configured.
- New test member produces a dated `###` line under `[Ghost Members]`.
