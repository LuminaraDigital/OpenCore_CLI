# Internal support — first five testers

Use this playbook for the **first five internal testers** before external customers. Adapt the channel names to your team (Telegram group, Slack, email).

## Onboarding message (template)

```
Subject: Luminara Digital desktop — internal build v1.0.0

Download: https://luminaradigital.io/download  (or direct GitHub Release link)
SHA256:   <paste from luminara-download.json>

Install:
1. Run the signed Windows installer (publisher: Luminara Digital Pty Ltd).
2. Complete onboarding (Ollama / cloud model).
3. Optional VPS bot: message our Telegram bot @<your_bot>.

Logs if something breaks:
  %USERPROFILE%\.luminara\logs\agent.log
  %USERPROFILE%\.luminara\logs\errors.log

Reply in this thread with: OS version, installer SHA256, and a one-line description of any failure.
Do not paste API keys or .env contents.
```

## Tester roster

| # | Name | OS | Installed (Y/N) | Notes |
|---|------|-----|-----------------|-------|
| 1 | | Win11 | | |
| 2 | | Win10 | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |

## First 24 hours — monitoring

| Check | Command / location |
|-------|-------------------|
| Desktop logs | `%USERPROFILE%\.luminara\logs\` — `agent.log`, `errors.log` |
| VPS gateway | `journalctl -u opencore -f` and `/opt/luminara/.luminara/logs/` |
| Diagnostics export | In-app Settings → Diagnostics (confirm export has **no** API keys) |
| Updater | If testing upgrade: previous build → in-app update → version in About |

### Escalation

1. Reproduce on a **clean VM** (no prior Ollama) if install/onboarding fails.
2. Collect diagnostics bundle (redacted) — not raw `.env`.
3. File issue in repo with version, SHA256, and log excerpt (last 50 lines, secrets stripped).

## Common issues

| Symptom | Likely cause |
|---------|----------------|
| SmartScreen "Unknown publisher" | Installer not signed or cert expired |
| Onboarding stuck on model | Ollama sidecar / network; check `OllamaSetup.exe` bundled |
| Telegram silent | `TELEGRAM_BOT_TOKEN`, duplicate bot on another host |
| Ghost publish fails | `LUMINARA_CMS_MODE=native` vs missing `GHOST_URL` |

## After 24h

- [ ] All five confirmed install or documented blocker
- [ ] No P0 open (crash loop, data loss, secret leak in diagnostics)
- [ ] Decision: widen beta or hold for hotfix

See `docs/RELEASE_CHECKLIST.md` post-release section.
