#!/usr/bin/env bash
# =============================================================================
# Ollama on Ubuntu VPS — official install + remote access + tool models
# =============================================================================
# Run on the GPU/VPS host (root):
#   curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/deploy/install_ollama_vps.sh | sudo bash
#
# After install, on your desktop/laptop set in ~/.luminara/.env:
#   OLLAMA_HOST=http://YOUR_VPS_IP:11434
#
# Optional cluster: https://github.com/K2/olol — run olol proxy on :8000 and set
#   OLLAMA_HOST=http://YOUR_VPS_IP:8000
# =============================================================================

set -euo pipefail

OLLAMA_LISTEN="${OLLAMA_LISTEN:-0.0.0.0:11434}"
PULL_TOOL_MODEL="${PULL_TOOL_MODEL:-wesjos/Qwen3-4B-toolcall:q4_k_m}"
OPEN_FIREWALL="${OPEN_FIREWALL:-0}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()  { echo -e "${CYAN}→${NC} $*"; }
ok()   { echo -e "${GREEN}✓${NC} $*"; }
warn() { echo -e "${YELLOW}⚠${NC} $*"; }
die()  { echo -e "${RED}✗${NC} $*" >&2; exit 1; }

require_root() {
  [[ "${EUID:-$(id -u)}" -ne 0 ]] && die "Run as root: sudo bash $0"
}

install_ollama() {
  if command -v ollama >/dev/null 2>&1; then
    ok "Ollama already installed ($(ollama --version 2>/dev/null || echo unknown))"
    return 0
  fi
  log "Installing Ollama from https://ollama.com/install.sh ..."
  curl -fsSL https://ollama.com/install.sh | sh
  ok "Ollama installed"
}

configure_listen_all() {
  log "Configuring Ollama to listen on ${OLLAMA_LISTEN} ..."
  mkdir -p /etc/systemd/system/ollama.service.d
  cat >/etc/systemd/system/ollama.service.d/override.conf <<EOF
[Service]
Environment="OLLAMA_HOST=${OLLAMA_LISTEN}"
Environment="OLLAMA_ORIGINS=*"
EOF
  systemctl daemon-reload
  systemctl enable ollama
  systemctl restart ollama
  sleep 2
  ok "Ollama service restarted"
}

verify_local() {
  log "Verifying /api/tags on 127.0.0.1:11434 ..."
  if curl -sf http://127.0.0.1:11434/api/tags >/dev/null; then
    ok "Ollama API responding locally"
  else
    warn "Ollama not responding yet — check: journalctl -u ollama -n 40"
    return 1
  fi
}

maybe_firewall() {
  if [[ "${OPEN_FIREWALL}" != "1" ]]; then
    warn "Firewall unchanged. To allow remote clients: OPEN_FIREWALL=1 sudo -E bash $0"
    return 0
  fi
  if command -v ufw >/dev/null 2>&1; then
    ufw allow 11434/tcp comment 'Ollama API' || true
    ok "ufw: allowed 11434/tcp"
  else
    warn "ufw not found — open TCP 11434 in your cloud security group"
  fi
}

pull_tool_model() {
  if [[ -z "${PULL_TOOL_MODEL}" ]]; then
    return 0
  fi
  log "Pulling tool model ${PULL_TOOL_MODEL} (may take several minutes)..."
  if ollama pull "${PULL_TOOL_MODEL}"; then
    ok "Model ${PULL_TOOL_MODEL} ready"
  else
    warn "Pull failed — run manually: ollama pull ${PULL_TOOL_MODEL}"
  fi
}

print_client_steps() {
  local ip
  ip="$(curl -fsSL -m 3 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
  echo ""
  echo -e "${GREEN}Ollama VPS ready${NC}"
  echo ""
  echo "  Desktop ~/.luminara/.env:"
  echo "    OLLAMA_HOST=http://${ip}:11434"
  echo "    LUMINARA_COPILOT_PREFER_OLLAMA=1"
  echo ""
  echo "  Do NOT use /v1 or /api/chat/completions in OLLAMA_HOST — only the host root."
  echo ""
  echo "  Test from your machine:"
  echo "    curl http://${ip}:11434/api/tags"
  echo ""
  echo "  Optional OLOL cluster (https://github.com/K2/olol):"
  echo "    pip install 'olol[proxy]' && olol proxy --host 0.0.0.0 --port 8000 --discovery"
  echo "    OLLAMA_HOST=http://${ip}:8000"
  echo ""
}

main() {
  require_root
  install_ollama
  configure_listen_all
  verify_local || true
  maybe_firewall
  pull_tool_model
  print_client_steps
}

main "$@"
