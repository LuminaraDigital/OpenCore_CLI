#!/usr/bin/env bash
# =============================================================================
# Luminara Agent — Setup Script
# Built by Luminara Digital · luminaradigital.io
# Engine fork: Hermes Agent by Nous Research (MIT) — see NOTICE
# =============================================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
DIM='\033[2m'
RESET='\033[0m'

print_banner() {
  echo ""
  echo -e "${CYAN}${BOLD}"
  echo "  ██████╗ ██████╗ ███████╗███╗   ██╗ ██████╗ ██████╗ ██████╗ ███████╗"
  echo " ██╔═══██╗██╔══██╗██╔════╝████╗  ██║██╔════╝██╔═══██╗██╔══██╗██╔════╝"
  echo " ██║   ██║██████╔╝█████╗  ██╔██╗ ██║██║     ██║   ██║██████╔╝█████╗  "
  echo " ██║   ██║██╔═══╝ ██╔══╝  ██║╚██╗██║██║     ██║   ██║██╔══██╗██╔══╝  "
  echo " ╚██████╔╝██║     ███████╗██║ ╚████║╚██████╗╚██████╔╝██║  ██║███████╗"
  echo "  ╚═════╝ ╚═╝     ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝"
  echo -e "${RESET}"
  echo -e "  ${BOLD}Luminara Agent${RESET} — AI for agency growth"
  echo -e "  ${DIM}Built by Luminara Digital · luminaradigital.io${RESET}"
  echo ""
}

step()    { echo -e "\n${CYAN}${BOLD}▶ $1${RESET}"; }
ok()      { echo -e "${GREEN}✓ $1${RESET}"; }
warn()    { echo -e "${YELLOW}⚠ $1${RESET}"; }
err()     { echo -e "${RED}✗ $1${RESET}"; }
info()    { echo -e "${DIM}  $1${RESET}"; }

declare -A GROUP_NAMES=(
  [1]="Digital Marketing"
  [2]="E-Commerce (Shopify, Etsy, Stripe)"
  [3]="Web3 & Blockchain (ETH, SOL, TON, XDC, Base, 0G)"
  [4]="TON SDK & Telegram Mini Apps"
  [5]="Telegram Bots & Messaging"
  [6]="Web Development (FastAPI, Playwright)"
  [7]="AI Agents & Orchestration (LangChain, MCP)"
  [8]="Fast Models (Groq, Ollama, OpenRouter)"
  [9]="Data & Databases (Supabase, PostgreSQL)"
)

declare -A GROUP_EXTRAS=(
  [1]="marketing"
  [2]="ecommerce"
  [3]="blockchain"
  [4]="ton"
  [5]="telegram"
  [6]="webdev"
  [7]="ai-agents"
  [8]="models-fast"
  [9]="data"
)

BUNDLE_AGENCY="1 2 6"
BUNDLE_WEB3="3 4 5"
BUNDLE_ALL_EXTRA="opencore-all"

detect_env() {
  if grep -qi microsoft /proc/version 2>/dev/null; then
    echo "wsl2"
  elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "macos"
  elif command -v termux-info &>/dev/null; then
    echo "termux"
  else
    echo "linux"
  fi
}

pip_install() {
  if command -v uv &>/dev/null; then
    uv pip install "$@"
  else
    pip install "$@"
  fi
}

check_prereqs() {
  step "Checking prerequisites"
  local missing=()
  command -v python3 &>/dev/null || missing+=("python3")
  command -v pip3 &>/dev/null || command -v pip &>/dev/null || missing+=("pip")
  command -v git &>/dev/null || missing+=("git")
  if [[ ${#missing[@]} -gt 0 ]]; then
    err "Missing required tools: ${missing[*]}"
    exit 1
  fi
  ok "python3, pip, git — all found"
  local py_version py_major py_minor
  py_version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
  py_major=$(echo "$py_version" | cut -d. -f1)
  py_minor=$(echo "$py_version" | cut -d. -f2)
  if [[ "$py_major" -lt 3 ]] || [[ "$py_major" -eq 3 && "$py_minor" -lt 11 ]]; then
    err "Python 3.11+ required. You have Python $py_version."
    exit 1
  fi
  ok "Python $py_version"
  if ! command -v uv &>/dev/null; then
    warn "uv not found — installing it now (much faster than pip)"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    ok "uv installed"
  else
    ok "uv found"
  fi
}

install_core() {
  step "Installing OpenCore CLI core (Hermes engine)"
  info "Memory, skills, gateway, MCP, cron, Groq/Ollama/Web3 base"
  if [[ -f "./pyproject.toml" ]]; then
    info "Installing from local repo..."
    pip_install -e . --quiet
  else
    info "Installing from GitHub..."
    pip_install "git+https://github.com/LuminaraDigital/OpenCore_CLI.git" --quiet
  fi
  ok "Core installed"
}

show_menu() {
  echo ""
  echo -e "${BOLD}What do you want OpenCore CLI to do?${RESET}"
  echo -e "${DIM}Select multiple options. Press Enter when done.${RESET}"
  echo ""
  echo -e "  ${CYAN}── Capabilities ──────────────────────────────────────${RESET}"
  for i in $(seq 1 9); do
    printf "  ${BOLD}[%d]${RESET} %s\n" "$i" "${GROUP_NAMES[$i]}"
  done
  echo ""
  echo -e "  ${CYAN}── Preset Bundles ────────────────────────────────────${RESET}"
  echo -e "  ${BOLD}[A]${RESET} Agency Pack       — Marketing + E-Commerce + Web Dev"
  echo -e "  ${BOLD}[W]${RESET} Web3 Full Pack     — Blockchain + TON + Telegram"
  echo -e "  ${BOLD}[ALL]${RESET} Everything       — Full OpenCore CLI stack"
  echo -e "  ${BOLD}[S]${RESET} Skip               — Core only (add groups later)"
  echo ""
  echo -e "${DIM}  Enter numbers/letters separated by commas (e.g. 1,3,8 or A or ALL):${RESET}"
  printf "  > "
}

parse_selection() {
  local raw="$1"
  local selected=()
  raw="${raw^^}"
  if [[ "$raw" == *"ALL"* ]]; then
    echo "PRESET:$BUNDLE_ALL_EXTRA"
    return
  fi
  [[ "$raw" == *"A"* ]] && echo "PRESET:agency"
  [[ "$raw" == *"W"* ]] && echo "PRESET:web3-full"
  IFS=',' read -ra parts <<< "$raw"
  for part in "${parts[@]}"; do
    part=$(echo "$part" | tr -d '[:space:]')
    if [[ "$part" =~ ^[1-9]$ ]]; then
      echo "GROUP:$part"
    fi
  done
}

install_extra() {
  local extra="$1"
  local label="${2:-$extra}"
  echo ""
  echo -e "  ${CYAN}Installing: ${BOLD}$label${RESET}"
  if [[ -f "./pyproject.toml" ]]; then
    pip_install -e ".[$extra]" --quiet || warn "Could not install .$extra (check pyproject.toml)"
  else
    pip_install "opencore-cli[$extra]" --quiet || warn "Could not install opencore-cli[$extra]"
  fi
  ok "$label"
}

install_from_selection() {
  local lines=("$@")
  local extras=()
  local presets=()
  for line in "${lines[@]}"; do
    if [[ "$line" == PRESET:* ]]; then
      presets+=("${line#PRESET:}")
    elif [[ "$line" == GROUP:* ]]; then
      local n="${line#GROUP:}"
      extras+=("${GROUP_EXTRAS[$n]}")
    fi
  done
  if [[ ${#presets[@]} -eq 0 && ${#extras[@]} -eq 0 ]]; then
    warn "No groups selected — skipping optional installs"
    info "Add later: pip install opencore-cli[marketing]"
    return
  fi
  step "Installing selected capability groups"
  for preset in "${presets[@]}"; do
    install_extra "$preset" "$preset bundle"
  done
  local seen=""
  for extra in "${extras[@]}"; do
    if [[ " $seen " == *" $extra "* ]]; then
      continue
    fi
    seen="$seen $extra"
    local label="$extra"
    for i in "${!GROUP_EXTRAS[@]}"; do
      if [[ "${GROUP_EXTRAS[$i]}" == "$extra" ]]; then
        label="${GROUP_NAMES[$i]}"
        break
      fi
    done
    install_extra "$extra" "$label"
  done
}

run_setup_wizard() {
  step "Running OpenCore CLI setup wizard"
  if command -v hermes &>/dev/null; then
    hermes setup
  else
    warn "hermes not in PATH — run: export PATH=\"\$HOME/.local/bin:\$PATH\" && hermes setup"
  fi
}

print_summary() {
  echo ""
  echo -e "${GREEN}${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  echo -e "${GREEN}${BOLD}  OpenCore CLI is ready!${RESET}"
  echo -e "${GREEN}${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  echo ""
  echo -e "${BOLD}  Quick start:${RESET}"
  echo -e "  ${CYAN}hermes${RESET}              — Start chatting"
  echo -e "  ${CYAN}hermes setup${RESET}        — Configure model + channels"
  echo -e "  ${CYAN}hermes model${RESET}        — Switch AI model"
  echo -e "  ${CYAN}hermes gateway${RESET}      — Connect Telegram / Discord / WhatsApp"
  echo ""
  echo -e "${BOLD}  Add capability groups later:${RESET}"
  echo -e "  ${CYAN}pip install opencore-cli[marketing]${RESET}"
  echo -e "  ${CYAN}pip install opencore-cli[agency]${RESET}"
  echo -e "  ${CYAN}pip install opencore-cli[opencore-all]${RESET}"
  echo ""
  echo -e "  ${DIM}Issues: https://github.com/LuminaraDigital/OpenCore_CLI/issues${RESET}"
  echo -e "  ${DIM}Built by Luminara Digital · luminaradigital.io${RESET}"
  echo ""
}

main() {
  print_banner
  if [[ "${1:-}" == "--extras" && -n "${2:-}" ]]; then
    check_prereqs
    install_core
    install_extra "$2" "$2"
    print_summary
    exit 0
  fi
  if [[ "${1:-}" == "--core-only" ]]; then
    check_prereqs
    install_core
    run_setup_wizard
    print_summary
    exit 0
  fi
  check_prereqs
  install_core
  show_menu
  read -r user_input
  if [[ "${user_input^^}" == *"S"* ]] || [[ -z "${user_input// }" ]]; then
    warn "Skipping optional groups — core only"
  else
    mapfile -t selection < <(parse_selection "$user_input")
    install_from_selection "${selection[@]}"
  fi
  echo ""
  printf "Run the setup wizard now? ${CYAN}[Y/n]${RESET} > "
  read -r run_wizard
  if [[ "${run_wizard,,}" != "n" ]]; then
    run_setup_wizard
  fi
  print_summary
}

main "$@"
