#!/usr/bin/env bash
# Run ON the VPS after secrets are configured (read-only checks).
#   sudo bash /opt/opencore/OpenCore_CLI/deploy/verify_vps_production.sh
set -euo pipefail

REPO="${OPENCORE_REPO:-/opt/opencore/OpenCore_CLI}"
ENV_FILE="${ENV_FILE:-${REPO}/.env}"
LUMINARA_HOME="${LUMINARA_HOME:-/opt/luminara/.luminara}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'
fail=0

ok() { echo -e "${GREEN}OK${NC} $*"; }
warn() { echo -e "${YELLOW}WARN${NC} $*"; }
bad() { echo -e "${RED}FAIL${NC} $*"; fail=1; }

echo "==> VPS production verification"
echo "    repo=${REPO}"
echo "    home=${LUMINARA_HOME}"
echo "    env=${ENV_FILE}"

# --- systemd ---
if systemctl is-active --quiet opencore 2>/dev/null; then
  ok "opencore.service active"
else
  bad "opencore.service not active (systemctl status opencore)"
fi

if systemctl is-active --quiet redis-server 2>/dev/null; then
  ok "redis-server active"
else
  bad "redis-server not active"
fi

if command -v redis-cli >/dev/null 2>&1; then
  if redis-cli ping 2>/dev/null | grep -q PONG; then
    ok "redis-cli PONG"
  else
    bad "redis-cli ping failed"
  fi
fi

# --- home paths ---
for d in sessions logs governance/audit; do
  if [[ -d "${LUMINARA_HOME}/${d}" ]]; then
    ok "home/${d}"
  else
    bad "missing ${LUMINARA_HOME}/${d}"
  fi
done

if [[ -f "${LUMINARA_HOME}/employees.yaml" ]]; then
  ok "employees.yaml"
else
  bad "missing ${LUMINARA_HOME}/employees.yaml (run deploy/bootstrap_agency_home.sh)"
fi

if [[ -f "${LUMINARA_HOME}/HEARTBEAT.md" ]]; then
  ok "HEARTBEAT.md"
else
  warn "HEARTBEAT.md missing (optional but recommended)"
fi

# --- .env ---
if [[ ! -f "${ENV_FILE}" ]]; then
  bad "missing ${ENV_FILE}"
else
  ok ".env present"
  perms="$(stat -c '%a' "${ENV_FILE}" 2>/dev/null || stat -f '%OLp' "${ENV_FILE}" 2>/dev/null || echo '?')"
  if [[ "${perms}" == "600" ]]; then
    ok ".env mode 600"
  else
    warn ".env permissions ${perms} (recommend chmod 600)"
  fi
fi

_env_get() {
  grep -E "^${1}=" "${ENV_FILE}" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r' || true
}

if [[ -f "${ENV_FILE}" ]]; then
  tok="$(_env_get TELEGRAM_BOT_TOKEN)"
  if [[ -n "${tok}" && "${tok}" != *"YOUR"* ]]; then
    ok "TELEGRAM_BOT_TOKEN set"
  else
    bad "TELEGRAM_BOT_TOKEN missing in ${ENV_FILE}"
  fi

  has_llm=0
  for k in GROQ_API_KEY OPENROUTER_API_KEY ANTHROPIC_API_KEY OPENAI_API_KEY; do
    v="$(_env_get "${k}")"
    if [[ -n "${v}" ]]; then has_llm=1; break; fi
  done
  if [[ "${has_llm}" -eq 1 ]]; then
    ok "at least one LLM API key"
  else
    bad "no LLM API key in ${ENV_FILE}"
  fi

  redis_url="$(_env_get REDIS_URL)"
  if [[ -n "${redis_url}" ]]; then
    ok "REDIS_URL=${redis_url}"
  else
    warn "REDIS_URL unset (default redis://127.0.0.1:6379/0 may still work via systemd)"
  fi

  lh="$(_env_get LUMINARA_HOME)"
  oh="$(_env_get OPENCORE_HOME)"
  if [[ -n "${lh}" ]]; then
    ok "LUMINARA_HOME=${lh}"
    if [[ "${lh}" != "${LUMINARA_HOME}" ]]; then
      warn "LUMINARA_HOME in .env (${lh}) != verify default (${LUMINARA_HOME})"
    fi
  else
    warn "LUMINARA_HOME not in .env (service Environment= may apply)"
  fi
  if [[ -n "${oh}" && "${oh}" != "${lh}" && -n "${lh}" ]]; then
    warn "OPENCORE_HOME (${oh}) differs from LUMINARA_HOME (${lh}) — prefer one path"
  fi

  cms="$(_env_get LUMINARA_CMS_MODE)"
  ghost_url="$(_env_get GHOST_URL)"
  if [[ "${cms}" == "native" || -z "${ghost_url}" ]]; then
    ok "CMS strategy: native (LUMINARA_CMS_MODE=${cms:-unset})"
  elif [[ -n "${ghost_url}" ]]; then
    ok "CMS strategy: external Ghost (${ghost_url})"
  fi

  qurl="$(_env_get QDRANT_URL)"
  qkey="$(_env_get QDRANT_API_KEY)"
  if [[ -n "${qurl}" ]]; then
    if [[ -n "${qkey}" ]]; then
      ok "Qdrant configured (URL set, key present)"
    else
      warn "QDRANT_URL set but QDRANT_API_KEY empty (local Qdrant only)"
    fi
  else
    warn "Qdrant not configured (optional)"
  fi

  if grep -qE '^(QDRANT_API_KEY|SUPABASE_SERVICE_KEY|TELEGRAM_BOT_TOKEN|GROQ_API_KEY)=[^#\n]{8,}' "${ENV_FILE}" 2>/dev/null; then
    if grep -qE 'sk-[a-zA-Z0-9]{20,}' "${ENV_FILE}" 2>/dev/null; then
      warn "possible raw secret in .env — ensure file is never committed"
    fi
  fi
fi

# --- logs ---
if [[ -d "${LUMINARA_HOME}/logs" ]]; then
  ok "logs directory ${LUMINARA_HOME}/logs"
  if ls "${LUMINARA_HOME}/logs/"*.log >/dev/null 2>&1; then
    ok "log files present"
  else
    warn "no *.log yet under ${LUMINARA_HOME}/logs (gateway may journal only until configured)"
  fi
fi

# --- optional tunnel ---
if systemctl is-active --quiet cloudflared 2>/dev/null; then
  ok "cloudflared active (agent/hooks tunnel)"
else
  warn "cloudflared not running (optional for Telegram polling)"
fi

echo ""
if [[ "${fail}" -eq 0 ]]; then
  echo -e "${GREEN}VPS production checks passed.${NC}"
  echo "Manual: Telegram /start, approval flow, cold email x5, weekly intel with staging data."
  exit 0
fi
echo -e "${RED}VPS production checks failed.${NC} Fix items above, then: systemctl restart opencore"
exit 1
