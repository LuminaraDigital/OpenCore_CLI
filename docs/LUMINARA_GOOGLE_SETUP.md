# Google & Gmail setup (two paths)

Luminara offers two ways to connect Google — pick based on role, not skill level alone.

## Recommended — Gmail + app password (non-technical)

**Who:** Agency owners, SDRs, marketers sending cold outreach.

**What you get:**

- Send outreach via Gmail SMTP (Luminara-branded HTML)
- Automatic reply detection (IMAP) — sequences stop when prospects reply
- No Google Cloud Console project

**Where:** Desktop → **Settings → Google & Gmail → Step 1**

**Steps:**

1. Google Account → Security → 2-Step Verification ON
2. App passwords → create (Mail / Other)
3. Paste address + password in Luminara → Save → Test IMAP

## Advanced — Google OAuth (technical)

**Who:** Developers, growth engineers wiring GA4, Google Ads, Search Console, or Gmail API.

**What you get:**

- Connector sign-in for GA4, Ads, GSC
- Optional Gmail via OAuth API (redundant if app password is set)

**Where:** Desktop → **Settings → Google & Gmail → Step 2**, then **Connectors**

**Steps:**

1. Google Cloud → OAuth **Desktop** client + redirect `http://localhost`
2. Import `client_secret_….json` in Luminara
3. Restart backend → Connectors → Connect per service

## Priority when both are configured

| Feature | Path used |
|---------|-----------|
| Outreach send | App password → SMTP (if configured), else Resend/SendGrid |
| Reply watcher | App password → IMAP first; OAuth Gmail API fallback |
| GA4 / Ads / GSC | OAuth only |
| Connectors “Gmail” status | Shows **connected** if app password OR OAuth |

## Agent guidance

Copilot should direct non-technical users to **app password**. Mention OAuth only for analytics connectors or when the user already has a Google Cloud project.
