# Internal production (agency team) — go live today

Use this for **Luminara Digital staff and up to five internal testers**. Not the public marketing / legal bar (`docs/ENGINEERING_BEFORE_CUSTOMERS.md`).

## One command (Windows admin PC)

```powershell
cd C:\Users\lumin\Desktop\OpenCore_CLI
powershell -ExecutionPolicy Bypass -File scripts\internal_go_live.ps1
```

Fixes home dir, employees, native CMS, audit path, branding/VPS gates, desktop pre-release. Add `-SkipTests` if CI already green.

## Checklist

### A. This repo

| Done | Item |
|------|------|
| ☐ | `git push` to **your** GitHub remote (create `LuminaraDigital/OpenCore_CLI` or use existing URL with auth) |
| ☐ | GitHub Actions **CI** green on `main` |
| ☐ | `runtime/installers/OllamaSetup.exe` present (`scripts/package_ollama_sidecar.ps1`) |

```powershell
git remote -v   # must be a repo you can push to
git push origin main
```

### B. Windows desktop (internal)

| Done | Item |
|------|------|
| ☐ | `~/.luminara/.env` — at least one LLM key (`GROQ_API_KEY`, etc.) |
| ☐ | `LUMINARA_CMS_MODE=native` (`python scripts/apply_native_cms_env.py`) |
| ☐ | Build installer (unsigned OK for internal): |

```powershell
cd apps\desktop
npm ci
powershell -ExecutionPolicy Bypass -File scripts\build-production.ps1
# Output: apps\desktop\dist\installers\*.exe
```

Share the `.exe` + SHA256 with testers (no public site required).

| Done | Item |
|------|------|
| ☐ | One **clean VM** or spare PC: install → onboarding → model download |
| ☐ | Diagnostics export has **no** API keys |

### C. VPS + Telegram (optional but typical)

```bash
ssh root@YOUR_VPS
curl -fsSL https://raw.githubusercontent.com/YOUR_ORG/YOUR_REPO/main/deploy/install_vps.sh | sudo bash
nano /opt/opencore/OpenCore_CLI/.env
# TELEGRAM_BOT_TOKEN=...
# GROQ_API_KEY=...  (or OPENROUTER_API_KEY)
# LUMINARA_HOME=/opt/luminara/.luminara
sudo bash /opt/opencore/OpenCore_CLI/deploy/verify_vps_production.sh
systemctl restart opencore
```

Message the bot; confirm `journalctl -u opencore -f`.

### D. Five internal testers

Follow **`docs/SUPPORT_INTERNAL.md`** — roster, onboarding blurb, 24h log watch:

- `%USERPROFILE%\.luminara\logs\agent.log`
- `%USERPROFILE%\.luminara\logs\errors.log`

### E. Not required for internal

- Code signing / SmartScreen (recommended before wider rollout)
- luminaradigital.io download page + SHA256
- Published Privacy/Terms on marketing site
- Stripe / paid checkout (`docs/BILLING_AND_TIERS.md`)

## Smoke tests (10 minutes)

**Desktop:** open app → onboarding → one chat → Settings → Diagnostics export → Approvals inbox empty OK.

**Telegram:** `/help`, `/status`, one real task.

**CMS native:** `ghost_publish` list action or desktop publish flow without `GHOST_URL`.

## If something fails

| Symptom | Fix |
|---------|-----|
| Push 403 / repo not found | Create GitHub repo or fix `git remote set-url origin ...` + PAT/SSH |
| Pre-release missing Ollama | `powershell -File scripts\package_ollama_sidecar.ps1` (needs internet) |
| Backend won't start | Check `%USERPROFILE%\.luminara\.env` keys; port 8742 free |
| Telegram silent | One bot token, one gateway; `verify_vps_production.sh` |

## Related

- `deploy/DEPLOYMENT.md` — VPS detail  
- `docs/RELEASE_CHECKLIST.md` — full desktop release (when going wider)  
- `scripts/internal_go_live.ps1` — automated local prep  
