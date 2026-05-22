# OpenCore CLI — Luminara Digital

**Built by:** [Luminara Digital](https://luminaradigital.io) · **Contact:** [info@luminara.digital](mailto:info@luminara.digital)  
**Author:** Babatundji Williams-Fulwood  
**GitHub:** [github.com/LuminaraDigital](https://github.com/LuminaraDigital)  
**Repository:** [github.com/LuminaraDigital/OpenCore_CLI](https://github.com/LuminaraDigital/OpenCore_CLI)  
**Based on:** [Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research (MIT License) — see `NOTICE`

---

## What is OpenCore CLI?

OpenCore CLI is an AI agent platform built by **Luminara Digital** — a Melbourne-based AI-powered digital marketing and web strategy agency serving SMEs across Australia and Southeast Asia.

OpenCore CLI is forked from **Hermes Agent** (Nous Research, MIT License) and extended into a full-stack autonomous agent for the modern digital operator. It combines persistent memory, self-improving skills, multi-platform messaging, background task orchestration, and deep integrations across blockchain, Web3, digital marketing, and software development.

**CLI commands:** `opencore` (primary) and `hermes` (compatibility alias).  
**Home directory:** `OPENCORE_HOME` defaults to `~/.opencore` (legacy `~/.hermes` is migrated automatically).  
**Legal:** Copyright and fork attribution are in `NOTICE` at the repository root.

---

## What’s new in OpenCore (Phases 1–5)

### Phase 1 — Task Brain

Unified background work tracking in SQLite (`opencore_tasks.db` under your home directory):

- **Cron jobs**, **subagents**, **background terminals**, and **ACP sessions** in one registry
- Status, heartbeats, cost (USD), and results per task
- **CLI:** `opencore tasks list|show|cancel|stats`
- **Stale detection** via `HeartbeatMonitor` for hung or abandoned work

### Phase 2 — HEARTBEAT.md scheduler

Declarative autonomous tasks (OpenClaw-style):

- Edit `~/.opencore/HEARTBEAT.md` with named tasks, schedules, descriptions, and notify targets
- Gateway **syncs enabled entries into the cron store** on startup and periodically
- Example template: `skills/opencore-defaults/HEARTBEAT.md.example`
- Natural-language schedules (`daily at 9am`, `every 4 hours`, cron expressions)

### Phase 3 — Enhanced ReMe memory

Time-tiered lifecycle for long-term memory (`MEMORY.md`):

- **ReMe-style compression** — hot / warm / cold tiers with dated entries
- **Category-aware** archiving (SEO, Shopify, GitHub, user prefs, projects)
- Weekly compression job registered via HEARTBEAT/cron (`opencore-memory-compression-weekly`)
- Archive file: `memories/memories_archive.md`

### Phase 4 — Skill security scanner

**Skills Guard** (`tools/skills_guard.py`) scans externally sourced skills before install:

- Static analysis for exfiltration, prompt injection, destructive commands, persistence
- Trust levels: **builtin**, **trusted** (curated registries), **community** (strict)
- Integrated with **Skills Hub** downloads and agent-created skills when guard is enabled
- Block or allow with `--force` and human-readable scan reports

### Phase 5 — AI employee system

Multi-agent org chart without requiring external orchestration:

- **`employees.yaml`** — hire specialists (SEO, Shopify, Web3, ads) with per-agent models and budgets
- **`EmployeeManager`** — in-process delegation with Task Brain cost tracking
- **CLI:** `opencore employees list|status|hire|fire|ask`
- **Paperclip adapter** path documented in `skills/opencore-employees/` for full external boards
- Companion skill: `opencore-ceo` for orchestration patterns

### Seven Luminara-bundled skills

| Skill | Purpose |
|-------|---------|
| `luminara-agency` | Agency identity, qualification, AUD proposals, Kim CTA |
| `seo-aeo-geo` | Technical SEO, AEO, GEO audits and templates |
| `ton-miniapp` | Telegram Mini App + TON Connect scaffold |
| `google-ads-manager` | Google Ads PPC, RSA, ROAS, reporting |
| `meta-ads-manager` | Meta Ads objectives, audiences, pixel/CAPI |
| `shopify-dev` | Themes, Admin API, Storefront, checkout extensions |
| `opencore-employees` | YAML employees + Paperclip integration |

Additional OpenCore skills: `opencore-ceo`, `opencore-defaults` (HEARTBEAT template).

---

## Install

**Workstation (recommended):**

```bash
curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/scripts/install.sh | bash
```

**Windows:**

```powershell
irm https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/scripts/install.ps1 | iex
```

**Hostinger VPS (production):**

```bash
sudo bash deploy/install_vps.sh
```

See `deploy/DEPLOYMENT.md` for Cloudflare Tunnel, systemd, and Telegram gateway setup.

### Capability groups (`pip` / `uv`)

```bash
# Interactive menu
curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/setup.sh | bash

# Targeted installs
pip install opencore-cli                    # core
pip install opencore-cli[marketing]         # Google Ads, GA4, Meta, SEO signals
pip install opencore-cli[ecommerce]         # Shopify, Stripe, WooCommerce
pip install opencore-cli[blockchain]        # ETH, Solana, wallets
pip install opencore-cli[ton]               # TON SDK stack
pip install opencore-cli[telegram]          # Telegram bots
pip install opencore-cli[ai-agents]         # LangChain, LangGraph, MCP
pip install opencore-cli[models-fast]       # Groq, Ollama, OpenAI client
pip install opencore-cli[agency]            # preset: marketing + ecommerce + webdev
pip install opencore-cli[web3-full]         # preset: blockchain + ton + telegram
pip install opencore-cli[opencore-all]      # all capability groups
```

See `pyproject.toml` `[project.optional-dependencies]` for the full package list per group.

---

## Full capability stack

### Blockchain & Web3

- XDC Network, 0G, Solana, Ethereum, and Base — smart contracts, wallets, token standards, on-chain queries
- **TON SDK** — TON Connect, Jettons, TON-native contracts, Mini Apps
- Web3 trading patterns — DEX integrations, portfolio tracking, bridging logic
- DeFi tooling — staking, yield, token launch, DAO patterns

### Telegram & messaging

- Telegram bots — commands, keyboards, webhooks, broadcasts
- **Mini App scaffolding** (React + Vite + TON Connect + FastAPI backend)
- Multi-platform **gateway** — Telegram, Discord, Slack, WhatsApp, Signal, and more
- Cron-scheduled digests and alerts to any channel

### Digital marketing & growth

- **Google Ads** and **Meta Ads** skills with campaign structure, audiences, and reporting patterns
- **SEO / AEO / GEO** — audits, `llms.txt`, JSON-LD templates, technical checklists
- GA4, CRO audits and recommendations (via marketing extra + skills)

### E-commerce

- **Shopify** — Liquid snippets, Admin API, Storefront API, app patterns
- Etsy automation where packages are available
- Stripe and WooCommerce (ecommerce extra)

### Software & web development

- Next.js, React, TypeScript, Tailwind, FastAPI, Python, PostgreSQL
- Playwright browser automation, REST APIs, architecture planning

### AI agent development

- Tool calling, MCP servers, subagents, skills system, cron scheduling
- Delegation (`delegate_task`), kanban workers, batch runner

### Memory & intelligence

- Persistent memory providers (plugin ecosystem)
- **ReMe compression** for `MEMORY.md` lifecycle
- FTS5 session search, self-improving skills, context files (`AGENTS.md`, `SOUL.md`)

### Model flexibility

- Ollama (local), Groq (fast), OpenRouter (200+ models), Claude, OpenAI, Gemini, and more — switch with `opencore model`

### Luminara Digital services (built-in knowledge)

The `luminara-agency` skill encodes agency positioning, service catalogue (AUD), proposal flow, and prospect memory patterns for operators working across AI web development, digital marketing, e-commerce, Web3, and Telegram Mini Apps.

---

## Quick reference

| Task | Command |
|------|---------|
| First-time setup | `opencore setup` |
| Interactive chat | `opencore` or `opencore --tui` |
| Gateway (messaging) | `opencore gateway run` |
| Background tasks | `opencore tasks list` |
| Employees | `opencore employees list` |
| Skills | `opencore skills list` |
| Cron jobs | `opencore cron list` |
| VPS service | `systemctl status opencore` |

---

## Luminara Digital

- Website: [luminaradigital.io](https://luminaradigital.io)
- GitHub: [github.com/LuminaraDigital](https://github.com/LuminaraDigital)

---

## Attribution (MIT License)

This project is a fork of **Hermes Agent** by **Nous Research**.

- Original repo: https://github.com/NousResearch/hermes-agent
- Original authors: Nous Research team and contributors
- License: MIT (see `LICENSE`)
- Formal notice: see `NOTICE`

Per the MIT License, this attribution notice must be preserved in all copies or substantial portions of the software.

---

## What Luminara Digital has changed

- **Branding** — OpenCore CLI name, `opencore` entry point, `OPENCORE_HOME`, installers (`scripts/install.sh`, `install.ps1`)
- **Task Brain** — unified background task registry and CLI
- **HEARTBEAT.md** — declarative cron sync from markdown
- **ReMe memory** — tiered compression and archival for `MEMORY.md`
- **Skills Guard** — security scanner for hub and agent-created skills
- **AI employees** — `employees.yaml`, delegation, budgets, CLI
- **Seven bundled skills** — agency, SEO/AEO/GEO, TON Mini App, Google/Meta ads, Shopify, employees
- **Optional dependency groups** — marketing, Web3, e-commerce, `agency`, `web3-full`, `opencore-all`
- **Production deploy** — `deploy/` package for Hostinger VPS (systemd, Cloudflare Tunnel)
- **GitHub remote** — github.com/LuminaraDigital/OpenCore_CLI
