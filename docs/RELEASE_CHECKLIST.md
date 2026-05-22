# Luminara Desktop — release checklist

Use this checklist before and after each production release (`v*.*.*` tag → GitHub Release + auto-updater feed).

**Before external customers:** also complete `docs/ENGINEERING_BEFORE_CUSTOMERS.md` (CI, marketing SHA256, support loop, billing, legal).

## Automated gates (run first)

```powershell
# Windows (recommended on your machine)
powershell -ExecutionPolicy Bypass -File scripts\pre_release_desktop.ps1

# With Ollama sidecar download + asset regen
powershell -ExecutionPolicy Bypass -File scripts\pre_release_desktop.ps1 -Full
```

```bash
# Linux / CI parity
bash scripts/pre_release_desktop.sh
bash scripts/pre_release_desktop.sh --full   # downloads OllamaSetup.exe
TAG=v1.0.0 bash scripts/pre_release_desktop.sh   # tag must match package.json
```

CI runs branding, diagnostics redaction tests, and desktop `typecheck` on every PR to `main`.

## Pre-release

- [ ] All Phase 1–13 automated tests passing (`scripts/run_tests.sh` or CI green)
- [ ] OBLITERATUS / Luminara Brain model download tested on a **fresh Windows 10 VM** (no prior Ollama)
- [ ] Full onboarding flow completed on a machine that has **never** had Ollama installed (embedded `OllamaSetup.exe` on Windows)
- [ ] Code signing certificate valid; `signtool verify /pa` passes on release `.exe` (`CODESIGN_CERT_FILE` + `CODESIGN_CERT_PASSWORD`)
- [ ] Auto-updater tested: install previous release → wait for update → banner shows → **Restart now** → new version runs
- [ ] All connector OAuth flows tested with real Google accounts (GA4, Ads, Search Console)
- [ ] Approval inbox: create → edit → approve → execute → entries in `~/.luminara/governance/audit/global.jsonl`
- [ ] Cold email personaliser tested on **5 real business URLs**
- [ ] Weekly intelligence report generated with mock (or staging) data
- [ ] Diagnostics export: open bundle and confirm **no API keys, tokens, or passwords**
- [ ] Production Electron build: renderer has **no DevTools** open; console free of red errors in packaged app
- [ ] Windows Defender SmartScreen: installer shows publisher **Luminara Digital Pty Ltd**, not Unknown Publisher
- [ ] `bash scripts/build_all.sh win` (or CI) produces installer under `apps/desktop/dist/installers/`
- [ ] `runtime/installers/OllamaSetup.exe` present for Windows builds (`scripts/package_ollama_sidecar.ps1`)
- [ ] `build-resources/icons/icon.ico` is a real multi-size ICO (not PNG renamed)
- [ ] Version bumped in `apps/desktop/package.json` and tag matches (`v1.0.0`)

## Build commands (local / CI)

```bash
# Assets (icons, NSIS sidebar BMP)
python scripts/generate_build_assets.py

# Windows: Ollama sidecar
pwsh -File scripts/package_ollama_sidecar.ps1

# Full pipeline
bash scripts/build_all.sh win    # or mac | linux
```

Signing (Windows):

```powershell
$env:CODESIGN_CERT_FILE = "C:\path\to\cert.pfx"
$env:CODESIGN_CERT_PASSWORD = "…"
bash scripts/build_all.sh win
```

Publish to GitHub Releases (generates `latest.yml` for electron-updater):

```bash
cd apps/desktop
export GH_TOKEN=…
npm run dist:win -- --publish always
```

## Post-release

- [ ] GitHub Release created on `LuminaraDigital/luminara-desktop` with changelog
- [ ] `latest.yml` / platform manifests attached (electron-builder publish)
- [ ] Auto-updater feed reachable from a packaged app (`checkForUpdates` in logs / audit)
- [ ] [luminaradigital.io](https://luminaradigital.io) download page updated — run `scripts/generate_download_manifest.ps1`, see `docs/MARKETING_DOWNLOAD_PAGE.md`
- [ ] First **5 testers** — `docs/SUPPORT_INTERNAL.md` (onboarding + 24h log watch on `~/.luminara/logs/`)
- [ ] Legal links on download page — `docs/legal/PRIVACY.md`, `docs/legal/TERMS.md`

## Security & ops hygiene

- [ ] Rotate any API keys ever pasted in chat (e.g. Qdrant); store only in `~/.luminara/.env`, never git
- [ ] `python scripts/check_branding.py` passes (also in CI + release workflow)
- [ ] `python scripts/apply_native_cms_env.py` on each machine: `LUMINARA_CMS_MODE=native`

## Rollback

- [ ] Previous release tag documented; instruct users to reinstall prior installer if updater regression
- [ ] Disable broken release in GitHub (mark pre-release) until hotfix ships
