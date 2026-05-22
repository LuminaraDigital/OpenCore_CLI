---
name: ton-miniapp
description: "Scaffold Telegram Mini Apps with TON Connect."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ton, telegram, miniapp, tonconnect, jetton, web3]
    category: web-development
    related_skills: [luminara-agency, opencore-ceo]
---

# TON Mini App Skill

Scaffold and build **Telegram Mini Apps** with **TON Connect**, Jetton transfers, and optional TON Pay. Starter code lives in `skills/ton-miniapp/templates/` — copy into a new `miniapp/` project and customise.

Use `read_file`, `patch`, `write_file`, and `terminal` to scaffold; `web_extract` for TON docs when versions change.

## When to Use

Activate when the user:

- Mentions **TON**, **TON Connect**, **Telegram Mini App**, or **Mini App**
- Wants a **Telegram bot with payments** or in-app wallet
- References **tonsdk**, **pytoniq**, **tonapi**, or **@twa-dev/sdk**

## Prerequisites

- Telegram account; access to **@BotFather**
- Node.js 18+ and Python 3.11+ for local dev
- TON wallet (Tonkeeper / MyTonWallet) for testing on testnet first
- HTTPS URL for production Mini App (Vercel or similar)
- API keys: `BOT_TOKEN`, optional `TONAPI_KEY` (https://tonapi.io)

## Quick Reference

| Need | Section | Template path |
|------|---------|---------------|
| New project | §1 Scaffold | `templates/miniapp/` |
| Wallet UI | §2 TON Connect | `frontend/src/TonConnect.tsx` |
| Jetton send | §3 Jetton | `frontend/src/JettonTransfer.tsx` |
| Merchant pay | §4 TON Pay | `backend/ton_pay.py` |
| Go live | §5 Deploy | Vercel + VPS |

---

## Section 1: Mini App Scaffold

### Step 1: BotFather setup

1. Open **@BotFather** in Telegram.
2. `/newbot` → display name + username → save **`BOT_TOKEN`** and **`BOT_USERNAME`**.
3. After frontend is deployed on HTTPS:
   - `/mybots` → your bot → **Bot Settings** → **Menu Button** or **Mini App**
   - Set **Mini App URL** to `https://{{your-vercel-domain}}/` (must be HTTPS).
4. Optional: `/setdescription`, `/setabouttext`, `/setuserpic`.

Store secrets in `.env` (never commit). See `templates/env.example`.

### Step 2: Project setup

Copy `skills/ton-miniapp/templates/miniapp/` to the client workspace as `miniapp/`:

```text
miniapp/
├── frontend/                 # React + Vite
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── TonConnect.tsx
│       ├── JettonTransfer.tsx
│       └── hooks/useTonWallet.ts
├── backend/                  # FastAPI + bot
│   ├── main.py
│   ├── bot.py
│   ├── ton_utils.py
│   ├── ton_pay.py
│   └── requirements.txt
└── .env.example
```

**Stack:**

| Layer | Library |
|-------|---------|
| Telegram UI | `@twa-dev/sdk` |
| Wallet | `@tonconnect/ui-react` |
| Chain (Python) | `pytoniq` |
| Bot API | `python-telegram-bot` |
| API server | FastAPI + uvicorn |

**Bootstrap commands** (after copy):

```bash
cd miniapp/frontend && npm install && npm run dev
cd miniapp/backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # fill BOT_TOKEN, etc.
uvicorn main:app --reload --port 8000
```

Customise `manifestUrl` in `TonConnect.tsx` to your hosted `tonconnect-manifest.json`.

---

## Section 2: TON Connect Integration

The template provides:

- **Connect** button (TonConnect UI modal)
- **Formatted address** (truncated `EQ…` / `UQ…`)
- **Disconnect**
- **Sign / send** via `useTonWallet().sendTransaction()`

Files: `TonConnect.tsx`, `hooks/useTonWallet.ts`, wrap app in `TonConnectUIProvider` in `App.tsx`.

**Checklist:**

1. Host `tonconnect-manifest.json` on same origin as Mini App.
2. Use **testnet** manifest URL during dev (`chain: -3` in pytoniq).
3. Expand Telegram WebApp on load: `WebApp.ready()` + `WebApp.expand()` in `App.tsx`.
4. Validate `initData` on backend for authenticated API routes (see `bot.py`).

---

## Section 3: Jetton Transfer

User signs a Jetton transfer from the **connected wallet** (not custodial server keys).

Flow:

1. Resolve Jetton master address + user Jetton wallet (API or `ton_utils.py`).
2. Build `transfer` body (destination, amount, forward TON for gas).
3. Call `tonConnectUI.sendTransaction({ validUntil, messages })`.

Template: `frontend/src/JettonTransfer.tsx` + `backend/ton_utils.py` helpers.

**Pitfalls:** wrong `jetton_wallet` address, insufficient TON for forward fees, mainnet vs testnet mismatch.

---

## Section 4: TON Pay Integration

Accept TON (or Jetton) with **on-chain confirmation** + **webhook** to your backend.

1. Create invoice: amount, memo/payload, recipient wallet (merchant).
2. Show pay UI in Mini App → user signs with TON Connect.
3. Backend polls **tonapi** / pytoniq or receives **tonapi webhook** when `tx` matches memo + amount.
4. Mark order paid; notify user via bot message.

Templates: `backend/ton_pay.py`, `frontend/src/TonPay.tsx` — invoice JSON store, poll + webhook, routes `/pay/invoice`, `/pay/webhook`.

For production use [TON Pay](https://docs.ton.org/) merchant docs or TonAPI webhooks; rotate webhook secrets.

---

## Section 5: Deployment

### Frontend → Vercel (free tier)

1. Push `miniapp/frontend` repo (or monorepo subfolder).
2. `vercel link` → framework **Vite**, build `npm run build`, output `dist`.
3. Env: `VITE_API_URL=https://api.yourdomain.com`, `VITE_TON_MANIFEST_URL`.
4. Confirm **HTTPS**; open preview URL in browser before BotFather.

### BotFather Mini App URL

Set to production URL: `https://your-app.vercel.app/`

### Backend → Hostinger VPS (or any VPS)

1. Ubuntu 22.04+, Python 3.11, nginx, certbot.
2. Clone repo, venv, `pip install -r requirements.txt`.
3. systemd unit for `uvicorn main:app --host 127.0.0.1 --port 8000`.
4. nginx reverse proxy `api.yourdomain.com` → :8000, TLS via Let's Encrypt.
5. Run bot poller/webhook: `python bot.py` or webhook mode with HTTPS URL.
6. Firewall: allow 80/443 only.

**Env on VPS:** `BOT_TOKEN`, `TONAPI_KEY`, `WEBHOOK_SECRET`, `MERCHANT_WALLET`, `FRONTEND_URL`.

### Post-deploy checks

- [ ] Mini App opens inside Telegram (iOS + Android)
- [ ] TON Connect connects on testnet
- [ ] Jetton test transfer succeeds
- [ ] Backend validates `initData` for protected routes
- [ ] CORS allows only your Vercel origin

---

## Procedure

1. Confirm testnet vs mainnet and payment requirements.
2. Run BotFather steps; record token/username in `.env`.
3. Copy templates → `miniapp/`; install deps.
4. Implement product screens in `App.tsx`.
5. Wire TON Connect + Jetton or TON Pay.
6. Deploy frontend (Vercel) then set BotFather URL.
7. Deploy backend (VPS); point `VITE_API_URL`.
8. End-to-end test in Telegram.

## Pitfalls

- Mini Apps **require HTTPS** — localhost only via Telegram test tunnel or ngrok.
- Do not store user seed phrases; only TonConnect signing.
- `BOT_TOKEN` in frontend is forbidden — backend only.
- Jetton decimals differ per token — always use on-chain metadata.

## Verification

```bash
cd miniapp/frontend && npm run build
cd miniapp/backend && python -c "import pytoniq; import telegram"
```

In Telegram: open Mini App → Connect wallet → send 0.01 TON test → confirm webhook/poll marks paid.
