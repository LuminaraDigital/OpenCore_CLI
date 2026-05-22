#!/usr/bin/env bash
# Pre-release gates for Luminara Desktop (internal production bar).
# Usage:
#   bash scripts/pre_release_desktop.sh           # CI-safe checks
#   bash scripts/pre_release_desktop.sh --full    # + Ollama sidecar download hint, asset gen
#   TAG=v1.0.0 bash scripts/pre_release_desktop.sh  # verify tag matches package.json
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FULL=0
if [[ "${1:-}" == "--full" ]]; then
  FULL=1
fi

cd "$ROOT"
PKG_VERSION="$(node -p "require('./apps/desktop/package.json').version")"
echo "==> Luminara Desktop pre-release gates (v${PKG_VERSION})"

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

warn() {
  echo "WARN: $*"
}

pass() {
  echo "OK: $*"
}

# --- Branding ---
python scripts/check_branding.py
pass "product-surface branding"

# --- Native CMS env template ---
if ! grep -q '^LUMINARA_CMS_MODE=native' deploy/.env.example 2>/dev/null; then
  warn "deploy/.env.example should recommend LUMINARA_CMS_MODE=native"
fi

# --- Version / tag ---
if [[ -n "${TAG:-}" ]]; then
  expected="v${PKG_VERSION}"
  if [[ "$TAG" != "$expected" ]]; then
    fail "git tag $TAG does not match package.json version (expected $expected)"
  fi
  pass "tag $TAG matches package.json"
fi

# --- Icons ---
ICO="$ROOT/build-resources/icons/icon.ico"
PNG="$ROOT/apps/desktop/build/icon.png"
[[ -f "$PNG" ]] || fail "missing $PNG (run: python scripts/generate_build_assets.py)"
if [[ -f "$ICO" ]]; then
  magic=$(head -c 4 "$ICO" | od -An -tx1 | tr -d ' \n')
  if [[ "$magic" != "00000100" ]]; then
    fail "icon.ico does not look like a real ICO (magic $magic)"
  fi
  pass "icon.ico present and valid header"
else
  fail "missing $ICO"
fi

# --- Ollama sidecar (Windows bundle) ---
OLLAMA="$ROOT/runtime/installers/OllamaSetup.exe"
if [[ -f "$OLLAMA" ]]; then
  pass "OllamaSetup.exe bundled ($(du -h "$OLLAMA" | cut -f1))"
else
  if [[ "$FULL" -eq 1 ]]; then
    echo "==> Downloading Ollama sidecar (Windows)"
    pwsh -NoProfile -File "$ROOT/scripts/package_ollama_sidecar.ps1" || fail "Ollama download failed"
    pass "OllamaSetup.exe downloaded"
  else
    fail "missing $OLLAMA (run: pwsh -File scripts/package_ollama_sidecar.ps1 or --full)"
  fi
fi

# --- electron-builder publisher ---
if ! grep -q 'Luminara Digital Pty Ltd' "$ROOT/apps/desktop/electron-builder.yml"; then
  fail "electron-builder.yml missing publisherName Luminara Digital Pty Ltd"
fi
pass "electron-builder publisher configured"

# --- Diagnostics redaction tests ---
if [[ -d "$ROOT/.venv" ]]; then
  # shellcheck disable=SC1091
  source "$ROOT/.venv/bin/activate"
elif [[ -d "$ROOT/venv" ]]; then
  # shellcheck disable=SC1091
  source "$ROOT/venv/bin/activate"
fi
python -m pytest tests/test_desktop_diagnostics_redaction.py -q --tb=short -o "addopts="
pass "diagnostics export redaction tests"

# --- Desktop typecheck ---
echo "==> Desktop typecheck"
cd "$ROOT/apps/desktop"
if [[ -f package-lock.json ]]; then
  npm ci --prefer-offline --no-audit --no-fund 2>/dev/null || npm install --no-audit --no-fund
fi
npm run typecheck
pass "desktop TypeScript"

if [[ "$FULL" -eq 1 ]]; then
  echo "==> Generate build assets"
  python "$ROOT/scripts/generate_build_assets.py"
  pass "build assets generated"
fi

echo ""
echo "=============================================="
echo " Automated pre-release gates: PASSED"
echo "=============================================="
echo ""
echo "Manual gates still required (see docs/RELEASE_CHECKLIST.md):"
echo "  - CODESIGN_CERT_* + signed installer + signtool verify"
echo "  - GitHub Release + auto-updater smoke (install N-1 → update)"
echo "  - Fresh Windows VM onboarding (no prior Ollama)"
echo "  - Google OAuth, approval inbox, cold email x5, weekly intel"
echo "  - Rotate any keys exposed in chat (Qdrant, etc.)"
echo "  - On each machine: python scripts/apply_native_cms_env.py"
echo ""
