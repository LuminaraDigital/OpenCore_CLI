#!/usr/bin/env bash
# =============================================================================
# OpenCore CLI — Hostinger VPS production installer
# =============================================================================
# Target: Ubuntu 22.04/24.04 LTS (Debian-based). Run as root:
#   curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/deploy/install_vps.sh | sudo bash
# Or from a cloned repo:
#   sudo bash deploy/install_vps.sh
#
# Underlying engine: Hermes Agent (MIT). User-facing branding: OpenCore only.
# =============================================================================

set -euo pipefail

OPENCORE_BASE="/opt/opencore"
OPENCORE_REPO="${OPENCORE_BASE}/OpenCore_CLI"
OPENCORE_VENV="${OPENCORE_BASE}/.venv"
LUMINARA_HOME="${LUMINARA_HOME:-/opt/luminara/.luminara}"
OPENCORE_HOME="${OPENCORE_HOME:-${LUMINARA_HOME}}"
OPENCORE_GIT="https://github.com/LuminaraDigital/OpenCore_CLI.git"
OPENCORE_BRANCH="${OPENCORE_BRANCH:-main}"
SYSTEMD_UNIT="opencore"
INSTALL_EXTRAS="agency,telegram,models-fast,ai-agents"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

log()  { echo -e "${CYAN}→${NC} $*"; }
ok()   { echo -e "${GREEN}✓${NC} $*"; }
warn() { echo -e "${YELLOW}⚠${NC} $*"; }
die()  { echo -e "${RED}✗${NC} $*" >&2; exit 1; }

require_root() {
  if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
    die "Run as root: sudo bash $0"
  fi
}

print_banner() {
  echo ""
  echo -e "${BOLD}${CYAN}"
  cat <<'EOF'
   ___                   ____              
  / _ \ _ __   ___ _ __ / ___|___  _ __ ___
 | | | | '_ \ / _ \ '_ \| |   / _ \| '__/ _ \
 | |_| | |_) |  __/ | | | |__| (_) | | |  __/
  \___/| .__/ \___|_| |_|\____\___/|_|  \___|
       |_|
  OpenCore CLI — VPS production install (Luminara Digital)
EOF
  echo -e "${NC}"
}

apt_packages() {
  log "Updating apt packages..."
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get upgrade -y -qq

  log "Installing system packages (Python 3.11, git, curl, redis, nginx)..."
  apt-get install -y -qq \
    ca-certificates \
    curl \
    git \
    nginx \
    redis-server \
    software-properties-common \
    build-essential \
    pkg-config \
    libssl-dev \
    libffi-dev

  if ! dpkg -l python3.11 python3.11-venv python3.11-dev 2>/dev/null | grep -q '^ii'; then
    if command -v add-apt-repository >/dev/null 2>&1; then
      add-apt-repository -y ppa:deadsnakes/ppa 2>/dev/null || true
      apt-get update -qq
    fi
    apt-get install -y -qq python3.11 python3.11-venv python3.11-dev python3.11-distutils \
      || apt-get install -y -qq python3 python3-venv python3-dev
  fi

  systemctl enable redis-server
  systemctl start redis-server
  systemctl enable nginx
  systemctl start nginx
  ok "System packages installed"
}

install_uv() {
  if command -v uv >/dev/null 2>&1; then
    ok "uv already installed ($(uv --version))"
    return 0
  fi
  log "Installing uv..."
  curl -fsSL https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
  ok "uv installed"
}

prepare_directories() {
  log "Creating ${OPENCORE_BASE} and ${LUMINARA_HOME}..."
  mkdir -p "${OPENCORE_BASE}" "${LUMINARA_HOME}"/{sessions,logs,cron,skills,memories,governance/audit,agents,desktop}
  chmod 755 "${OPENCORE_BASE}"
  chmod 700 "${LUMINARA_HOME}/governance" "${LUMINARA_HOME}/governance/audit" 2>/dev/null || true
  # Legacy path symlink (older docs referenced /opt/opencore/.opencore)
  ln -sfn "${LUMINARA_HOME}" "${OPENCORE_BASE}/.opencore" 2>/dev/null || true
  ok "Directories ready (${LUMINARA_HOME})"
}

clone_or_update_repo() {
  if [[ -d "${OPENCORE_REPO}/.git" ]]; then
    log "Updating existing clone..."
    git -C "${OPENCORE_REPO}" fetch origin "${OPENCORE_BRANCH}"
    git -C "${OPENCORE_REPO}" checkout "${OPENCORE_BRANCH}"
    git -C "${OPENCORE_REPO}" pull --ff-only origin "${OPENCORE_BRANCH}" || warn "git pull failed — using local tree"
  else
    log "Cloning OpenCore CLI from GitHub..."
    git clone --depth 1 --branch "${OPENCORE_BRANCH}" "${OPENCORE_GIT}" "${OPENCORE_REPO}"
  fi
  ok "Source at ${OPENCORE_REPO}"
}

install_python_env() {
  log "Creating virtualenv at ${OPENCORE_VENV}..."
  if [[ ! -d "${OPENCORE_VENV}" ]]; then
    uv venv "${OPENCORE_VENV}" --python python3.11 2>/dev/null \
      || uv venv "${OPENCORE_VENV}" --python python3
  fi

  log "Installing OpenCore CLI with extras [${INSTALL_EXTRAS}]..."
  # shellcheck disable=SC1091
  source "${OPENCORE_VENV}/bin/activate"
  uv pip install --upgrade pip wheel setuptools
  uv pip install -e "${OPENCORE_REPO}[${INSTALL_EXTRAS}]"
  deactivate

  ln -sf "${OPENCORE_VENV}/bin/opencore" /usr/local/bin/opencore
  ln -sf "${OPENCORE_VENV}/bin/hermes" /usr/local/bin/hermes
  ok "Python environment installed"
}

setup_env_file() {
  local env_file="${OPENCORE_REPO}/.env"
  local example="${OPENCORE_REPO}/deploy/.env.example"
  if [[ -f "${env_file}" ]]; then
    ok ".env already exists — not overwriting"
    return 0
  fi
  if [[ -f "${example}" ]]; then
    cp "${example}" "${env_file}"
    chmod 600 "${env_file}"
    # Ensure home path matches install layout
    sed -i "s|^LUMINARA_HOME=.*|LUMINARA_HOME=${LUMINARA_HOME}|" "${env_file}" 2>/dev/null || true
    if ! grep -q '^OPENCORE_HOME=' "${env_file}" 2>/dev/null; then
      echo "OPENCORE_HOME=${LUMINARA_HOME}" >> "${env_file}"
    else
      sed -i "s|^OPENCORE_HOME=.*|OPENCORE_HOME=${LUMINARA_HOME}|" "${env_file}" 2>/dev/null || true
    fi
    warn "Created ${env_file} from example — add API keys before starting the service"
  else
    warn "No deploy/.env.example found — create ${env_file} manually"
  fi
}

install_systemd_unit() {
  local unit_src="${OPENCORE_REPO}/deploy/opencore.service"
  local unit_dst="/etc/systemd/system/${SYSTEMD_UNIT}.service"

  if [[ ! -f "${unit_src}" ]]; then
    die "Missing ${unit_src} — clone may be incomplete"
  fi

  log "Installing systemd unit → ${unit_dst}"
  cp "${unit_src}" "${unit_dst}"
  systemctl daemon-reload
  systemctl enable "${SYSTEMD_UNIT}"
  ok "Systemd unit installed and enabled"
}

start_service() {
  log "Starting ${SYSTEMD_UNIT}..."
  if systemctl restart "${SYSTEMD_UNIT}"; then
    sleep 2
    if systemctl is-active --quiet "${SYSTEMD_UNIT}"; then
      ok "Service is running"
    else
      warn "Service started but may have exited — check: journalctl -u ${SYSTEMD_UNIT} -n 50"
    fi
  else
    warn "Could not start ${SYSTEMD_UNIT} — configure .env and run: systemctl start ${SYSTEMD_UNIT}"
  fi
}

print_next_steps() {
  echo ""
  echo -e "${GREEN}${BOLD}OpenCore VPS install complete${NC}"
  echo ""
  echo "  1. Edit secrets:  nano ${OPENCORE_REPO}/.env"
  echo "  2. Optional tunnel: bash ${OPENCORE_REPO}/deploy/cloudflare_tunnel.sh"
  echo "  3. Check status:    systemctl status ${SYSTEMD_UNIT}"
  echo "  4. View logs:       journalctl -u ${SYSTEMD_UNIT} -f"
  echo "  5. Test Telegram:   message your bot after TELEGRAM_BOT_TOKEN is set"
  echo ""
  echo "  Home: ${LUMINARA_HOME}"
  echo "  Verify:  bash ${OPENCORE_REPO}/deploy/verify_vps_production.sh"
  echo ""
}

main() {
  require_root
  print_banner
  apt_packages
  install_uv
  prepare_directories
  clone_or_update_repo
  if [[ -x "${OPENCORE_REPO}/deploy/install_ollama_vps.sh" ]]; then
    log "Installing Ollama for remote inference (optional GPU host)..."
    bash "${OPENCORE_REPO}/deploy/install_ollama_vps.sh" || warn "Ollama VPS install skipped or failed"
  fi
  install_python_env
  setup_env_file
  bootstrap_agency_home
  install_systemd_unit
  start_service
  print_next_steps
}

bootstrap_agency_home() {
  local script="${OPENCORE_REPO}/deploy/bootstrap_agency_home.sh"
  if [[ ! -x "${script}" ]]; then
    chmod +x "${script}" 2>/dev/null || true
  fi
  if [[ -f "${script}" ]]; then
    log "Bootstrapping agency home (employees, HEARTBEAT, native CMS)..."
    LUMINARA_HOME="${LUMINARA_HOME}" OPENCORE_HOME="${LUMINARA_HOME}" OPENCORE_VENV="${OPENCORE_VENV}" \
      bash "${script}" || warn "bootstrap_agency_home.sh failed — run manually after .env is ready"
    ok "Agency home bootstrap attempted"
  else
    warn "Missing ${script}"
  fi
}

main "$@"
