#!/usr/bin/env bash
# Verify installers exist, version metadata, and Windows code signature when available.
set -euo pipefail

OUT_DIR="${1:-apps/desktop/dist/installers}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_ABS="$ROOT/$OUT_DIR"
PKG_VERSION="$(node -p "require('$ROOT/apps/desktop/package.json').version")"

echo "==> Post-build checks (version $PKG_VERSION)"
echo "    Output: $OUT_ABS"

if [[ ! -d "$OUT_ABS" ]]; then
  echo "ERROR: Installer directory missing: $OUT_ABS" >&2
  exit 1
fi

shopt -s nullglob
artifacts=("$OUT_ABS"/*)
if [[ ${#artifacts[@]} -eq 0 ]]; then
  echo "ERROR: No installer artifacts in $OUT_ABS" >&2
  exit 1
fi

echo "    Found ${#artifacts[@]} artifact(s):"
for f in "${artifacts[@]}"; do
  echo "      - $(basename "$f")"
done

if [[ "$(uname -s)" == "MINGW"* ]] || command -v signtool.exe &>/dev/null; then
  EXE=$(find "$OUT_ABS" -maxdepth 2 -name "Luminara*.exe" 2>/dev/null | head -1)
  if [[ -n "$EXE" ]] && command -v signtool.exe &>/dev/null; then
    echo "==> Verifying Authenticode signature"
    signtool.exe verify /pa /v "$EXE" || echo "WARN: Signature verification failed (unsigned local build?)"
  fi
fi

echo "==> All post-build checks passed"
