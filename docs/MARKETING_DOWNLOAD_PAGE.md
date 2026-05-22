# Marketing download page — luminaradigital.io

The release checklist requires the public site to show **version** and **SHA256** for the Windows installer. This repo does not host the marketing CMS; use the manifest below when updating the live page.

## Generate manifest (after build)

```powershell
# From repo root, after installers exist under apps/desktop/dist/installers/
powershell -ExecutionPolicy Bypass -File scripts/generate_download_manifest.ps1
```

Output: `website/static/luminara-download.json` (commit or copy into Webflow/Framer/static host).

```bash
# Linux / CI
bash scripts/generate_download_manifest.sh
```

## JSON schema

```json
{
  "product": "Luminara Digital",
  "version": "1.0.0",
  "released_at": "2026-05-19",
  "publisher": "Luminara Digital Pty Ltd",
  "downloads": {
    "windows": {
      "filename": "Luminara-Digital-Setup-1.0.0.exe",
      "url": "https://github.com/LuminaraDigital/luminara-desktop/releases/download/v1.0.0/...",
      "sha256": "<hex>",
      "size_bytes": 0
    }
  },
  "release_notes_url": "https://github.com/LuminaraDigital/luminara-desktop/releases/tag/v1.0.0"
}
```

## Page content checklist

- [ ] Headline version matches `apps/desktop/package.json`
- [ ] Primary CTA links to GitHub Release or CDN mirror of the **signed** `.exe`
- [ ] SHA256 shown in monospace (full hash, not truncated)
- [ ] System requirements: Windows 10/11, 8 GB RAM recommended, outbound HTTPS
- [ ] Link to `docs/legal/PRIVACY.md` and `docs/legal/TERMS.md` (or hosted copies)
- [ ] Notice: Hermes Agent MIT fork — link to `NOTICE` / GitHub repo

## Verify SHA256 (user-facing)

```powershell
Get-FileHash -Path ".\Luminara-Digital-Setup-1.0.0.exe" -Algorithm SHA256
```

```bash
sha256sum Luminara-Digital-Setup-1.0.0.exe
```

## Staging

Until the live site is updated, internal testers may use the GitHub Release URL directly; still record SHA256 in `docs/SUPPORT_INTERNAL.md` roster.
