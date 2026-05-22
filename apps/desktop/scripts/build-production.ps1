# Full production build: PyInstaller backend + branding + Windows NSIS installer.
# Usage: powershell -ExecutionPolicy Bypass -File scripts/build-production.ps1
$ErrorActionPreference = "Stop"
$desktopRoot = Split-Path $PSScriptRoot -Parent
$repoRoot = Resolve-Path (Join-Path $desktopRoot "..\..")
Set-Location $desktopRoot

Write-Host "[1/4] Building luminara-backend.exe (PyInstaller)…" -ForegroundColor Cyan
Push-Location (Join-Path $repoRoot "apps\backend")
$env:PYTHONPATH = "$repoRoot\apps\backend;$repoRoot"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw "Python not found on PATH"
}
python -m PyInstaller luminara-backend.spec --noconfirm
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }
Pop-Location

$backendExe = Join-Path $repoRoot "apps\backend\dist\luminara-backend.exe"
if (-not (Test-Path $backendExe)) {
  throw "Expected $backendExe after PyInstaller build"
}

Write-Host "[2/4] Syncing branding (logo, favicon, icons)…" -ForegroundColor Cyan
$sidebarSrc = Join-Path $repoRoot "build-resources\installer-sidebar.bmp"
$sidebarDst = Join-Path $desktopRoot "build-resources\installer-sidebar.bmp"
if (Test-Path $sidebarSrc) {
  New-Item -ItemType Directory -Force -Path (Split-Path $sidebarDst) | Out-Null
  Copy-Item -Force $sidebarSrc $sidebarDst
}
node scripts/sync-branding.mjs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[3/4] Building renderer + main + NSIS installer…" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "build-dist.ps1")
exit $LASTEXITCODE
