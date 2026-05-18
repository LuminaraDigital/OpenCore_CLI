#!/usr/bin/env bash
# =============================================================================
# migrate_to_opencore.sh — Copy Hermes home data to OpenCore home (safe migrate)
#
# Copies ~/.hermes → ~/.opencore (never moves or deletes the source).
# Safe to run multiple times (idempotent).
#
# Usage:
#   bash scripts/migrate_to_opencore.sh
#   ./scripts/migrate_to_opencore.sh   # after chmod +x
# =============================================================================

set -euo pipefail

HERMES_HOME="${HOME}/.hermes"
OPENCORE_HOME="${HOME}/.opencore"
EXPORT_LINE='export OPENCORE_HOME="${HOME}/.opencore"'

# Colors (optional; degrade gracefully)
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

append_opencore_home_if_missing() {
  local rcfile="$1"
  [[ -f "$rcfile" ]] || return 0

  # Match OPENCORE_HOME= with or without export; any path assignment counts.
  if grep -qE '(^|[[:space:]])(export[[:space:]]+)?OPENCORE_HOME=' "$rcfile" 2>/dev/null; then
    info "OPENCORE_HOME already set in $(basename "$rcfile") — skipped"
    return 0
  fi

  {
    echo ""
    echo "# OpenCore CLI — added by scripts/migrate_to_opencore.sh"
    echo "$EXPORT_LINE"
  } >>"$rcfile"
  ok "Appended OPENCORE_HOME to $(basename "$rcfile")"
}

print_quick_start() {
  echo ""
  echo -e "${CYAN}Quick start${RESET}"
  info "Reload your shell (or open a new terminal), then:"
  echo ""
  echo "  export OPENCORE_HOME=\"\${HOME}/.opencore\""
  echo "  hermes setup          # or: pip install -e ."
  echo "  hermes                # interactive CLI"
  echo "  hermes --tui          # terminal UI"
  echo "  hermes gateway run    # messaging gateway"
  echo ""
  info "Your original Hermes data remains at: ${HERMES_HOME}"
  info "OpenCore will use: ${OPENCORE_HOME}"
  echo ""
}

echo ""
echo "OpenCore migration — Hermes → OpenCore home directory"
echo "======================================================"
echo ""

hermes_exists=false
opencore_exists=false

if [[ -d "$HERMES_HOME" ]]; then
  hermes_exists=true
fi
if [[ -e "$OPENCORE_HOME" ]]; then
  opencore_exists=true
fi

if [[ "$hermes_exists" == false ]]; then
  echo "No Hermes data found — fresh install"
  info "Nothing to copy. New installs default to ~/.opencore when OPENCORE_HOME is unset."
  append_opencore_home_if_missing "${HOME}/.bashrc"
  append_opencore_home_if_missing "${HOME}/.zshrc"
  print_quick_start
  exit 0
fi

if [[ "$opencore_exists" == true ]]; then
  echo "Already migrated — nothing to do"
  info "Found existing: ${OPENCORE_HOME}"
  info "Source preserved: ${HERMES_HOME}"
  append_opencore_home_if_missing "${HOME}/.bashrc"
  append_opencore_home_if_missing "${HOME}/.zshrc"
  print_quick_start
  exit 0
fi

# ~/.hermes exists and ~/.opencore does not — copy (never delete source).
echo "Copying Hermes data to OpenCore home..."
info "From: ${HERMES_HOME}"
info "To:   ${OPENCORE_HOME}"
echo ""

if ! cp -a "$HERMES_HOME" "$OPENCORE_HOME"; then
  echo "Copy failed. Your Hermes data at ${HERMES_HOME} was not modified." >&2
  exit 1
fi

ok "Copied ${HERMES_HOME} → ${OPENCORE_HOME}"
warn "Original Hermes directory was NOT removed (safe to keep as backup)."

append_opencore_home_if_missing "${HOME}/.bashrc"
append_opencore_home_if_missing "${HOME}/.zshrc"

echo ""
echo "Migration complete."
info "OpenCore CLI will use OPENCORE_HOME when set, or HERMES_HOME for legacy installs."
print_quick_start

exit 0
