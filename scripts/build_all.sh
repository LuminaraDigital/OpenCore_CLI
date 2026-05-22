#!/usr/bin/env bash
# Master build: PyInstaller backend → Vite renderer → electron-builder installers.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DESKTOP="$ROOT/apps/desktop"
INSTALLERS_OUT="$DESKTOP/dist/installers"
PLATFORM="${1:-}"

echo "=============================================="
echo " Luminara Desktop — production build"
echo "=============================================="

echo ""
echo "[1/4] Python backend (PyInstaller)"
bash "$ROOT/scripts/build_backend.sh"

echo ""
echo "[2/4] React renderer (Vite)"
cd "$DESKTOP"
npm ci
npm run build

echo ""
echo "[3/4] Generate branding assets"
python "$ROOT/scripts/generate_build_assets.py"

echo ""
echo "[3b/4] Electron main + compile (electron-builder in CI or: npm run dist)"
npm run build

if [[ -n "$PLATFORM" ]] && [[ "${SKIP_ELECTRON_BUILDER:-}" != "1" ]]; then
  case "$PLATFORM" in
    win|windows) npx electron-builder --win -c electron-builder.yml ;;
    mac|darwin) npx electron-builder --mac -c electron-builder.yml ;;
    linux) npx electron-builder --linux -c electron-builder.yml ;;
    *) echo "Unknown platform: $PLATFORM" >&2; exit 1 ;;
  esac
fi

echo ""
echo "[4/4] Post-build verification"
bash "$ROOT/scripts/post_build_checks.sh" "$INSTALLERS_OUT"

echo ""
echo "Done. Installers: $INSTALLERS_OUT"
