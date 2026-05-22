#!/usr/bin/env bash
# Build website/static/luminara-download.json from package.json + installer SHA256.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(node -p "require('$ROOT/apps/desktop/package.json').version")"
OUT="$ROOT/website/static/luminara-download.json"
mkdir -p "$(dirname "$OUT")"

INSTALLER="${1:-}"
if [[ -z "${INSTALLER}" ]]; then
  INSTALLER="$(find "$ROOT/apps/desktop/dist/installers" -name 'Luminara*.exe' -type f 2>/dev/null | head -1 || true)"
fi

SHA256=""
SIZE=0
FILENAME="Luminara-Digital-Setup-${VERSION}.exe"
URL="https://github.com/LuminaraDigital/luminara-desktop/releases/download/v${VERSION}/${FILENAME}"

if [[ -n "${INSTALLER}" && -f "${INSTALLER}" ]]; then
  FILENAME="$(basename "${INSTALLER}")"
  URL="https://github.com/LuminaraDigital/luminara-desktop/releases/download/v${VERSION}/${FILENAME}"
  if command -v sha256sum >/dev/null 2>&1; then
    SHA256="$(sha256sum "${INSTALLER}" | awk '{print $1}')"
  else
    SHA256="$(shasum -a 256 "${INSTALLER}" | awk '{print $1}')"
  fi
  SIZE="$(stat -c '%s' "${INSTALLER}" 2>/dev/null || stat -f '%z' "${INSTALLER}")"
  echo "Hashed: ${INSTALLER}"
else
  echo "WARN: no installer found — sha256 will be empty" >&2
fi

RELEASED="$(date -u +%Y-%m-%d)"
cat > "${OUT}" <<EOF
{
  "product": "Luminara Digital",
  "version": "${VERSION}",
  "released_at": "${RELEASED}",
  "publisher": "Luminara Digital Pty Ltd",
  "downloads": {
    "windows": {
      "filename": "${FILENAME}",
      "url": "${URL}",
      "sha256": "${SHA256}",
      "size_bytes": ${SIZE:-0}
    }
  },
  "release_notes_url": "https://github.com/LuminaraDigital/luminara-desktop/releases/tag/v${VERSION}",
  "privacy_url": "https://github.com/LuminaraDigital/OpenCore_CLI/blob/main/docs/legal/PRIVACY.md",
  "terms_url": "https://github.com/LuminaraDigital/OpenCore_CLI/blob/main/docs/legal/TERMS.md"
}
EOF
echo "Wrote ${OUT}"
