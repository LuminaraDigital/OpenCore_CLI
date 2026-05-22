# Luminara × Paperclip (patterns only)

Inspired by [Paperclip](https://paperclip.ing/) — human control plane for AI labor. We adopt **org + goals + observability** without running a second Node control plane.

## Mapped features

| Paperclip | Luminara |
|-----------|----------|
| Goal alignment (mission → task) | `services/luminara_goal_context.py` + copilot system prompt + chat **GoalContextStrip** |
| SKILLS.md discovery | Hermes `skills/` + `luminara-goal-alignment`, `luminara-outreach-ops`, `opencore-employees` |
| Org chart | `employees.yaml` + `agent/employees.py` + kanban assignees |
| Heartbeats | `agent/heartbeat.py`, cron jobs, `outreach tick`, morning briefing |
| Cost control | `budget_usd_month` per employee + `BudgetGuard` |
| Tickets / audit | Approvals + `AuditLog` + send log |
| Governance | Approval cards for bulk outreach (`LUMINARA_TOOL_GUARD`) |
| BYO agent | Hermes / OpenCore runtime + Copilot bridge |

## What we did not add (by design)

- No duplicate sidebar “company dashboard” — goal strip lives in **chat header**; outreach tools in **Leads → Campaigns**.
- No separate Paperclip server — patterns are native to FastAPI + desktop.

## Agent superpowers (no new nav items)

- System prompt receives **goal stack** on every copilot turn.
- Outreach: preview timeline, blacklist, domain doctor, Gmail reply watch — via chat phrases or Leads Campaigns tab.
- Skills teach **which SKILL.md to load** for domain work.

## Multi-company

Use Hermes **profiles** (`profile_id` on leads, DNA, connectors) — same isolation idea as Paperclip companies.

## Remote inference

VPS Ollama: `docs/LUMINARA_VPS_OLLAMA.md`, Settings → **Ollama (local or VPS)**, `deploy/install_ollama_vps.sh`.
