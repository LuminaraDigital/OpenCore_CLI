# Luminara Agent

**Built by [Luminara Digital](https://luminaradigital.io)** · Founded by Babatundji and Kim  
**Support:** [info@luminara.digital](mailto:info@luminara.digital) · [luminaradigital.io](https://luminaradigital.io)

---

## What is Luminara Agent?

**Luminara Agent** is the AI engine behind **Luminara Desktop** — built for agency founders, freelance marketers, and SMB owners in **Australia and Southeast Asia** who need outbound that actually fits their ideal customer.

It solves a specific gap: generic cold outreach targets the wrong businesses, and no single tool combines **ICP research**, **personalised email**, **follow-up sequencing**, and **booking** in one loop.

Under the hood, Luminara runs on the same proven agent stack as [Hermes Agent](https://github.com/NousResearch/hermes-agent) (Nous Research, MIT). End users see **Luminara** only — not Hermes or OpenCore. Technical operators may still use the `hermes` / `opencore` CLI aliases and legacy home paths during migration.

---

## How Luminara differs from upstream Hermes / OpenCore

| Area | Upstream Hermes | Luminara |
|------|-----------------|----------|
| **Brand** | Nous Research / Hermes Agent | Luminara Digital / Luminara Agent |
| **Default home** | `~/.hermes` | `~/.luminara` (`LUMINARA_HOME`) |
| **Positioning** | General autonomous agent | Agency growth: lead gen, sales coaching, marketing ops |
| **Employees** | Optional / generic | Pre-configured specialist team (see below) |
| **Bundled skills** | Broad OSS catalog | Luminara agency, SEO/AEO/GEO, ads, Shopify, TON Mini Apps |
| **Task Brain** | — | Unified cron / subagent / background task registry |
| **HEARTBEAT.md** | — | Declarative scheduled tasks synced to cron (incl. Ghost CMS content cadence) |
| **Memory** | Standard | ReMe-style tiered `MEMORY.md` compression |
| **Skill security** | Skills Guard | + SKILL.md scanner on bundled skills |

See `NOTICE` for legal attribution to Nous Research. See `OPENCORE.md` for technical changelog (Phases 1–5).

---

## Pre-configured employee team

Copy `employees.yaml.example` to `~/.luminara/employees.yaml` and run `luminara employees list` (or `hermes employees list`).

| Employee | Focus |
|----------|--------|
| **seo-specialist** | SEO, AEO, GEO, content strategy |
| **shopify-dev** | Shopify themes, Liquid, Admin API |
| **web3-engineer** | Blockchain, TON, DeFi |
| **marketing-manager** | Google Ads, Meta Ads, analytics |
| **lead-gen-specialist** | ICP research, personalised cold outreach, LinkedIn |
| **sales-coach** | Reply scoring, objections, follow-up, booking |

The main session acts as **CEO** — delegates via `luminara employees ask <name> "…"` with per-employee monthly USD budgets (Task Brain).

---

## Quick start

```bash
# Install (interactive)
curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/setup.sh | bash

# First-time setup
luminara setup          # or: hermes setup / opencore setup

# Chat
luminara                # interactive CLI
luminara --tui          # terminal UI

# Specialists
luminara employees list
luminara employees ask lead-gen-specialist "Research 20 Melbourne cafés that need SEO help"

# Messaging gateway (e.g. Telegram)
luminara gateway run
```

**Home directory:** `~/.luminara` (override with `LUMINARA_HOME`). Legacy `OPENCORE_HOME` and `HERMES_HOME` still work.

---

## About / upstream credit

Luminara Agent is an independent product by **Luminara Digital**. It is not affiliated with, sponsored by, or endorsed by **Nous Research, Inc.**

The self-improving agent loop, skills system, gateway architecture, memory system, and core toolset were originally developed by **Nous Research** and the Hermes Agent community (MIT License). We thank them and preserve full attribution in `NOTICE` and `LICENSE`.

---

## Support

- **Website:** https://luminaradigital.io  
- **Email:** info@luminara.digital  
- **GitHub:** https://github.com/LuminaraDigital/OpenCore_CLI  
- **Production deploy:** `deploy/DEPLOYMENT.md` (Hostinger VPS)
