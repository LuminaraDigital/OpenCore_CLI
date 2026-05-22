# Secrets handling (Luminara / OpenCore)

**Never commit API keys, tokens, or passwords to git.**

## Where secrets live

| Location | Used by |
|----------|---------|
| `%USERPROFILE%\.luminara\.env` (Windows) | Luminara Desktop, backend, Hermes when `LUMINARA_HOME` points here |
| `%USERPROFILE%\.hermes\.env` | Legacy Hermes / OpenCore CLI |
| `/opt/opencore/OpenCore_CLI/.env` | VPS gateway only |

The repository only contains **`.env.example`** and **`deploy/luminara-secrets.env.example`** — placeholders with no real values.

## Setup

```powershell
# Windows — template only
copy deploy\luminara-secrets.env.example $env:USERPROFILE\.luminara\.env
notepad $env:USERPROFILE\.luminara\.env
```

```bash
# Linux / VPS
cp deploy/luminara-secrets.env.example ~/.luminara/.env
chmod 600 ~/.luminara/.env
```

## Git safety

- `.gitignore` blocks `.env`, `secrets/`, `deploy/.env`, and `luminara-secrets.env`
- Before every commit: `git status` must **not** list `.env` files with secrets
- If a key was ever pasted in chat, email, or a commit: **rotate it** at the provider

## Google (fully wired checklist)

Use **Luminara Desktop → Settings** (encrypted keychain + `~/.luminara/.env`).

| Step | Where | What |
|------|--------|------|
| 1 | Google Cloud Console | OAuth **Desktop** client; redirect `http://localhost`; enable Gmail, GA4, Search Console, Google Ads APIs |
| 2 | Settings → Google account | Import `client_secret_….json` → **Restart backend** |
| 3 | Settings → API keys | `GOOGLE_ADS_DEVELOPER_TOKEN`, `GOOGLE_ADS_CUSTOMER_ID` (and optional MCC `GOOGLE_ADS_LOGIN_CUSTOMER_ID`) |
| 4 | Connectors | Connect **GA4**, **Google Ads**, **GSC**, **Gmail** (OAuth popup each) → **Sync all** |
| 5 | Diagnostics | Qdrant + connectors should show green after sync |

Per-connector OAuth scopes are separate sign-ins; one OAuth client ID/secret powers all four.

**Email outbound** (approvals / sequences): Settings → API keys → `RESEND_API_KEY` + `RESEND_FROM_EMAIL` (verified domain), or SendGrid/SMTP. Priority: **Resend → SendGrid → SMTP → dry-run**.

**Mailchimp** in Connectors is analytics sync only, not Luminara send path.

## Qdrant Cloud

From [Qdrant Cloud](https://cloud.qdrant.io) copy your **cluster URL** (region-specific) into `QDRANT_URL`.

| Variable | Purpose |
|----------|---------|
| `QDRANT_URL` | Cluster HTTPS endpoint (e.g. `https://<cluster-id>.eu-central-1.aws.cloud.qdrant.io`) |
| `QDRANT_API_KEY` | Secret key (the part after `\|` in the management key pair) |
| `QDRANT_CLUSTER_ID` | Cluster UUID (optional, for reference) |
| `QDRANT_API_KEY_ID` | Management key ID (optional, for reference) |

The open-source repo `https://github.com/qdrant/qdrant` is for self-hosting only — not an API secret.

## Per-user secrets (Gmail, AgentMail)

Agency-wide keys go in `~/.luminara/.env`. End-user credentials (their Gmail, their AgentMail) belong in **per-profile** config or the client portal — not in a shared repo file.

## Twilio

Requires all three:

- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_PHONE_NUMBER`
