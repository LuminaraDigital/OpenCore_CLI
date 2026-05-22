#!/usr/bin/env bash
# =============================================================================
# migrate_to_opencore.sh — Copy legacy agent home data to ~/.luminara (safe migrate)
#
# Copies ~/.hermes or ~/.opencore → ~/.luminara (never moves or deletes the source).
# Safe to run multiple times (idempotent).
#
# Usage:
#   bash scripts/migrate_to_opencore.sh
# =============================================================================

set -euo pipefail

LEGACY_HERMES="${HOME}/.hermes"
LEGACY_OPENCORE="${HOME}/.opencore"
LUMINARA_HOME="${HOME}/.luminara"
EXPORT_LINE='export LUMINARA_HOME="${HOME}/.luminara"'

if [[ -t 1 ]]; then
  GREEN='\033[0;32m'
  YELLOW='\033[1;33m'
  CYAN='\033[0;36m'
  DIM='\033[2m'
  RESET='\033[0m'
else
  GREEN='' YELLOW='' CYAN='' DIM='' RESET=''
fi

info()  { echo -e "${DIM}  $*${RESET}"; }
ok()    { echo -e "${GREEN}✓ $*${RESET}"; }
warn()  { echo -e "${YELLOW}⚠ $*${RESET}"; }

append_luminara_home_if_missing() {
  local rcfile="$1"
  [[ -f "$rcfile" ]] || return 0

  if grep -qE '(^|[[:space:]])(export[[:space:]]+)?(LUMINARA_HOME|OPENCORE_HOME|HERMES_HOME)=' "$rcfile" 2>/dev/null; then
    info "LUMINARA_HOME already set in $(basename "$rcfile") — skipped"
    return 0
  fi

  {
    echo ""
    echo "# Luminara Agent — added by scripts/migrate_to_opencore.sh"
    echo "$EXPORT_LINE"
  } >>"$rcfile"
  ok "Appended LUMINARA_HOME to $(basename "$rcfile")"
}

print_quick_start() {
  echo ""
  echo -e "${CYAN}Quick start${RESET}"
  info "Reload your shell (or open a new terminal), then:"
  echo ""
  echo "  export LUMINARA_HOME=\"\${HOME}/.luminara\""
  echo "  luminara setup"
  echo "  luminara                # interactive CLI"
  echo "  luminara --tui          # terminal UI"
  echo "  luminara gateway run    # messaging gateway"
  echo ""
  info "Legacy data (if any) remains at: ${LEGACY_HERMES} or ${LEGACY_OPENCORE}"
  info "Luminara will use: ${LUMINARA_HOME}"
  echo ""
}

echo ""
echo "Luminara migration — legacy home → ~/.luminara"
echo "=============================================="
echo ""

source_home=""
if [[ -d "$LEGACY_OPENCORE" ]]; then
  source_home="$LEGACY_OPENCORE"
elif [[ -d "$LEGACY_HERMES" ]]; then
  source_home="$LEGACY_HERMES"
fi

if [[ -e "$LUMINARA_HOME" ]]; then
  echo "Already migrated — nothing to do"
  info "Found existing: ${LUMINARA_HOME}"
  [[ -n "$source_home" ]] && info "Legacy source preserved: ${source_home}"
  append_luminara_home_if_missing "${HOME}/.bashrc"
  append_luminara_home_if_missing "${HOME}/.zshrc"
  print_quick_start
  exit 0
fi

if [[ -z "$source_home" ]]; then
  echo "No legacy data found — fresh install"
  info "Nothing to copy. New installs default to ~/.luminara when LUMINARA_HOME is unset."
  append_luminara_home_if_missing "${HOME}/.bashrc"
  append_luminara_home_if_missing "${HOME}/.zshrc"
  print_quick_start
  exit 0
fi

echo "Copying legacy agent data to Luminara home..."
info "From: ${source_home}"
info "To:   ${LUMINARA_HOME}"
echo ""

if ! cp -a "$source_home" "$LUMINARA_HOME"; then
  echo "Copy failed. Your legacy data at ${source_home} was not modified." >&2
  exit 1
fi

ok "Copied ${source_home} → ${LUMINARA_HOME}"
warn "Original legacy directory was NOT removed (safe to keep as backup)."

append_luminara_home_if_missing "${HOME}/.bashrc"
append_luminara_home_if_missing "${HOME}/.zshrc"

echo ""
echo "Migration complete."
info "Set LUMINARA_HOME in your shell (see above). OPENCORE_HOME and HERMES_HOME still work as aliases."
print_quick_start

exit 0
