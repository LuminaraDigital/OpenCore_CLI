# Internal production go-live (agency team) — run on a Windows dev/admin machine.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\internal_go_live.ps1
# Optional: -SkipTests if venv/tests already green on CI
param(
    [switch]$SkipTests,
    [switch]$SkipOllama
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Step($n, $msg) { Write-Host "`n=== [$n] $msg ===" -ForegroundColor Cyan }
function Ok($msg) { Write-Host "OK: $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "WARN: $msg" -ForegroundColor Yellow }

Step 1 "Branding + VPS deploy artifacts"
python scripts\check_branding.py
powershell -ExecutionPolicy Bypass -File scripts\pre_release_vps.ps1
Ok "repo gates"

Step 2 "Luminara home (~/.luminara)"
python scripts\apply_native_cms_env.py
python -c "from agent.employees import ensure_employees_file, EmployeeManager, ensure_employee_memory_dirs; e=ensure_employees_file(); m=EmployeeManager(); ensure_employee_memory_dirs(m.load_employees()); print('employees:', e)"
$hb = Join-Path $env:USERPROFILE ".luminara\HEARTBEAT.md"
if (-not (Test-Path $hb)) {
    Copy-Item (Join-Path $Root "skills\opencore-defaults\HEARTBEAT.md.example") $hb
    Ok "HEARTBEAT.md created"
}
$audit = Join-Path $env:USERPROFILE ".luminara\governance\audit"
New-Item -ItemType Directory -Force -Path $audit | Out-Null
$gj = Join-Path $audit "global.jsonl"
if (-not (Test-Path $gj)) { New-Item -ItemType File -Path $gj | Out-Null }
Ok "governance audit dir"

if (-not $SkipOllama) {
    Step 3 "Ollama sidecar (desktop fresh installs)"
    $ollama = Join-Path $Root "runtime\installers\OllamaSetup.exe"
    if (-not (Test-Path $ollama)) {
        powershell -ExecutionPolicy Bypass -File scripts\package_ollama_sidecar.ps1
    }
    if (Test-Path $ollama) { Ok "OllamaSetup.exe" } else { Warn "Ollama download failed — retry when online" }
}

Step 4 "Desktop pre-release"
powershell -ExecutionPolicy Bypass -File scripts\pre_release_desktop.ps1

if (-not $SkipTests) {
    Step 5 'Python tests - CI-parity subset; full suite: scripts\run_tests.ps1 -q'
    $venvPy = Join-Path $Root ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPy)) {
        Warn "No .venv — run: uv venv .venv --python 3.11 && uv pip install -e `".[dev]`""
    } else {
        & $venvPy -m pytest tests/test_luminara_cms.py tests/test_desktop_diagnostics_redaction.py tests/test_employees.py tests/test_ghost_gate_posts.py -q -o "addopts="
        Ok "core internal tests"
    }
}

Step 6 "Desktop typecheck (already in pre_release)"
Ok "see pre_release_desktop output"

Write-Host ""
Write-Host 'INTERNAL GO-LIVE - manual steps remaining:' -ForegroundColor Yellow
Write-Host '  Git: push to your GitHub repo and confirm CI green'
Write-Host '  Desktop: apps\desktop\scripts\build-production.ps1 (unsigned OK for internal)'
Write-Host '  VPS: deploy/install_vps.sh then verify_vps_production.sh'
Write-Host '  Testers: docs\SUPPORT_INTERNAL.md'
Write-Host ''
Write-Host 'Docs: docs\INTERNAL_PRODUCTION.md' -ForegroundColor Cyan
