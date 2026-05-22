---
name: opencore-employees
description: "Paperclip adapter and YAML employee delegation."
version: 1.0.0
author: OpenCore
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [opencore, employees, paperclip, multi-agent, delegation]
    category: productivity
---

# Luminara Employees Skill

Teaches how to run a multi-agent org chart: **CEO** → **specialists** → **workers**. Two paths exist: full **Paperclip** orchestration (external adapter) and the built-in **employees.yaml** system (no Paperclip).

## When to Use

- Delegate recurring specialist work (SEO, Shopify, Web3, ads) without bloating the CEO context.
- Stand up a Paperclip board where Luminara specialist agents are first-class employees.
- Enforce per-agent monthly USD budgets and audit task history.

## Prerequisites

**Built-in employees (no Paperclip):**

- `employees.yaml` at `{HERMES_HOME}/employees.yaml` (see repo `employees.yaml.example`).
- API keys for each employee's `model` provider in your OpenCore home `.env` (via `opencore setup`).
- Task Brain enabled (default) for budget tracking.

**Paperclip path:**

- Paperclip server running (see [Paperclip docs](https://github.com/paperclipai/paperclip)).
- Node.js 18+ and the Hermes adapter:

```bash
npm install -g @nousresearch/hermes-paperclip-adapter
```

- `luminara` on `PATH` (aliases: `hermes`, `opencore` for migration).
- Adapter config at `~/.hermes/paperclip-adapter.json` (or `PAPERCLIP_ADAPTER_CONFIG`).

## Org Chart Model

```
OpenCore CEO (main session / Paperclip "ceo" agent)
├── seo-specialist      — content, SEO, AEO, GEO
├── shopify-dev         — Liquid, themes, Admin API
├── web3-engineer       — contracts, TON, DeFi
├── marketing-manager   — Google/Meta Ads, analytics
└── (custom hires via employees.yaml or Paperclip UI)
```

Paperclip adds company goals, approval gates, and cross-agent messaging. YAML employees are lighter: CEO calls `delegate_to` or CLI `employees ask`.

## Built-in Employees (YAML)

List and budgets:

```bash
opencore employees list
opencore employees status
```

Delegate from the shell:

```bash
opencore employees ask seo-specialist "Audit homepage meta tags for luminara.digital"
```

From Python:

```python
from agent.employees import get_employee_manager
mgr = get_employee_manager()
result = mgr.delegate_to("shopify-dev", "Fix cart drawer z-index in theme.liquid")
```

Each employee entry supports: `name`, `role`, `model`, `budget_usd_month`, `soul`, `enabled`, optional `skills` (list), optional `toolsets` (list).

**content-publisher** — Ghost write + publish (`ghost-publisher`, `seo-aeo-geo` skills; Task Brain logs `published_url`). See `skills/content-assignment/`.

## Paperclip Adapter

Install and configure per [hermes-paperclip-adapter](https://github.com/NousResearch/hermes-paperclip-adapter):

1. Register Hermes as a Paperclip agent type (spawns `hermes chat -q` per assignment).
2. Map Paperclip roles to Hermes profiles or `employees.yaml` names.
3. Set **monthly budget** fields in Paperclip for each agent; mirror limits in `budget_usd_month` for YAML employees.

**Check task status**

- Built-in: `opencore tasks list` / `opencore tasks show <id>` (Task Brain).
- Paperclip: company dashboard and agent run history in the Paperclip UI.

**Audit logs**

- Task Brain DB: `{HERMES_HOME}/opencore_tasks.db` (`agent_name`, `cost_usd`, `result`).
- Hermes logs: `opencore logs --session <id>`.
- Paperclip: server audit trail for assignments and approvals.

## Per-Agent Budgets

- YAML: `budget_usd_month` per employee; enforced in `EmployeeManager.check_budget()`.
- Usage: summed from Task Brain `cost_usd` where `agent_name` matches the employee slug (calendar month, UTC).
- CEO should refuse delegation when `under_budget` is false and suggest raising budget or switching model.

## Quick Reference

| Action | Command / API |
|--------|----------------|
| List employees | `opencore employees list` |
| Budget usage | `opencore employees status` |
| Hire | `opencore employees hire <name>` |
| Disable | `opencore employees fire <name>` |
| Delegate | `opencore employees ask <name> <task>` |
| CEO routing | Load skill `opencore-ceo` |
| Paperclip | `hermes-paperclip-adapter` + Paperclip server |

## Pitfalls

- Do not install a nonexistent `paperclipai` PyPI package; the adapter is **npm-only**.
- Employee `model` must use `provider/model` form (e.g. `groq/llama-3.3-70b`).
- Disabling (`fire`) does not delete YAML rows; set `enabled: false`.
- Delegation skips long-term memory by default (`skip_memory=True`) to protect CEO prompt cache.

## Verification

```bash
opencore employees list
opencore employees status
opencore employees ask seo-specialist "Reply with OK only"
opencore tasks list
```
