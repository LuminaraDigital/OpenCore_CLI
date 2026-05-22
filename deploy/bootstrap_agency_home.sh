#!/usr/bin/env bash
# Bootstrap Luminara agency home on a VPS (employees, HEARTBEAT, native CMS, audit dir).
# Run after install_vps.sh or anytime:
#   sudo LUMINARA_HOME=/opt/luminara/.luminara bash deploy/bootstrap_agency_home.sh
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
LUMINARA_HOME="${LUMINARA_HOME:-/opt/luminara/.luminara}"
export LUMINARA_HOME
export OPENCORE_HOME="${OPENCORE_HOME:-$LUMINARA_HOME}"
export HERMES_HOME="${HERMES_HOME:-$LUMINARA_HOME}"

VENV="${OPENCORE_VENV:-/opt/opencore/.venv}"
if [[ -f "${VENV}/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "${VENV}/bin/activate"
elif [[ -f "${REPO}/.venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "${REPO}/.venv/bin/activate"
fi

echo "==> Bootstrap agency home: ${LUMINARA_HOME}"
mkdir -p "${LUMINARA_HOME}"/{sessions,logs,cron,skills,memories,agents,desktop,governance/audit}
touch "${LUMINARA_HOME}/governance/audit/global.jsonl"
chmod 700 "${LUMINARA_HOME}/governance" "${LUMINARA_HOME}/governance/audit" 2>/dev/null || true

python - <<'PY'
import os
from agent.employees import EmployeeManager, ensure_employees_file, ensure_employee_memory_dirs

home = os.environ["LUMINARA_HOME"]
path = ensure_employees_file()
mgr = EmployeeManager()
emps = mgr.load_employees()
ensure_employee_memory_dirs(emps)
print(f"employees.yaml: {path}")
print(f"employees loaded: {len(emps)}")
PY

HB="${LUMINARA_HOME}/HEARTBEAT.md"
EXAMPLE="${REPO}/skills/opencore-defaults/HEARTBEAT.md.example"
if [[ ! -f "${HB}" && -f "${EXAMPLE}" ]]; then
  cp "${EXAMPLE}" "${HB}"
  echo "Created HEARTBEAT.md from example"
fi

append_block() {
  local marker="$1"
  local block="$2"
  if [[ -f "${HB}" ]] && ! grep -q "${marker}" "${HB}" 2>/dev/null; then
    printf '\n%s\n' "${block}" >> "${HB}"
    echo "Appended HEARTBEAT block: ${marker}"
  fi
}

append_block "luminara-weekly-intel" '## luminara-weekly-intel
- Schedule: every monday at 7am
- Description: Run weekly marketing intelligence (scripts/luminara_weekly_intel.py). Summarise connector metrics and send to Telegram.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: false'

append_block "ghost-weekly-mrr-report" '## ghost-weekly-mrr-report
- Schedule: every monday at 8am
- Description: Ghost membership MRR weekly report (ghost_monetisation weekly_report). Requires external Ghost + Stripe.
- Notify: telegram:YOUR_CHAT_ID
- Skills: ghost-monetisation
- Enabled: false'

append_block "native-weekly-content" '## native-weekly-content
- Schedule: every monday at 9am
- Description: Draft one SEO article in native CMS (LUMINARA_CMS_MODE=native). Use ghost_publish after review.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: false'

cd "${REPO}"
python scripts/apply_native_cms_env.py

echo ""
echo "Next: edit ${LUMINARA_HOME}/.env (or ${REPO}/.env), set TELEGRAM_BOT_TOKEN + LLM key,"
echo "      enable HEARTBEAT tasks (YOUR_CHAT_ID, Enabled: true), then: systemctl restart opencore"
