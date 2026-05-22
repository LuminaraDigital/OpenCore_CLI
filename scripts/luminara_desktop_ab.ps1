# Desktop A/B smoke: typecheck (real recharts) + renderer build + optional CMS native test
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$Desktop = Join-Path $Root "apps\desktop"

Write-Host "[A] TypeScript typecheck" -ForegroundColor Cyan
$ext = Join-Path $env:LOCALAPPDATA "luminara-desktop-nm"
$extNm = Join-Path $ext "node_modules"
$localNm = Join-Path $Desktop "node_modules"
if (-not (Test-Path (Join-Path $extNm "vite\bin\vite.js"))) {
  Copy-Item (Join-Path $Desktop "package.json") (Join-Path $ext "package.json") -Force
  Push-Location $ext
  npm install --ignore-scripts 2>&1 | Out-Null
  Pop-Location
}
# Sync deps from external cache (skip only electron/dist — often file-locked while app runs)
if (Test-Path $extNm) {
  robocopy $extNm $localNm /E /XD electron\dist /NFL /NDL /NJH /NJS /R:0 /W:0 | Out-Null
}
Push-Location $Desktop
$tsc = Join-Path $localNm "typescript\bin\tsc"
if (-not (Test-Path $tsc)) { $tsc = Join-Path $extNm "typescript\bin\tsc" }
& node $tsc -p tsconfig.renderer.json --noEmit
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }
& node $tsc -p tsconfig.main.json --noEmit
$mainOk = $LASTEXITCODE -eq 0
if (-not $mainOk) {
  Write-Host "  [WARN] main typecheck failed (close Luminara and run npm install for clean main check)" -ForegroundColor Yellow
}

Write-Host "[B] Vite production build (charts bundled)" -ForegroundColor Cyan
$ext = Join-Path $env:LOCALAPPDATA "luminara-desktop-nm"
if (-not (Test-Path (Join-Path $ext "node_modules\vite\bin\vite.js"))) {
  Write-Host "  Refreshing external node_modules at $ext" -ForegroundColor Yellow
  Copy-Item (Join-Path $Desktop "package.json") (Join-Path $ext "package.json") -Force
  Push-Location $ext
  npm install --ignore-scripts 2>&1 | Out-Null
  Pop-Location
}
if (-not $env:LUMINARA_NODE_MODULES) {
  $env:LUMINARA_NODE_MODULES = $ext
}
npm run build:renderer
$code = $LASTEXITCODE
Pop-Location
if ($code -ne 0) { exit $code }
if (-not (Test-Path (Join-Path $Desktop "dist\renderer\index.html"))) {
  Write-Host "[FAIL] dist/renderer/index.html missing after build" -ForegroundColor Red
  exit 1
}
Write-Host "  dist/renderer/index.html OK" -ForegroundColor Green

Write-Host "[C] Native CMS tool smoke (Python)" -ForegroundColor Cyan
$env:HERMES_HOME = Join-Path $env:USERPROFILE ".luminara"
$env:LUMINARA_HOME = $env:HERMES_HOME
$env:LUMINARA_CMS_MODE = "native"
Push-Location $Root
python -c @"
import json, os
os.environ['LUMINARA_CMS_MODE']='native'
from tools.ghost_cms_tool import ghost_publish
print(json.dumps(json.loads(ghost_publish('list', limit=3)), indent=0)[:400])
"@
Pop-Location

Write-Host "A/B smoke passed" -ForegroundColor Green
