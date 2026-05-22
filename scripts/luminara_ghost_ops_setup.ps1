# Local Ghost stack setup (Windows) — config copy, HEARTBEAT, MCP, smoke checks.
# Usage: powershell -ExecutionPolicy Bypass -File scripts/luminara_ghost_ops_setup.ps1
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path $PSScriptRoot -Parent
$LuminaraHome = Join-Path $env:USERPROFILE ".luminara"
New-Item -ItemType Directory -Force -Path $LuminaraHome | Out-Null

Write-Host "[1] employees.yaml" -ForegroundColor Cyan
$empDst = Join-Path $LuminaraHome "employees.yaml"
if (-not (Test-Path $empDst)) {
  Copy-Item (Join-Path $RepoRoot "employees.yaml.example") $empDst
  Write-Host "  Copied employees.yaml.example -> $empDst"
} else {
  Write-Host "  Already exists: $empDst"
}

Write-Host "[2] HEARTBEAT.md Ghost blocks" -ForegroundColor Cyan
$hb = Join-Path $LuminaraHome "HEARTBEAT.md"
if (-not (Test-Path $hb)) {
  Copy-Item (Join-Path $RepoRoot "skills\opencore-defaults\HEARTBEAT.md.example") $hb
}
$raw = Get-Content $hb -Raw
if ($raw -notmatch "ghost-weekly-seo-post") {
  @"

## ghost-weekly-seo-post
- Schedule: every monday at 7am
- Description: Research a trending SME pain point in AU/SEA, write a 1200-word SEO article, publish to Ghost with tags seo, agency, australia.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: false

## ghost-case-study-monthly
- Schedule: first tuesday of month at 9am
- Description: Draft and publish a client case study on Ghost. Pull wins from MEMORY.md.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: false

## ghost-newsletter-digest
- Schedule: every thursday at 10am
- Description: Weekly Ghost post digest newsletter for free members.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: false

"@ | Add-Content $hb
}
if ($raw -notmatch "ghost-weekly-mrr-report") {
  @"

## ghost-weekly-mrr-report
- Schedule: every monday at 8am
- Description: Run ghost_monetisation weekly_report for MRR and churn summary.
- Notify: telegram:YOUR_CHAT_ID
- Skills: ghost-monetisation
- Enabled: false

"@ | Add-Content $hb
}
Write-Host "  HEARTBEAT updated (uncomment + set YOUR_CHAT_ID + Enabled: true)"

Write-Host "[3] ghost-cms MCP preset" -ForegroundColor Cyan
$env:HERMES_HOME = $LuminaraHome
$env:LUMINARA_HOME = $LuminaraHome
Push-Location $RepoRoot
python -c "from services.ghost_cms.mcp_setup import ensure_ghost_mcp_server; import json; print(json.dumps(ensure_ghost_mcp_server(), indent=2))"
Pop-Location

Write-Host "[4] Env check" -ForegroundColor Cyan
$envFile = Join-Path $LuminaraHome ".env"
$required = @("GHOST_URL", "GHOST_ADMIN_API_KEY", "TELEGRAM_BOT_TOKEN")
if (Test-Path $envFile) {
  foreach ($k in $required) {
    if (Select-String -Path $envFile -Pattern "^$k=" -Quiet) {
      Write-Host "  OK $k"
    } else {
      Write-Host "  MISSING $k (add to $envFile)" -ForegroundColor Yellow
    }
  }
} else {
  Write-Host "  No $envFile - copy deploy/.env.example keys into $envFile" -ForegroundColor Yellow
}

Write-Host "[5] Backend smoke (if running)" -ForegroundColor Cyan
try {
  $st = Invoke-RestMethod -Uri "http://127.0.0.1:8742/ghost-cms/status" -TimeoutSec 5
  Write-Host "  ghost-cms configured=$($st.configured)"
} catch {
  Write-Host "  Backend not reachable on :8742 (start Luminara desktop or uvicorn)" -ForegroundColor Yellow
}

Write-Host "Done. VPS: run deploy/cloudflare_tunnel_blog.sh + cloudflare_tunnel_webhooks.sh" -ForegroundColor Green
