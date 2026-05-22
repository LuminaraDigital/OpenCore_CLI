# Luminara production smoke + A/B checks (run with backend on 127.0.0.1:8742)
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8742"
$failures = @()

function Assert-Ok($name, $cond, $detail = "") {
  if ($cond) { Write-Host "[PASS] $name" -ForegroundColor Green }
  else {
    Write-Host "[FAIL] $name $detail" -ForegroundColor Red
    $script:failures += $name
  }
}

Write-Host "`n=== Luminara prod smoke ===" -ForegroundColor Cyan

# Health
try {
  $h = Invoke-RestMethod "$base/health" -TimeoutSec 5
  Assert-Ok "health.status" ($h.status -eq "ok")
  Assert-Ok "health.version" ([bool]$h.version)
} catch {
  Assert-Ok "health.reachable" $false $_.Exception.Message
}

# Google OAuth configured (path A)
try {
  $go = Invoke-RestMethod "$base/setup/google-oauth-status" -TimeoutSec 5
  $configured = [bool]$go.configured
  Assert-Ok "oauth.configured_flag_present" ($null -ne $go.configured)
  if ($configured) {
    $c = Invoke-RestMethod "$base/connectors/ga4/connect" -Method POST -ContentType "application/json" -Body '{"profile_id":"default"}' -TimeoutSec 10
    Assert-Ok "oauth.no_placeholder_client" ($c.auth_url -notmatch "CONFIGURE_GOOGLE")
  }
} catch {
  Assert-Ok "oauth.status_endpoint" $false $_.Exception.Message
}

# Connector OAuth initiate (path A — must return localhost)
try {
  $c = Invoke-RestMethod "$base/connectors/ga4/connect" -Method POST -ContentType "application/json" -Body '{"profile_id":"default"}' -TimeoutSec 10
  Assert-Ok "connectors.ga4.auth_url" ([bool]$c.auth_url)
  Assert-Ok "connectors.ga4.redirect_localhost" ($c.redirect_uri -eq "http://localhost")
  Assert-Ok "connectors.ga4.real_client_in_url" ($c.auth_url -match "googleusercontent\.com")
} catch {
  Assert-Ok "connectors.ga4.connect" $false $_.Exception.Message
}

# Connector status list
try {
  $st = Invoke-RestMethod "$base/connectors/status?profile_id=default" -TimeoutSec 5
  Assert-Ok "connectors.status_list" ($st.connectors.Count -ge 4)
  $names = $st.connectors | ForEach-Object { $_.connector }
  Assert-Ok "connectors.includes_gmail" ($names -contains "gmail")
} catch {
  Assert-Ok "connectors.status" $false $_.Exception.Message
}

# Path B: invalid callback rejected
try {
  Invoke-RestMethod "$base/connectors/oauth/callback?connector=ga4&code=fake&state=bad" -Method POST -TimeoutSec 5 | Out-Null
  Assert-Ok "oauth.callback_rejects_bad_state" $false "expected 400"
} catch {
  $code = $_.Exception.Response.StatusCode.value__
  Assert-Ok "oauth.callback_rejects_bad_state" ($code -eq 400)
}

# Setup bootstrap idempotent
try {
  $b = Invoke-RestMethod "$base/setup/bootstrap" -Method POST -ContentType "application/json" -Body '{"force":false}' -TimeoutSec 30
  Assert-Ok "setup.bootstrap" ($b.success -eq $true)
} catch {
  Assert-Ok "setup.bootstrap" $false $_.Exception.Message
}

Write-Host "`n=== Summary ===" -ForegroundColor Cyan
if ($failures.Count -eq 0) {
  Write-Host "All checks passed." -ForegroundColor Green
  exit 0
}
Write-Host "Failed: $($failures -join ', ')" -ForegroundColor Red
exit 1
