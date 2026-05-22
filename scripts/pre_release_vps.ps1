# Repo-side VPS/Telegram deploy gates (Windows dev machine).
# Usage: powershell -ExecutionPolicy Bypass -File scripts\pre_release_vps.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "==> VPS / Telegram pre-release gates"

$required = @(
    "deploy\DEPLOYMENT.md",
    "deploy\install_vps.sh",
    "deploy\opencore.service",
    "deploy\.env.example",
    "deploy\cloudflare_tunnel.sh",
    "deploy\bootstrap_agency_home.sh",
    "deploy\verify_vps_production.sh"
)
foreach ($f in $required) {
    if (-not (Test-Path $f)) { throw "missing $f" }
}
Write-Host "OK: deploy package files" -ForegroundColor Green

$envEx = Get-Content "deploy\.env.example" -Raw
foreach ($pat in @("LUMINARA_HOME=/opt/luminara/.luminara", "LUMINARA_CMS_MODE=native", "REDIS_URL=", "TELEGRAM_BOT_TOKEN")) {
    if ($envEx -notmatch [regex]::Escape($pat)) { throw ".env.example missing $pat" }
}
Write-Host "OK: deploy/.env.example" -ForegroundColor Green

$unit = Get-Content "deploy\opencore.service" -Raw
foreach ($pat in @("LUMINARA_HOME=/opt/luminara/.luminara", "Restart=always", "Requires=redis-server.service")) {
    if ($unit -notmatch [regex]::Escape($pat)) { throw "opencore.service missing $pat" }
}
Write-Host "OK: opencore.service" -ForegroundColor Green

$install = Get-Content "deploy\install_vps.sh" -Raw
if ($install -notmatch "bootstrap_agency_home" -or $install -notmatch "/opt/luminara/.luminara") {
    throw "install_vps.sh missing bootstrap or LUMINARA_HOME"
}
Write-Host "OK: install_vps.sh" -ForegroundColor Green

python scripts\check_branding.py
python -m pytest tests\test_employees.py -q -o "addopts="
Write-Host ""
Write-Host "VPS artifact gates PASSED." -ForegroundColor Cyan
Write-Host "On VPS: sudo bash deploy/verify_vps_production.sh after .env is filled"
