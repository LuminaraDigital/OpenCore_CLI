# =============================================================================
# migrate_to_opencore.ps1 — Copy Hermes home data to OpenCore home (safe migrate)
#
# Copies $env:USERPROFILE\.hermes → $env:USERPROFILE\.opencore
# (never moves or deletes the source). Safe to run multiple times (idempotent).
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\migrate_to_opencore.ps1
#   .\scripts\migrate_to_opencore.ps1
# =============================================================================

$ErrorActionPreference = 'Stop'

$HermesHome   = Join-Path $env:USERPROFILE '.hermes'
$OpenCoreHome = Join-Path $env:USERPROFILE '.opencore'
$ExportLine   = 'export OPENCORE_HOME="$HOME/.opencore"'

function Write-Info([string]$Message) {
    Write-Host "  $Message" -ForegroundColor DarkGray
}

function Write-Ok([string]$Message) {
    Write-Host "✓ $Message" -ForegroundColor Green
}

function Write-Warn([string]$Message) {
    Write-Host "⚠ $Message" -ForegroundColor Yellow
}

function Add-OpenCoreHomeToRc {
    param([string]$RcPath)

    if (-not (Test-Path -LiteralPath $RcPath)) {
        return
    }

    $lines = Get-Content -LiteralPath $RcPath -ErrorAction SilentlyContinue
    if ($lines | Where-Object { $_ -match 'OPENCORE_HOME\s*=' }) {
        Write-Info "OPENCORE_HOME already set in $(Split-Path -Leaf $RcPath) — skipped"
        return
    }

    $block = @"

# OpenCore CLI — added by scripts/migrate_to_opencore.ps1
$ExportLine
"@

    Add-Content -LiteralPath $RcPath -Value $block -Encoding utf8
    Write-Ok "Appended OPENCORE_HOME to $(Split-Path -Leaf $RcPath)"
}

function Show-QuickStart {
    Write-Host ""
    Write-Host "Quick start" -ForegroundColor Cyan
    Write-Info "Reload your shell (or open a new terminal), then:"
    Write-Host ""
    Write-Host '  $env:OPENCORE_HOME = "$env:USERPROFILE\.opencore"'
    Write-Host '  hermes setup          # or: pip install -e .'
    Write-Host '  hermes                # interactive CLI'
    Write-Host '  hermes --tui          # terminal UI'
    Write-Host '  hermes gateway run    # messaging gateway'
    Write-Host ""
    Write-Info "Your original Hermes data remains at: $HermesHome"
    Write-Info "OpenCore will use: $OpenCoreHome"
    Write-Host ""
}

Write-Host ""
Write-Host "OpenCore migration — Hermes → OpenCore home directory"
Write-Host "======================================================"
Write-Host ""

$hermesExists = Test-Path -LiteralPath $HermesHome -PathType Container
$opencoreExists = Test-Path -LiteralPath $OpenCoreHome

if (-not $hermesExists) {
    Write-Host "No Hermes data found — fresh install"
    Write-Info "Nothing to copy. New installs default to ~/.opencore when OPENCORE_HOME is unset."
    Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.bashrc')
    Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.zshrc')
    Show-QuickStart
    exit 0
}

if ($opencoreExists) {
    Write-Host "Already migrated — nothing to do"
    Write-Info "Found existing: $OpenCoreHome"
    Write-Info "Source preserved: $HermesHome"
    Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.bashrc')
    Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.zshrc')
    Show-QuickStart
    exit 0
}

Write-Host "Copying Hermes data to OpenCore home..."
Write-Info "From: $HermesHome"
Write-Info "To:   $OpenCoreHome"
Write-Host ""

try {
    Copy-Item -LiteralPath $HermesHome -Destination $OpenCoreHome -Recurse -Force
}
catch {
    Write-Error "Copy failed. Your Hermes data at $HermesHome was not modified. $_"
    exit 1
}

Write-Ok "Copied $HermesHome → $OpenCoreHome"
Write-Warn "Original Hermes directory was NOT removed (safe to keep as backup)."

Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.bashrc')
Add-OpenCoreHomeToRc (Join-Path $env:USERPROFILE '.zshrc')

Write-Host ""
Write-Host "Migration complete."
Write-Info "OpenCore CLI will use OPENCORE_HOME when set, or HERMES_HOME for legacy installs."
Show-QuickStart

exit 0
