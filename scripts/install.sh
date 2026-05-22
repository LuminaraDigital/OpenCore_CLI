#!/usr/bin/env bash
# =============================================================================
# OpenCore CLI installer — Linux, macOS, WSL2, Termux
# =============================================================================
# Underlying engine: Hermes Agent (MIT). User-facing branding: OpenCore only.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/scripts/install.sh | bash
#
# Options:
#   --skip-migrate   Do not run migrate_to_opencore.sh
#   --skip-profile   Do not append OPENCORE_HOME to shell rc files
#   -h, --help       Show help
# =============================================================================

set -euo pipefail

# Avoid shadowing a different checkout when launched from another agent session.
if [[ -n "${PYTHONPATH:-}" ]]; then
  unset PYTHONPATH
fi
if [[ -n "${PYTHONHOME:-}" ]]; then
  unset PYTHONHOME
fi
export UV_NO_CONFIG=1

OPENCORE_REPO_HTTPS="https://github.com/LuminaraDigital/OpenCore_CLI.git"
OPENCORE_RAW_BASE="https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main"
LUMINARA_HOME="${LUMINARA_HOME:-${HOME}/.luminara}"
OPENCORE_HOME="${OPENCORE_HOME:-${LUMINARA_HOME}}"
PYTHON_MIN="3.11"
SKIP_MIGRATE=false
SKIP_PROFILE=false

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
DIM='\033[2m'
BOLD='\033[1m'
NC='\033[0m'

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-migrate) SKIP_MIGRATE=true; shift ;;
    --skip-profile) SKIP_PROFILE=true; shift ;;
    -h|--help)
      cat <<'EOF'
OpenCore CLI installer

Options:
  --skip-migrate   Skip legacy home migration to ~/.luminara
  --skip-profile   Skip writing OPENCORE_HOME to shell rc files
  -h, --help       Show this help
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

log_info()  { echo -e "${CYAN}→${NC} $*"; }
log_ok()    { echo -e "${GREEN}✓${NC} $*"; }
log_warn()  { echo -e "${YELLOW}⚠${NC} $*"; }
log_err()   { echo -e "${RED}✗${NC} $*" >&2; }

print_banner() {
  echo ""
  echo -e "${MAGENTA}${BOLD}"
  cat <<'EOF'
    ___                   ____              
   / _ \ _ __   ___ _ __ / ___|___  _ __ ___
  | | | | '_ \ / _ \ '_ \| |   / _ \| '__/ _ \
  | |_| | |_) |  __/ | | | |__| (_) | | |  __/
   \___/| .__/ \___|_| |_|\____\___/|_|  \___|
        |_|

  ⚡ Luminara Agent — by Luminara Digital
EOF
  echo -e "${NC}"
}

detect_os() {
  case "$(uname -s)" in
    Linux*)
      if [[ -n "${TERMUX_VERSION:-}" ]] || [[ "${PREFIX:-}" == *com.termux* ]]; then
        OS="termux"
        OS_LABEL="Android (Termux)"
      elif grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null; then
        OS="wsl"
        OS_LABEL="Linux (WSL2)"
      else
        OS="linux"
        OS_LABEL="Linux"
      fi
      ;;
    Darwin*)
      OS="macos"
      OS_LABEL="macOS"
      ;;
    CYGWIN*|MINGW*|MSYS*)
      log_err "Native Windows detected."
      log_info "Use PowerShell instead:"
      log_info "  irm ${OPENCORE_RAW_BASE}/scripts/install.ps1 | iex"
      exit 1
      ;;
    *)
      OS="unknown"
      OS_LABEL="Unknown ($(uname -s))"
      log_warn "Untested platform — continuing anyway."
      ;;
  esac
  log_ok "Detected: ${OS_LABEL}"
}

find_uv() {
  if command -v uv >/dev/null 2>&1; then
    UV_CMD="uv"
    return 0
  fi
  for candidate in "${HOME}/.local/bin/uv" "${HOME}/.cargo/bin/uv"; do
    if [[ -x "$candidate" ]]; then
      UV_CMD="$candidate"
      return 0
    fi
  done
  return 1
}

install_uv() {
  log_info "Checking for uv..."
  if find_uv; then
    log_ok "uv found ($("$UV_CMD" --version 2>/dev/null || echo installed))"
    return 0
  fi

  log_info "Installing uv..."
  local installer log
  log="$(mktemp 2>/dev/null || echo "/tmp/opencore-uv-$$.log")"
  if ! curl -fsSL https://astral.sh/uv/install.sh -o "${log}.sh"; then
    log_err "Could not download uv installer."
    return 1
  fi
  if ! sh "${log}.sh" >>"$log" 2>&1; then
    log_warn "uv install script failed (see ${log})."
    rm -f "${log}.sh" "$log"
    return 1
  fi
  rm -f "${log}.sh" "$log"

  if find_uv; then
    log_ok "uv installed"
    return 0
  fi
  return 1
}

ensure_python() {
  log_info "Checking Python ${PYTHON_MIN}+..."

  if [[ "$OS" == "termux" ]]; then
    if command -v python >/dev/null 2>&1 && python -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)'; then
      log_ok "Python $(python --version 2>/dev/null)"
      return 0
    fi
    log_info "Installing Python via pkg..."
    pkg install -y python >/dev/null 2>&1 || true
    if command -v python >/dev/null 2>&1; then
      log_ok "Python $(python --version 2>/dev/null)"
      return 0
    fi
    log_err "Python 3.11+ required on Termux: pkg install python"
    return 1
  fi

  if ! find_uv; then
    if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)'; then
      log_ok "Using system Python $(python3 --version 2>/dev/null)"
      return 0
    fi
    log_err "uv or Python ${PYTHON_MIN}+ is required."
    return 1
  fi

  if py="$("$UV_CMD" python find "$PYTHON_MIN" 2>/dev/null)" && [[ -n "$py" ]]; then
    log_ok "Python $($py --version 2>/dev/null || echo "$PYTHON_MIN")"
    return 0
  fi

  log_info "Installing Python ${PYTHON_MIN} via uv..."
  if "$UV_CMD" python install "$PYTHON_MIN"; then
    log_ok "Python installed"
    return 0
  fi

  if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)'; then
    log_ok "Using system Python $(python3 --version 2>/dev/null)"
    return 0
  fi

  log_err "Python ${PYTHON_MIN}+ is required."
  return 1
}

install_opencore_uv() {
  log_info "Installing OpenCore CLI from GitHub (uv tool)..."
  if ! "$UV_CMD" tool install --force "git+${OPENCORE_REPO_HTTPS}"; then
    return 1
  fi
  export PATH="${HOME}/.local/bin:${PATH}"
  if command -v opencore >/dev/null 2>&1 || command -v hermes >/dev/null 2>&1; then
    log_ok "OpenCore CLI installed to ~/.local/bin"
    return 0
  fi
  log_warn "Install finished but the opencore command is not on PATH yet."
  return 0
}

install_opencore_pip() {
  log_info "Falling back to pip install..."
  local pip_cmd=""
  if command -v pip3 >/dev/null 2>&1; then
    pip_cmd="pip3"
  elif command -v pip >/dev/null 2>&1; then
    pip_cmd="pip"
  elif command -v python3 >/dev/null 2>&1; then
    pip_cmd="python3 -m pip"
  else
    return 1
  fi

  if $pip_cmd install --user --upgrade "git+${OPENCORE_REPO_HTTPS}"; then
    export PATH="${HOME}/.local/bin:${PATH}"
    log_ok "OpenCore CLI installed via pip (--user)"
    return 0
  fi
  return 1
}

install_opencore() {
  if find_uv; then
    if install_opencore_uv; then
      return 0
    fi
    log_warn "uv tool install failed — trying pip..."
  else
    log_info "Installing via pip (uv not available)..."
  fi
  if install_opencore_pip; then
    return 0
  fi
  log_err "Could not install OpenCore CLI from GitHub."
  log_info "Check network access and try manually:"
  log_info "  uv tool install git+${OPENCORE_REPO_HTTPS}"
  log_info "  # or: pip install --user git+${OPENCORE_REPO_HTTPS}"
  return 1
}

run_migration() {
  if [[ "$SKIP_MIGRATE" == true ]]; then
    log_info "Skipping migration (--skip-migrate)"
    return 0
  fi

  local migrate_script=""
  if [[ -f "$(dirname "$0")/migrate_to_opencore.sh" ]]; then
    migrate_script="$(cd "$(dirname "$0")" && pwd)/migrate_to_opencore.sh"
  elif [[ -f "./scripts/migrate_to_opencore.sh" ]]; then
    migrate_script="$(pwd)/scripts/migrate_to_opencore.sh"
  else
    migrate_script="$(mktemp 2>/dev/null || echo "/tmp/migrate_to_opencore.sh")"
    log_info "Downloading migration script..."
    if ! curl -fsSL "${OPENCORE_RAW_BASE}/scripts/migrate_to_opencore.sh" -o "$migrate_script"; then
      log_warn "Could not download migration script — skipping."
      return 0
    fi
    chmod +x "$migrate_script" 2>/dev/null || true
  fi

  log_info "Running migration (safe copy ~/.hermes → ~/.opencore)..."
  bash "$migrate_script" || log_warn "Migration reported an issue — you can re-run: bash scripts/migrate_to_opencore.sh"
}

append_opencore_home() {
  if [[ "$SKIP_PROFILE" == true ]]; then
    return 0
  fi

  local line='export LUMINARA_HOME="${HOME}/.luminara"'
  local comment="# Luminara Agent — added by install.sh"
  local files=()

  case "${SHELL:-}" in
    */zsh) files+=("${HOME}/.zshrc") ;;
    */fish) files+=("${HOME}/.config/fish/config.fish") ;;
    *) files+=("${HOME}/.bashrc") ;;
  esac
  [[ -f "${HOME}/.profile" ]] && files+=("${HOME}/.profile")
  [[ -f "${HOME}/.zshrc" ]] && files+=("${HOME}/.zshrc")

  local f
  for f in "${files[@]}"; do
    [[ -f "$f" ]] || continue
    if grep -qE '(^|[[:space:]])(export[[:space:]]+)?(LUMINARA_HOME|OPENCORE_HOME)=' "$f" 2>/dev/null; then
      log_info "LUMINARA_HOME already in $(basename "$f")"
      continue
    fi
    {
      echo ""
      echo "$comment"
      echo "$line"
    } >>"$f"
    log_ok "Added LUMINARA_HOME to $(basename "$f")"
  done

  export LUMINARA_HOME="${LUMINARA_HOME}"
  export OPENCORE_HOME="${LUMINARA_HOME}"
}

ensure_config_dir() {
  mkdir -p "${LUMINARA_HOME}"/{sessions,logs,cron,skills,memories}
  if [[ ! -f "${LUMINARA_HOME}/.env" ]]; then
    touch "${LUMINARA_HOME}/.env"
    chmod 600 "${LUMINARA_HOME}/.env" 2>/dev/null || true
  fi
}

print_success() {
  local cmd="luminara"
  if ! command -v luminara >/dev/null 2>&1; then
    if command -v opencore >/dev/null 2>&1; then cmd="opencore"
    elif command -v hermes >/dev/null 2>&1; then cmd="hermes"
    else cmd="luminara"
    fi
  fi

  echo ""
  echo -e "${GREEN}${BOLD}"
  echo "┌─────────────────────────────────────────────────────────┐"
  echo "│           ✓ Luminara Agent installed successfully         │"
  echo "└─────────────────────────────────────────────────────────┘"
  echo -e "${NC}"
  echo ""
  echo -e "${CYAN}Home:${NC}  ${LUMINARA_HOME}"
  echo -e "${CYAN}Config:${NC} ${LUMINARA_HOME}/config.yaml"
  echo -e "${CYAN}Keys:${NC}   ${LUMINARA_HOME}/.env"
  echo ""
  echo -e "${BOLD}Quick start${NC}"
  echo ""
  echo "  export LUMINARA_HOME=\"\${HOME}/.luminara\"   # if not in your shell yet"
  echo "  ${cmd} setup          # API keys and first-time setup"
  echo "  ${cmd}                 # interactive chat"
  echo "  ${cmd} --tui            # terminal UI"
  echo "  ${cmd} employees list   # AI employee org chart"
  echo "  ${cmd} gateway run      # messaging gateway"
  echo ""
  if [[ "$OS" != "termux" ]] && ! echo ":${PATH}:" | grep -q ":${HOME}/.local/bin:"; then
    echo -e "${YELLOW}Reload your shell so ~/.local/bin is on PATH:${NC}"
    echo "  source ~/.bashrc   # or ~/.zshrc"
    echo ""
  fi
  echo -e "${DIM}Docs: https://luminaradigital.io${NC}"
  echo ""
}

main() {
  print_banner
  detect_os

  if ! install_uv; then
    log_warn "uv not available — pip-only path."
  fi

  if ! ensure_python; then
    exit 1
  fi

  if ! install_opencore; then
    exit 1
  fi

  run_migration
  append_opencore_home
  ensure_config_dir
  print_success
}

main "$@"
