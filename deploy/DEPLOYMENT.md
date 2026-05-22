# Luminara Agent — Hostinger VPS deployment

Production deployment package for running the OpenCore messaging gateway on a Linux VPS (Ubuntu 22.04/24.04). Built for [Luminara Digital](https://luminaradigital.io) infrastructure on Hostinger.

| File | Purpose |
|------|---------|
| `install_vps.sh` | One-shot server bootstrap (apt, clone, uv, systemd) |
| `bootstrap_agency_home.sh` | `employees.yaml`, `HEARTBEAT.md`, native CMS, audit dir |
| `verify_vps_production.sh` | Post-config checks (run on the VPS) |
| `opencore.service` | systemd unit for the gateway process |
| `.env.example` | Required API keys and paths |
| `cloudflare_tunnel.sh` | Cloudflare Tunnel for `agent.luminaradigital.io` |

---

## Production checklist (agency server / Telegram)

### Automated (repo or after install)

```bash
# Before merge / release (CI also runs this)
bash scripts/pre_release_vps.sh

# On VPS after secrets are in .env
sudo bash /opt/opencore/OpenCore_CLI/deploy/verify_vps_production.sh
```

### Infrastructure

| Item | Requirement |
|------|-------------|
| VPS | Ubuntu 22.04/24.04, **≥2 GB RAM**, 20 GB disk |
| Install | `sudo bash deploy/install_vps.sh` (or curl one-liner below) |
| Secrets | `/opt/opencore/OpenCore_CLI/.env` mode **600** — at least `TELEGRAM_BOT_TOKEN` + one LLM key |
| Redis | `redis-server` running; `REDIS_URL=redis://127.0.0.1:6379/0` |
| Home path | **`LUMINARA_HOME=/opt/luminara/.luminara`** (preferred; `OPENCORE_HOME` same value for legacy) |
| systemd | `opencore.service` — `Restart=always`, logs via journal + `${LUMINARA_HOME}/logs/` when configured |
| Bootstrap | `deploy/bootstrap_agency_home.sh` (runs from installer) — employees, HEARTBEAT, native CMS |

### Optional (Luminara Digital stack)

| Item | Notes |
|------|--------|
| Cloudflare tunnel | `deploy/cloudflare_tunnel.sh` → `agent.luminaradigital.io` (dashboard); `cloudflare_tunnel_webhooks.sh` for Ghost hooks |
| Qdrant | `QDRANT_URL` + **rotated** `QDRANT_API_KEY` in `.env` only — see `docs/QDRANT_SETUP.md`, `scripts/apply_qdrant_env.py` |
| Supabase | `SUPABASE_*` in `.env` if using that memory path |
| HEARTBEAT | Edit `${LUMINARA_HOME}/HEARTBEAT.md` — enable content/MRR tasks, set `telegram:CHAT_ID`, `Enabled: true`, then `systemctl restart opencore` |
| Employees | `${LUMINARA_HOME}/employees.yaml` from `employees.yaml.example` (installer/bootstrap copies automatically) |

### CMS strategy

| Strategy | Needs |
|----------|--------|
| **Native only (recommended in-house)** | `LUMINARA_CMS_MODE=native`, no `GHOST_URL` — publishing without a public blog URL |
| **Public blog** | External Ghost VPS or hosted blog + `GHOST_URL` / Admin API keys; Stripe in Ghost Admin for monetisation webhooks |

### Product flows (manual, real accounts)

- Google connector OAuth (GA4, Ads, Search Console)
- Approval inbox → audit trail in `~/.luminara/governance/audit/global.jsonl` (on VPS: `${LUMINARA_HOME}/governance/audit/global.jsonl`)
- Cold email personaliser on **5 real URLs**
- Weekly intel report with staging/mock data (`scripts/luminara_weekly_intel.py` / `luminara_weekly_intel` cron)

### Security

- Rotate any API keys ever pasted in chat (e.g. Qdrant) — **`.env` only**, never git
- `python scripts/apply_native_cms_env.py` on each machine (or rely on VPS bootstrap)

---

## Prerequisites

- Hostinger VPS (or any Ubuntu/Debian VPS) with **root SSH** access
- At least **2 GB RAM**, **20 GB disk**
- A **Telegram bot token** from [@BotFather](https://t.me/BotFather)
- At least one **LLM API key** (Groq, OpenRouter, or Anthropic recommended)
- (Optional) Cloudflare account with **luminaradigital.io** on Cloudflare DNS

---

## Step 1 — SSH into the VPS

```bash
ssh root@YOUR_VPS_IP
```

Update hostname and timezone if desired:

```bash
timedatectl set-timezone Australia/Sydney   # example
```

---

## Step 2 — Run the installer

**From GitHub (no clone required):**

```bash
curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/deploy/install_vps.sh | sudo bash
```

**Or from a local clone:**

```bash
cd /path/to/OpenCore_CLI
sudo bash deploy/install_vps.sh
```

The installer will:

1. `apt update` / upgrade
2. Install **Python 3.11**, **git**, **curl**, **redis-server**, **nginx**
3. Create `/opt/opencore` and clone `LuminaraDigital/OpenCore_CLI`
4. Create venv at `/opt/opencore/.venv` and install:

   `uv pip install -e ".[agency,telegram,models-fast,ai-agents]"`

5. Install **`opencore.service`** to `/etc/systemd/system/`
6. Enable and start the **`opencore`** service

---

## Step 3 — Configure environment variables

```bash
nano /opt/opencore/OpenCore_CLI/.env
```

Copy from the example if missing:

```bash
cp /opt/opencore/OpenCore_CLI/deploy/.env.example /opt/opencore/OpenCore_CLI/.env
chmod 600 /opt/opencore/OpenCore_CLI/.env
```

**Minimum required for Telegram gateway:**

| Variable | Notes |
|----------|--------|
| `TELEGRAM_BOT_TOKEN` | From @BotFather |
| `GROQ_API_KEY` or `OPENROUTER_API_KEY` or `ANTHROPIC_API_KEY` | At least one model provider |
| `LUMINARA_HOME` | `/opt/luminara/.luminara` (sessions, config, skills, logs) |
| `OPENCORE_HOME` | Same as `LUMINARA_HOME` (legacy alias) |
| `REDIS_URL` | Default `redis://127.0.0.1:6379/0` matches local Redis |
| `LUMINARA_CMS_MODE` | `native` for in-house publishing without Ghost VPS |

Run first-time setup (optional but recommended):

```bash
source /opt/opencore/.venv/bin/activate
opencore setup
```

Restart after editing `.env`:

```bash
systemctl restart opencore
```

---

## Step 4 — Cloudflare Tunnel (optional remote UI)

For HTTPS access to the dashboard/API at **https://agent.luminaradigital.io**:

```bash
# One-time browser login (interactive)
cloudflared tunnel login

sudo bash /opt/opencore/OpenCore_CLI/deploy/cloudflare_tunnel.sh
```

The script:

- Installs **cloudflared**
- Creates tunnel **`opencore-agent`**
- Writes `~/.cloudflared/config.yml`
- Registers DNS for **`agent.luminaradigital.io`**
- Installs **cloudflared** as a systemd service

To expose the web dashboard locally:

```bash
opencore dashboard --host 127.0.0.1 --port 8080
```

> **Note:** Telegram long-polling does not require a public URL. The tunnel is mainly for the web UI and webhook-based platforms.

### Ghost newsletter webhooks (member intelligence)

Ghost CMS can POST `member.added`, `member.updated`, and `post.published` to the Luminara backend. See **`docs/GHOST_MEMBER_WEBHOOKS.md`**.

1. Run the backend (port **8742**) or proxy `/opencore/webhooks/ghost/` to it.
2. Set in `/opt/opencore/OpenCore_CLI/.env`:
   - `GHOST_WEBHOOK_SECRET`
   - `LUMINARA_WEBHOOK_PUBLIC_BASE=https://agent.luminaradigital.io` (or your tunnel hostname)
3. Register the three webhook URLs in Ghost Admin → Integrations.

### Ghost blog + webhooks (Cloudflare Tunnels)

| Hostname | Script | Local service |
|----------|--------|---------------|
| `blog.luminaradigital.io` | `deploy/cloudflare_tunnel_blog.sh` | Ghost `:2368` |
| `hooks.luminaradigital.io` | `deploy/cloudflare_tunnel_webhooks.sh` | OpenCore API `:8742` |
| `agent.luminaradigital.io` | `deploy/cloudflare_tunnel.sh` | Dashboard `:8080` |

Set `LUMINARA_WEBHOOK_PUBLIC_BASE=https://hooks.luminaradigital.io` in `.env`.

### Ghost MCP (47 Admin API tools in chat)

Add to `~/.luminara/config.yaml` or run on the VPS:

```bash
hermes mcp add ghost-cms --preset ghost-cms
hermes mcp test ghost-cms
```

Requires `GHOST_URL` and `GHOST_ADMIN_API_KEY` in `.env`. See **`docs/GHOST_MCP.md`**. Optional self-host: `sudo bash deploy/install_ghost_mcp.sh`.

---

## Step 5 — Verify the service

```bash
systemctl status opencore
```

Healthy output includes `Active: active (running)`.

Logs:

```bash
journalctl -u opencore -f --no-pager
```

Redis and nginx:

```bash
systemctl status redis-server nginx
redis-cli ping    # expect PONG
```

---

## Step 6 — Test Telegram

1. Open Telegram and find your bot (username from @BotFather).
2. Send `/start` or any message.
3. Confirm replies in logs: `journalctl -u opencore -f`

Gateway slash commands (in Telegram): `/help`, `/status`, `/new`.

---

## Directory layout

```
/opt/opencore/
├── .venv/                 # Python virtualenv (opencore / hermes binaries)
└── OpenCore_CLI/          # git clone
    ├── .env               # production secrets (EnvironmentFile for systemd)

/opt/luminara/.luminara/   # LUMINARA_HOME (canonical)
├── config.yaml
├── employees.yaml
├── HEARTBEAT.md
├── sessions/
├── logs/
├── governance/audit/global.jsonl
└── agents/<employee>/memories/

/opt/opencore/.opencore → symlink to /opt/luminara/.luminara (legacy)
```

---

## Operations cheat sheet

| Task | Command |
|------|---------|
| Restart gateway | `systemctl restart opencore` |
| Stop | `systemctl stop opencore` |
| Update code | `cd /opt/opencore/OpenCore_CLI && git pull && source /opt/opencore/.venv/bin/activate && uv pip install -e ".[agency,telegram,models-fast,ai-agents]" && systemctl restart opencore` |
| Edit config | `nano /opt/opencore/.opencore/config.yaml` |
| Tunnel status | `systemctl status cloudflared` |

---

## Troubleshooting

**Service exits immediately**

- Check `.env` has `TELEGRAM_BOT_TOKEN` and a model API key.
- `journalctl -u opencore -n 100 --no-pager`

**`uv` / Python install failed**

- Ensure Python 3.11: `python3.11 --version`
- Re-run: `sudo bash deploy/install_vps.sh` (idempotent)

**Telegram bot does not respond**

- Token correct in `.env`?
- Only one gateway may use the same bot token.
- Firewall: outbound HTTPS must be allowed (no inbound port needed for polling).

**Cloudflare tunnel 502**

- Backend not listening: start dashboard on `127.0.0.1:8080` or adjust `LOCAL_SERVICE` in `cloudflare_tunnel.sh`.

---

## Security notes

- Restrict SSH keys; disable password auth when possible.
- Keep `.env` mode `600` and never commit secrets.
- Prefer a non-root service user in hardened setups (customize `User=` in `opencore.service`).
- Rotate API keys if the VPS is compromised.

---

## Support

- Repository: https://github.com/LuminaraDigital/OpenCore_CLI  
- Install (workstation): `scripts/install.sh` / `scripts/install.ps1`
