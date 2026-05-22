# Production build using external node_modules (avoids EBUSY on in-repo electron).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$nm = if ($env:LUMINARA_NODE_MODULES) { $env:LUMINARA_NODE_MODULES } else { Join-Path $env:LOCALAPPDATA "luminara-desktop-nm" }
if ($nm -match 'node_modules$') { $nm = Split-Path $nm -Parent }
if (-not (Test-Path "$nm\node_modules\electron\package.json")) {
  Write-Host "External node_modules missing at $nm"
  exit 1
}
Set-Location $root
$env:NODE_PATH = Join-Path $nm "node_modules"
Write-Host "[build] Using node_modules: $nm"

node (Join-Path $nm "node_modules\vite\bin\vite.js") build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$tsc = Join-Path $nm "node_modules\typescript\bin\tsc"
node $tsc -p tsconfig.main.json
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$electronPath = (Join-Path $nm "node_modules\electron").Replace('\', '/')
$preloadTs = Join-Path $root "tsconfig.preload.dist.json"
$extendsPath = (Join-Path $root "tsconfig.preload.json").Replace('\', '/')
@"
{
  "extends": "$extendsPath",
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "electron": ["$electronPath"]
    }
  },
  "include": ["src/preload/**/*.ts", "src/shared/types.ts"]
}
"@ | Set-Content -Path $preloadTs -Encoding UTF8
node $tsc -p $preloadTs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

node scripts/ensure-preload-cjs.mjs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$outDir = "dist\installers-build-{0}" -f (Get-Date -Format "yyyyMMdd-HHmmss")
$eb = Join-Path $nm "node_modules\electron-builder\cli.js"
node $eb --win "-c.directories.output=$outDir"
if ($LASTEXITCODE -eq 0) {
  Write-Host "[build] OK -> $root\$outDir" -ForegroundColor Green
}
exit $LASTEXITCODE
