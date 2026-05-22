# In-house hardening smoke - run after install or before internal rollout.
# Usage: powershell -ExecutionPolicy Bypass -File scripts/luminara_hardening_check.ps1
$ErrorActionPreference = "Continue"
$fail = 0
$warn = 0

function Pass($msg) { Write-Host "[OK] $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "[WARN] $msg" -ForegroundColor Yellow; $script:warn++ }
function Fail($msg) { Write-Host "[FAIL] $msg" -ForegroundColor Red; $script:fail++ }

$LuminaraHome = Join-Path $env:USERPROFILE ".luminara"
Write-Host "Luminara hardening check - $LuminaraHome"
Write-Host ""

if (-not (Test-Path $LuminaraHome)) { Fail "Luminara home missing" } else { Pass "Home directory exists" }

$envFile = Join-Path $LuminaraHome ".env"
$need = @("TELEGRAM_BOT_TOKEN")
foreach ($k in $need) {
  if ((Test-Path $envFile) -and (Select-String -Path $envFile -Pattern "^$k=" -Quiet)) { Pass "env $k" }
  else { Warn "env $k missing" }
}

try {
  $h = Invoke-RestMethod -Uri "http://127.0.0.1:8742/health" -TimeoutSec 5
  Pass ("Backend /health ollama=" + $h.ollama + " qdrant=" + $h.qdrant)
} catch {
  Fail "Backend not on :8742 - start desktop app or uvicorn"
}

try {
  $f = Invoke-RestMethod -Uri "http://127.0.0.1:8742/health/full" -TimeoutSec 8
  if ($f.qdrant.reachable) {
    Pass ("Qdrant reachable collections=" + $f.qdrant.collections.Count)
  } else {
    Warn ("Qdrant unreachable: " + $f.qdrant.error)
  }
  $g = Invoke-RestMethod -Uri "http://127.0.0.1:8742/ghost-cms/status" -TimeoutSec 5
  if ($g.configured) { Pass "Ghost CMS configured" } else { Warn "Ghost CMS not configured" }
} catch {
  Warn "Full health or ghost-cms status failed"
}

$distRoot = Join-Path $PSScriptRoot "..\apps\desktop\dist"
$installer = Get-ChildItem -Path $distRoot -Recurse -Filter "Luminara Setup *.exe" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($installer) { Pass ("Installer: " + $installer.Name) } else { Warn "No NSIS installer (npm run dist:win)" }

Write-Host ""
if ($fail -gt 0) {
  Write-Host ("Summary: " + $fail + " failed, " + $warn + " warnings") -ForegroundColor Red
  exit 1
}
if ($warn -gt 0) {
  Write-Host ("Summary: 0 failed, " + $warn + " warnings") -ForegroundColor Yellow
  exit 0
}
Write-Host "Summary: all checks passed" -ForegroundColor Green
exit 0
