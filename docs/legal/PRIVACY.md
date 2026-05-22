# Privacy Policy (Luminara Digital Desktop)

**Effective date:** 2026-05-19  
**Applies to:** Luminara Digital desktop application and related local services distributed by Luminara Digital Pty Ltd.

> **Note:** This is a template for installer and download-page distribution. Have qualified counsel review before broad public launch.

## Summary

Luminara Digital runs primarily **on your device**. We do not operate a mandatory cloud account for core chat. Optional features (cloud LLM APIs, Telegram, Ghost, Qdrant, Supabase) send data to **third-party services you configure**.

## Data we process locally

| Data | Where stored |
|------|----------------|
| Chat sessions, skills, config | `~/.luminara/` (or `LUMINARA_HOME`) |
| API keys you provide | `~/.luminara/.env` — **not** transmitted to Luminara Digital by default |
| Diagnostics export | Generated on request; you choose what to share |

## Third-party services (your configuration)

When you enable integrations, data may be sent to:

- **LLM providers** (e.g. Groq, OpenRouter, Anthropic, OpenAI) — message content per their policies
- **Telegram** — if you connect a bot token
- **Ghost / Stripe** — if you use external CMS or membership (not required for native CMS mode)
- **Qdrant / Supabase** — if you configure vector or database backends

You are responsible for API keys, retention, and compliance for those services.

## What we do not collect by default

- No mandatory Luminara Digital account or telemetry channel is required for offline/native CMS use
- We do not intentionally collect payment card data in the desktop app (see `docs/BILLING_AND_TIERS.md`)

## Updates and auto-updater

The desktop app may check GitHub Releases for updates (`electron-updater`). That check includes version metadata, not your conversation content.

## Your rights

Depending on your jurisdiction you may have rights to access, correct, or delete personal data. For data stored locally, uninstalling and removing `~/.luminara/` deletes local state. For third-party processors, use their dashboards.

## Contact

**Luminara Digital Pty Ltd**  
Website: https://luminaradigital.io  
Support: (add your support email before publication)

## Changes

We may update this policy. Material changes should be reflected on the download page with a new effective date.
