# E2E connector verification (backend must be on :8742).
# Path A: existing OAuth tokens in ~/.luminara
# Path B: injects test tokens to validate Connected + sync API (not live Google data).
param(
  [switch]$InjectTestTokens,
  [string]$ProfileId = "default"
)
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8742"
$repo = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path (Join-Path $repo "apps\backend"))) {
  $repo = "C:\Users\lumin\Desktop\OpenCore_CLI"
}

function Wait-Health {
  1..30 | ForEach-Object {
    try {
      $h = Invoke-RestMethod "$base/health" -TimeoutSec 2
      if ($h.status -eq "ok") { return $true }
    } catch {}
    Start-Sleep 1
  }
  return $false
}

if (-not (Wait-Health)) {
  Write-Host "Starting backend..." -ForegroundColor Yellow
  $lh = "$env:USERPROFILE\.luminara"
  $env:LUMINARA_HOME = $lh
  $env:HERMES_HOME = $lh
  Get-Content "$lh\.env" -ErrorAction SilentlyContinue | ForEach-Object {
    $t = $_.Trim()
    if ($t -and -not $t.StartsWith("#") -and $t.Contains("=")) {
      $i = $t.IndexOf("=")
      Set-Item -Path ("env:" + $t.Substring(0, $i).Trim()) -Value $t.Substring($i + 1).Trim()
    }
  }
  $backend = Join-Path $repo "apps\backend"
  $pyCandidates = @(
    (Join-Path $repo "venv\Scripts\python.exe"),
    (Join-Path $repo ".venv\Scripts\python.exe"),
    "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
    "python"
  )
  $py = ($pyCandidates | Where-Object { $_ -eq "python" -or (Test-Path $_) } | Select-Object -First 1)
  $env:PYTHONPATH = "$backend;$repo"
  Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8742" -WorkingDirectory $backend
  if (-not (Wait-Health)) { throw "Backend did not start on $base" }
}

if ($InjectTestTokens) {
  Write-Host "Injecting test OAuth metadata (validates Connected status path)..." -ForegroundColor Cyan
  $pyCandidates = @(
    (Join-Path $repo "venv\Scripts\python.exe"),
    (Join-Path $repo ".venv\Scripts\python.exe"),
    "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
    "python"
  )
  $py = ($pyCandidates | Where-Object { $_ -eq "python" -or (Test-Path $_) } | Select-Object -First 1)
  $env:HERMES_HOME = "$env:USERPROFILE\.luminara"
  $env:LUMINARA_HOME = $env:HERMES_HOME
  & $py -c @"
import os
from services.connectors.credentials import save_credentials
pid = '$ProfileId'
for key, extra in [
    ('ga4', {'property_id': '123456789'}),
    ('gmail', {}),
]:
    save_credentials(pid, key, {
        'refresh_token': 'e2e_test_refresh',
        'access_token': 'e2e_test_access',
        'client_id': os.environ.get('GOOGLE_OAUTH_CLIENT_ID', ''),
        'client_secret': os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET', ''),
        **extra,
    })
print('tokens_saved')
"@
}

Write-Host "`n=== Connector status (before sync) ===" -ForegroundColor Cyan
$before = Invoke-RestMethod "$base/connectors/status?profile_id=$ProfileId"
$before.connectors | Where-Object { $_.connector -in @('ga4','gmail') } | Format-Table connector, auth_status, using_fixture

Write-Host "=== Sync all ===" -ForegroundColor Cyan
$sync = Invoke-RestMethod "$base/connectors/sync" -Method POST -ContentType "application/json" -Body (@{ profile_id = $ProfileId } | ConvertTo-Json)
$sync | ConvertTo-Json -Depth 4

Write-Host "`n=== Connector status (after sync) ===" -ForegroundColor Cyan
$after = Invoke-RestMethod "$base/connectors/status?profile_id=$ProfileId"
$rows = $after.connectors | Where-Object { $_.connector -in @('ga4','gmail') }
$rows | Format-Table connector, auth_status, using_fixture, last_sync
$bad = $rows | Where-Object { $_.auth_status -ne 'connected' }
if ($bad) {
  Write-Host "NOT CONNECTED (complete Google sign-in in app: Connectors -> Connect):" -ForegroundColor Red
  $bad | ForEach-Object { Write-Host "  - $($_.connector): $($_.auth_status)" }
  exit 1
}
Write-Host "GA4 and Gmail show Connected." -ForegroundColor Green
exit 0
