# Luminara Desktop — Code Signing Guide

Signed installers reduce SmartScreen warnings on Windows and Gatekeeper blocks on macOS. This document covers certificate setup, `electron-builder` configuration, CI secrets, and verification.

## Overview

| Platform | Certificate type | Builder keys |
|----------|------------------|--------------|
| Windows | EV Code Signing (recommended: DigiCert or Sectigo) | `win.certificateFile`, `win.certificatePassword` |
| macOS | Apple Developer ID Application | `mac.identity`, notarization `appleId`, `appleIdPassword`, `teamId` |

Never commit certificate files or passwords to the repository. Use GitHub Actions secrets and environment variables in CI only.

---

## Windows

### 1. Obtain a certificate

1. Purchase an **EV Code Signing** certificate from [DigiCert](https://www.digcert.com/) or [Sectigo](https://sectigo.com/).
2. Complete identity verification and receive a `.pfx` / `.p12` file.
3. Store the file in a secure location (not in git).

### 2. Configure `apps/desktop/electron-builder.yml`

```yaml
win:
  target:
    - target: nsis
      arch: [x64]
  certificateFile: ${env.CODESIGN_CERT_FILE}  # path to .pfx (local or CI)
  certificatePassword: ${env.CODESIGN_CERT_PASSWORD}
  signingHashAlgorithms: [sha256]
```

In local builds, set:

```powershell
$env:CODESIGN_CERT_FILE = "C:\secrets\luminara-codesign.pfx"
$env:CODESIGN_CERT_PASSWORD = "your-password"
cd apps/desktop
npm run dist:win
```

### 3. CI secret

Add to GitHub repository secrets:

- `CODESIGN_CERT_PASSWORD` — PFX password
- `CODESIGN_CERT_FILE` — Path to the PFX. In CI, base64-encode the PFX (`WIN_CSC_BASE64` secret) and write it to disk in the workflow (see `.github/workflows/release-desktop.yml`).

### 4. Verify signature

After build:

```powershell
signtool verify /pa /v "release\Luminara Setup 1.0.0.exe"
```

Expect `Successfully verified` and a valid chain to a trusted root.

---

## macOS

### 1. Apple Developer ID Application

1. Enrol in the [Apple Developer Program](https://developer.apple.com/programs/).
2. Create a **Developer ID Application** certificate in Certificates, Identifiers & Profiles.
3. Export as `.p12` and note the export password.

### 2. Configure `electron-builder.yml`

```yaml
mac:
  hardenedRuntime: true
  entitlements: build/entitlements.mac.plist
  entitlementsInherit: build/entitlements.mac.plist
  notarize: true

afterSign: build/notarize.js   # optional hook if you add a notarize script
```

Environment variables for CI / local notarization:

| Variable | Description |
|----------|-------------|
| `APPLE_ID` | Apple ID email |
| `APPLE_ID_PASSWORD` | App-specific password |
| `APPLE_TEAM_ID` | 10-character Team ID |
| `CSC_LINK` | Base64 or path to signing certificate |
| `CSC_KEY_PASSWORD` | Certificate password |

### 3. Notarization

`electron-builder` can notarize when `mac.notarize: true` and Apple credentials are set. First notarized build may take several minutes.

Verify on a clean Mac:

```bash
spctl -a -vvv -t install release/Luminara-1.0.0.dmg
```

---

## CI integration (GitHub Actions)

Workflow: [`.github/workflows/release-desktop.yml`](../.github/workflows/release-desktop.yml)

Required secrets:

| Secret | Used for |
|--------|----------|
| `CODESIGN_CERT_PASSWORD` | Windows PFX password |
| `CODESIGN_CERT_FILE` or `WIN_CSC_BASE64` | Windows signing cert (workflow writes file) |
| `APPLE_ID` | macOS notarization |
| `APPLE_ID_PASSWORD` | macOS notarization |
| `APPLE_TEAM_ID` | macOS notarization |
| `CSC_LINK` | macOS signing certificate |
| `CSC_KEY_PASSWORD` | macOS cert password |
| `GH_TOKEN` | Publish to GitHub Releases + auto-updater |

Tagged releases (`v*.*.*`) trigger:

1. Matrix build: `windows-latest`, `macos-latest`, `ubuntu-latest`
2. Code sign per platform
3. `electron-builder --publish always`
4. GitHub Release artifacts + auto-updater manifest

---

## Testing checklist

- [ ] Windows: `signtool verify` passes on the installer and main executable
- [ ] macOS: `spctl` accepts the DMG on a machine that did not build the app
- [ ] SmartScreen: download installer on a fresh Windows VM — no “Unknown publisher” after EV cert reputation builds
- [ ] Auto-updater: install v1, publish v2 tag, confirm in-app update finds the release

---

## Security notes

- Connector OAuth tokens and API keys are stored in the **OS keychain** via `services/security/secret_store.py`, not in SQLite, YAML, or Electron `localStorage`.
- Diagnostics exports run `redactSensitiveData()` before writing JSON (see `apps/desktop/src/main/diagnostics.ts`).
