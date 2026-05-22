#!/usr/bin/env bash
# =============================================================================
# Cloudflare Tunnel — OpenCore API / Ghost webhooks on VPS
# =============================================================================
# Exposes Luminara backend (default :8742) for Ghost webhooks + REST API.
#
# Set in ~/.luminara/.env on the VPS:
#   LUMINARA_WEBHOOK_PUBLIC_BASE=https://hooks.luminaradigital.io
#
# Ghost Admin → Integrations → Webhooks:
#   ${LUMINARA_WEBHOOK_PUBLIC_BASE}/opencore/webhooks/ghost/member-added
#   ${LUMINARA_WEBHOOK_PUBLIC_BASE}/opencore/webhooks/ghost/member-updated
#   ${LUMINARA_WEBHOOK_PUBLIC_BASE}/opencore/webhooks/ghost/post-published
#
# Usage (as root on VPS):
#   sudo bash deploy/cloudflare_tunnel_webhooks.sh
# =============================================================================

set -euo pipefail

TUNNEL_NAME="${TUNNEL_NAME:-luminara-hooks}"
HOSTNAME="${TUNNEL_HOSTNAME:-hooks.luminaradigital.io}"
LOCAL_SERVICE="${LOCAL_SERVICE:-http://127.0.0.1:8742}"
CLOUDFLARED_CONFIG="${CLOUDFLARED_CONFIG:-/root/.cloudflared/config-hooks.yml}"
CRED_DIR="${CRED_DIR:-/root/.cloudflared}"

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
  [[ "${EUID:-$(id -u)}" -eq 0 ]] || die "Run as root: sudo bash $0"
}

install_cloudflared() {
  command -v cloudflared >/dev/null 2>&1 || {
    curl -fsSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o /tmp/cf.deb
    dpkg -i /tmp/cf.deb || apt-get install -f -y -qq
    rm -f /tmp/cf.deb
  }
  ok "cloudflared ready"
}

ensure_login() {
  [[ -f "${CRED_DIR}/cert.pem" ]] || {
    warn "Run: cloudflared tunnel login"
    read -r -p "Press Enter after login... " _
  }
}

create_tunnel() {
  mkdir -p "${CRED_DIR}"
  if cloudflared tunnel list 2>/dev/null | grep -q "${TUNNEL_NAME}"; then
    ok "Tunnel exists"
    return 0
  fi
  cloudflared tunnel create "${TUNNEL_NAME}"
  ok "Tunnel ${TUNNEL_NAME} created"
}

write_config() {
  local tunnel_id cred_file
  tunnel_id="$(cloudflared tunnel list 2>/dev/null | awk -v n="$TUNNEL_NAME" '$0 ~ n {print $1; exit}')"
  cred_file="${CRED_DIR}/${tunnel_id}.json"
  cat >"${CLOUDFLARED_CONFIG}" <<EOF
tunnel: ${tunnel_id}
credentials-file: ${cred_file}

ingress:
  - hostname: ${HOSTNAME}
    service: ${LOCAL_SERVICE}
  - service: http_status:404
EOF
  chmod 600 "${CLOUDFLARED_CONFIG}"
  ok "Config written"
}

route_dns() {
  cloudflared tunnel route dns "${TUNNEL_NAME}" "${HOSTNAME}" 2>/dev/null || \
    warn "CNAME ${HOSTNAME} → ${TUNNEL_NAME}.cfargotunnel.com"
}

install_systemd_service() {
  cat >/etc/systemd/system/cloudflared-hooks.service <<EOF
[Unit]
Description=Cloudflare Tunnel (OpenCore webhooks API)
After=network-online.target opencore.service

[Service]
ExecStart=/usr/bin/cloudflared --config ${CLOUDFLARED_CONFIG} tunnel run
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable cloudflared-hooks
  systemctl restart cloudflared-hooks
  ok "cloudflared-hooks enabled"
}

print_summary() {
  echo ""
  echo -e "${GREEN}Webhook API tunnel ready${NC}"
  echo "  https://${HOSTNAME}/ghost-cms/status"
  echo "  LUMINARA_WEBHOOK_PUBLIC_BASE=https://${HOSTNAME}"
  echo ""
}

main() {
  require_root
  install_cloudflared
  ensure_login
  create_tunnel
  write_config
  route_dns
  install_systemd_service
  print_summary
}

main "$@"
