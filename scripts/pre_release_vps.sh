#!/usr/bin/env bash
# Repo-side gates for VPS/Telegram production deploy artifacts (run in CI or before push).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> VPS / Telegram pre-release gates"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "OK: $*"; }

for f in \
  deploy/DEPLOYMENT.md \
  deploy/install_vps.sh \
  deploy/opencore.service \
  deploy/.env.example \
  deploy/cloudflare_tunnel.sh \
  deploy/bootstrap_agency_home.sh \
  deploy/verify_vps_production.sh; do
  [[ -f "$f" ]] || fail "missing $f"
done
pass "deploy package files"

grep -q 'LUMINARA_HOME=/opt/luminara/.luminara' deploy/.env.example || fail ".env.example LUMINARA_HOME"
grep -q 'LUMINARA_CMS_MODE=native' deploy/.env.example || fail ".env.example native CMS"
grep -q 'REDIS_URL=' deploy/.env.example || fail ".env.example REDIS_URL"
grep -q 'TELEGRAM_BOT_TOKEN' deploy/.env.example || fail ".env.example TELEGRAM_BOT_TOKEN"
pass "deploy/.env.example template"

grep -q 'LUMINARA_HOME=/opt/luminara/.luminara' deploy/opencore.service || fail "opencore.service LUMINARA_HOME"
grep -q 'Restart=always' deploy/opencore.service || fail "opencore.service restart policy"
grep -q 'Requires=redis-server.service' deploy/opencore.service || fail "opencore.service redis dependency"
pass "opencore.service unit"

grep -q 'bootstrap_agency_home' deploy/install_vps.sh || fail "install_vps.sh should call bootstrap"
grep -q '/opt/luminara/.luminara' deploy/install_vps.sh || fail "install_vps.sh LUMINARA_HOME paths"
pass "install_vps.sh wiring"

python scripts/check_branding.py
pass "branding check"

if [[ -f .venv/bin/activate ]]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi
python -m pytest tests/test_employees.py -q --tb=short -o "addopts=" 2>/dev/null || \
  python -m pytest tests/test_employees.py -q --tb=short -o "addopts=" -p no:xdist
pass "employees tests"

bash -n deploy/install_vps.sh
bash -n deploy/bootstrap_agency_home.sh
bash -n deploy/verify_vps_production.sh
bash -n deploy/cloudflare_tunnel.sh
pass "bash syntax"

echo ""
echo "VPS artifact gates PASSED."
echo "On the VPS after install:"
echo "  1. nano /opt/opencore/OpenCore_CLI/.env  # TELEGRAM_BOT_TOKEN + LLM key"
echo "  2. sudo bash deploy/verify_vps_production.sh"
echo "  3. Optional: sudo bash deploy/cloudflare_tunnel.sh"
echo "See deploy/DEPLOYMENT.md for full checklist."
