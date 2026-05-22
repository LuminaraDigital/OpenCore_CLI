# Engineering gates before external customers

Use this checklist after feature work and **before** marketing a public download or paid tier.

## 1. Commit and CI

| Gate | Action |
|------|--------|
| Merged `main` | Large local diffs (desktop, CMS, branding, deploy, CI) must land on `main` — production assumes GitHub, not one dev machine |
| Green CI | Push/PR must pass `.github/workflows/ci.yml` on `ubuntu-latest` |
| Pre-release scripts | Desktop: `scripts/pre_release_desktop.ps1` / `.sh` — VPS: `scripts/pre_release_vps.ps1` / `.sh` |

**Do not ship** from an uncommitted worktree or a branch that has not passed CI.

## 2. Windows vs Linux CI

| Environment | How to test |
|-------------|-------------|
| **CI (canonical)** | Linux + `bash scripts/run_tests.sh` (wired in `ci.yml`) |
| **Windows dev** | `scripts/run_tests.ps1` (documents policy; full suite needs WSL/Git Bash + `.venv`) |

Policy (see `AGENTS.md`): do not rely on ad-hoc `pytest` on Windows with `-n auto` — results diverge from CI.

Before desktop or VPS release:

```bash
bash scripts/run_tests.sh -q
```

## 3. Public marketing site

After a desktop release, update the download page on [luminaradigital.io](https://luminaradigital.io):

1. Build/sign installers and publish GitHub Release.
2. Generate manifest:

   ```powershell
   powershell -File scripts/generate_download_manifest.ps1
   ```

3. Copy `website/static/luminara-download.json` (or embed fields) into the marketing site CMS.
4. Follow **`docs/MARKETING_DOWNLOAD_PAGE.md`** (version, SHA256, release notes link).

## 4. Support loop (internal)

First external cohort should be **five internal testers** with a defined handoff:

- See **`docs/SUPPORT_INTERNAL.md`** (onboarding message, log paths, 24h monitoring).
- Logs: `~/.luminara/logs/` (`agent.log`, `errors.log`, `gateway.log` on VPS).

## 5. Stripe and paid tiers

Native CMS can **store** membership tiers and content gates in SQLite. **Card payments are not implemented in-repo.**

| Need | Path |
|------|------|
| Real subscriptions | Ghost Admin + Stripe, or a future billing integration |
| Docs | **`docs/BILLING_AND_TIERS.md`** |

Do not promise paid checkout in the desktop installer until one of those paths is live.

## 6. Legal

| Item | Status |
|------|--------|
| Upstream MIT + attribution | `NOTICE`, `LICENSE`, `README.md` |
| Installer distribution | **`docs/legal/PRIVACY.md`**, **`docs/legal/TERMS.md`** — link from installer/download page when distributing broadly |

## Quick commands

```powershell
# Repo gates (Windows)
powershell -File scripts/pre_release_desktop.ps1
powershell -File scripts/pre_release_vps.ps1
python scripts/check_branding.py
```

```bash
# Full test suite (Linux / WSL — matches CI)
bash scripts/run_tests.sh -q
```

Related: `docs/RELEASE_CHECKLIST.md`, `deploy/DEPLOYMENT.md`, `SECRETS.md`.
