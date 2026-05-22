# =============================================================================
# OpenCore CLI — Windows Setup Script (PowerShell)
# Built by Luminara Digital · luminaradigital.io
# Forked from Hermes Agent by Nous Research (MIT)
# Run: irm https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/setup.ps1 | iex
# =============================================================================

$ErrorActionPreference = "Stop"

function Write-Banner {
    Write-Host ""
    Write-Host "  ██████╗ ██████╗ ███████╗███╗   ██╗ ██████╗ ██████╗ ██████╗ ███████╗" -ForegroundColor Cyan
    Write-Host " ██╔═══██╗██╔══██╗██╔════╝████╗  ██║██╔════╝██╔═══██╗██╔══██╗██╔════╝" -ForegroundColor Cyan
    Write-Host " ██║   ██║██████╔╝█████╗  ██╔██╗ ██║██║     ██║   ██║██████╔╝█████╗  " -ForegroundColor Cyan
    Write-Host " ██║   ██║██╔═══╝ ██╔══╝  ██║╚██╗██║██║     ██║   ██║██╔══██╗██╔══╝  " -ForegroundColor Cyan
    Write-Host " ╚██████╔╝██║     ███████╗██║ ╚████║╚██████╗╚██████╔╝██║  ██║███████╗" -ForegroundColor Cyan
    Write-Host "  ╚═════╝ ╚═╝     ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  OpenCore CLI" -ForegroundColor White -NoNewline
    Write-Host " — The self-improving AI agent" -ForegroundColor Gray
    Write-Host "  Built by Luminara Digital · luminaradigital.io" -ForegroundColor DarkGray
    Write-Host "  Powered by Hermes Agent (Nous Research, MIT)" -ForegroundColor DarkGray
    Write-Host ""
}

function Write-Step   { param($msg) Write-Host "`n▶ $msg" -ForegroundColor Cyan }
function Write-Ok     { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Write-Warn   { param($msg) Write-Host "⚠ $msg" -ForegroundColor Yellow }
function Write-Err    { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Write-Info   { param($msg) Write-Host "  $msg" -ForegroundColor DarkGray }

$GroupNames = @{
    1 = "Digital Marketing (Google Ads, Meta, SEO/AEO)"
    2 = "E-Commerce (Shopify, Etsy, Stripe)"
    3 = "Web3 & Blockchain (ETH, SOL, TON, XDC, Base, 0G)"
    4 = "TON SDK & Telegram Mini Apps"
    5 = "Telegram Bots & Messaging"
    6 = "Web Development (FastAPI, Playwright)"
    7 = "AI Agents & Orchestration (LangChain, MCP)"
    8 = "Fast Models (Groq, Ollama, OpenRouter)"
    9 = "Data & Databases (Supabase, PostgreSQL)"
}

$GroupExtras = @{
    1 = "marketing"
    2 = "ecommerce"
    3 = "blockchain"
    4 = "ton"
    5 = "telegram"
    6 = "webdev"
    7 = "ai-agents"
    8 = "models-fast"
    9 = "data"
}

$BundleAgency = @(1, 2, 6)
$BundleWeb3   = @(3, 4, 5)

function Invoke-PipInstall {
    param([string[]]$Args, [bool]$useUv)
    if ($useUv) { uv pip install @Args } else { pip install @Args }
}

function Check-Prereqs {
    Write-Step "Checking prerequisites"
    try {
        $pyVer = python --version 2>&1
        if ($pyVer -match "Python (\d+)\.(\d+)") {
            $major = [int]$Matches[1]
            $minor = [int]$Matches[2]
            if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 11)) {
                Write-Err "Python 3.11+ required. Found: $pyVer"
                exit 1
            }
            Write-Ok "Python $major.$minor"
        }
    } catch {
        Write-Err "Python not found. Download: https://www.python.org/downloads/"
        exit 1
    }
    try { git --version | Out-Null; Write-Ok "Git found" } catch {
        Write-Err "Git not found. Download: https://git-scm.com/download/win"
        exit 1
    }
    $useUv = $false
    try {
        uv --version | Out-Null
        Write-Ok "uv found"
        $useUv = $true
    } catch {
        Write-Warn "uv not found — installing"
        try {
            irm https://astral.sh/uv/install.ps1 | iex
            $env:PATH += ";$env:USERPROFILE\.cargo\bin"
            Write-Ok "uv installed"
            $useUv = $true
        } catch {
            Write-Warn "Using pip instead of uv"
        }
    }
    return $useUv
}

function Install-Extra {
    param($extra, $label, $useUv)
    Write-Host ""
    Write-Host "  Installing: $label" -ForegroundColor Cyan
    $localPy = Join-Path $PSScriptRoot "pyproject.toml"
    try {
        if (Test-Path $localPy) {
            Invoke-PipInstall -Args @("-e", ".[$extra]", "--quiet") -useUv $useUv
        } else {
            Invoke-PipInstall -Args @("opencore-cli[$extra]", "--quiet") -useUv $useUv
        }
        Write-Ok $label
    } catch {
        Write-Warn "Could not install [$extra] — try: pip install opencore-cli[$extra]"
    }
}

function Install-Core {
    param($useUv)
    Write-Step "Installing OpenCore CLI core (Hermes engine)"
    Write-Info "Memory · skills · gateway · MCP · Groq/Ollama/Web3 base"
    $localPy = Join-Path $PSScriptRoot "pyproject.toml"
    try {
        if (Test-Path $localPy) {
            Invoke-PipInstall -Args @("-e", ".", "--quiet") -useUv $useUv
        } else {
            Invoke-PipInstall -Args @("git+https://github.com/LuminaraDigital/OpenCore_CLI.git", "--quiet") -useUv $useUv
        }
        Write-Ok "Core installed"
    } catch {
        Write-Err "Core install failed: $_"
        exit 1
    }
}

function Show-Menu {
    Write-Host ""
    Write-Host "What do you want OpenCore CLI to do?" -ForegroundColor White
    Write-Host ""
    Write-Host "  ── Capabilities ──────────────────────────────────────" -ForegroundColor Cyan
    foreach ($i in 1..9) { Write-Host "  [$i] $($GroupNames[$i])" }
    Write-Host ""
    Write-Host "  ── Preset Bundles ────────────────────────────────────" -ForegroundColor Cyan
    Write-Host "  [A]   Agency Pack    — Marketing + E-Commerce + Web Dev"
    Write-Host "  [W]   Web3 Full Pack — Blockchain + TON + Telegram"
    Write-Host "  [ALL] Everything     — Full OpenCore CLI stack"
    Write-Host "  [S]   Skip           — Core only"
    Write-Host ""
    Write-Host "  e.g.  1,3,8   or   A   or   ALL" -ForegroundColor DarkGray
    Write-Host -NoNewline "  > "
}

function Install-FromSelection {
    param($raw, $useUv)
    $raw = $raw.ToUpper().Trim()
    if ($raw -eq "S" -or $raw -eq "") {
        Write-Warn "No groups selected — core only"
        return
    }
    Write-Step "Installing selected capability groups"
    if ($raw -eq "ALL") {
        Install-Extra -extra "opencore-all" -label "Full OpenCore CLI stack" -useUv $useUv
        return
    }
    if ($raw -match "A") {
        Install-Extra -extra "agency" -label "Agency Pack" -useUv $useUv
    }
    if ($raw -match "W") {
        Install-Extra -extra "web3-full" -label "Web3 Full Pack" -useUv $useUv
    }
    $nums = @()
    foreach ($part in ($raw -split ",")) {
        $part = $part.Trim()
        if ($part -match "^\d$") {
            $n = [int]$part
            if ($n -ge 1 -and $n -le 9) { $nums += $n }
        }
    }
    $nums = $nums | Sort-Object -Unique
    foreach ($n in $nums) {
        $extra = $GroupExtras[$n]
        Install-Extra -extra $extra -label $GroupNames[$n] -useUv $useUv
    }
}

function Print-Summary {
    Write-Host ""
    Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Green
    Write-Host "  OpenCore CLI is ready!" -ForegroundColor Green
    Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Green
    Write-Host ""
    Write-Host "  hermes              — Start chatting" -ForegroundColor Cyan
    Write-Host "  hermes setup        — Configure model + channels" -ForegroundColor Cyan
    Write-Host "  pip install opencore-cli[opencore-all]" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  Issues: https://github.com/LuminaraDigital/OpenCore_CLI/issues" -ForegroundColor DarkGray
    Write-Host "  Built by Luminara Digital · luminaradigital.io" -ForegroundColor DarkGray
    Write-Host ""
}

Write-Banner
$useUv = Check-Prereqs
Install-Core -useUv $useUv
Show-Menu
$userInput = Read-Host
Install-FromSelection -raw $userInput -useUv $useUv
Write-Host ""
$runWizard = Read-Host "Run setup wizard now? [Y/n]"
if ($runWizard.ToLower() -ne "n") {
    try { hermes setup } catch { Write-Warn "Run 'hermes setup' after restarting your terminal" }
}
Print-Summary
