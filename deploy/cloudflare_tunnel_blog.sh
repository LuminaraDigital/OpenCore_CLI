#!/usr/bin/env bash
# =============================================================================
# Cloudflare Tunnel — Ghost CMS blog on VPS
# =============================================================================
# Exposes Ghost (default :2368) at blog.luminaradigital.io
#
# Separate from agent tunnel (deploy/cloudflare_tunnel.sh → agent.luminaradigital.io).
# Ghost webhooks must hit OpenCore backend — use deploy/cloudflare_tunnel_webhooks.sh
# or set LUMINARA_WEBHOOK_PUBLIC_BASE to your API hostname.
#
# Prerequisites:
#   - Ghost running: ghost start (see docs/GHOST_CMS_PUBLISHING.md)
#   - cloudflared tunnel login (once)
#
# Usage (as root on VPS):
#   sudo bash deploy/cloudflare_tunnel_blog.sh
# =============================================================================

set -euo pipefail

TUNNEL_NAME="${TUNNEL_NAME:-luminara-blog}"
HOSTNAME="${TUNNEL_HOSTNAME:-blog.luminaradigital.io}"
LOCAL_SERVICE="${LOCAL_SERVICE:-http://127.0.0.1:2368}"
CLOUDFLARED_CONFIG="${CLOUDFLARED_CONFIG:-/root/.cloudflared/config-blog.yml}"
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
  if command -v cloudflared >/dev/null 2>&1; then
    ok "cloudflared already installed"
    return 0
  fi
  log "Installing cloudflared..."
  local arch deb
  arch="$(uname -m)"
  case "$arch" in
    x86_64|amd64) deb="cloudflared-linux-amd64.deb" ;;
    aarch64|arm64) deb="cloudflared-linux-arm64.deb" ;;
    *) die "Unsupported architecture: $arch" ;;
  esac
  curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/${deb}" -o "/tmp/${deb}"
  dpkg -i "/tmp/${deb}" || apt-get install -f -y -qq
  rm -f "/tmp/${deb}"
  ok "cloudflared installed"
}

ensure_login() {
  if [[ -f "${CRED_DIR}/cert.pem" ]]; then
    ok "Cloudflare login certificate present"
    return 0
  fi
  warn "Run once: cloudflared tunnel login"
  read -r -p "Press Enter after login completes, or Ctrl+C to abort... " _
}

create_tunnel() {
  mkdir -p "${CRED_DIR}"
  if cloudflared tunnel list 2>/dev/null | grep -q "${TUNNEL_NAME}"; then
    ok "Tunnel '${TUNNEL_NAME}' already exists"
    return 0
  fi
  log "Creating tunnel '${TUNNEL_NAME}'..."
  cloudflared tunnel create "${TUNNEL_NAME}"
  ok "Tunnel created"
}

write_config() {
  local tunnel_id cred_file
  tunnel_id="$(cloudflared tunnel list 2>/dev/null | awk -v n="$TUNNEL_NAME" '$0 ~ n {print $1; exit}')"
  [[ -n "${tunnel_id}" ]] || die "Could not resolve tunnel ID for ${TUNNEL_NAME}"
  cred_file="${CRED_DIR}/${tunnel_id}.json"
  [[ -f "${cred_file}" ]] || die "Missing credentials: ${cred_file}"

  log "Writing ${CLOUDFLARED_CONFIG}..."
  cat >"${CLOUDFLARED_CONFIG}" <<EOF
# Luminara Ghost CMS — Cloudflare Tunnel (${TUNNEL_NAME})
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
  log "Routing DNS ${HOSTNAME} → tunnel ${TUNNEL_NAME}..."
  if cloudflared tunnel route dns "${TUNNEL_NAME}" "${HOSTNAME}" 2>/dev/null; then
    ok "DNS route registered"
  else
    warn "Add CNAME: ${HOSTNAME} → ${TUNNEL_NAME}.cfargotunnel.com (proxied)"
  fi
}

install_systemd_service() {
  log "Installing cloudflared@blog systemd unit..."
  cat >/etc/systemd/system/cloudflared-blog.service <<EOF
[Unit]
Description=Cloudflare Tunnel (Ghost blog)
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
ExecStart=/usr/bin/cloudflared --config ${CLOUDFLARED_CONFIG} tunnel run
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable cloudflared-blog
  systemctl restart cloudflared-blog
  ok "cloudflared-blog service enabled"
}

print_summary() {
  echo ""
  echo -e "${GREEN}Ghost blog tunnel ready${NC}"
  echo ""
  echo "  Public URL:   https://${HOSTNAME}"
  echo "  Ghost local:  ${LOCAL_SERVICE}"
  echo "  Config:       ${CLOUDFLARED_CONFIG}"
  echo ""
  echo "  Status: systemctl status cloudflared-blog"
  echo "  Logs:   journalctl -u cloudflared-blog -f"
  echo ""
  warn "Register Ghost webhooks against your OpenCore API base URL, not this hostname:"
  echo "    LUMINARA_WEBHOOK_PUBLIC_BASE=https://hooks.luminaradigital.io"
  echo "    (see deploy/cloudflare_tunnel_webhooks.sh)"
  echo ""
}

main() {
  require_root
  echo "Luminara — Ghost blog Cloudflare Tunnel"
  echo "======================================="
  install_cloudflared
  ensure_login
  create_tunnel
  write_config
  route_dns
  install_systemd_service
  print_summary
}

main "$@"
