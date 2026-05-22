# Pre-release gates for Luminara Desktop (Windows).
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\pre_release_desktop.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\pre_release_desktop.ps1 -Full
#   $env:TAG='v1.0.0'; powershell ...  # verify tag matches package.json
param(
    [switch]$Full
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$pkg = Get-Content "apps\desktop\package.json" -Raw | ConvertFrom-Json
$version = $pkg.version
Write-Host "==> Luminara Desktop pre-release gates (v$version)"

function Fail($msg) { Write-Error "FAIL: $msg" }
function Warn($msg) { Write-Host "WARN: $msg" -ForegroundColor Yellow }
function Pass($msg) { Write-Host "OK: $msg" -ForegroundColor Green }

python scripts\check_branding.py
Pass "product-surface branding"

if ($env:TAG) {
    $expected = "v$version"
    if ($env:TAG -ne $expected) { Fail "tag $($env:TAG) != package.json $expected" }
    Pass "tag $($env:TAG) matches package.json"
}

$ico = Join-Path $Root "build-resources\icons\icon.ico"
$png = Join-Path $Root "apps\desktop\build\icon.png"
if (-not (Test-Path $png)) { Fail "missing $png - run: python scripts\generate_build_assets.py" }
if (-not (Test-Path $ico)) { Fail "missing $ico" }
$bytes = [byte[]](Get-Content $ico -Encoding Byte -TotalCount 4)
if ($bytes[0] -ne 0 -or $bytes[1] -ne 0 -or $bytes[2] -ne 1 -or $bytes[3] -ne 0) {
    Fail "icon.ico is not a valid ICO (PNG renamed?)"
}
Pass "icon.ico valid"

$ollama = Join-Path $Root "runtime\installers\OllamaSetup.exe"
if (Test-Path $ollama) {
    $mb = [math]::Round((Get-Item $ollama).Length / 1MB, 1)
    Pass "OllamaSetup.exe (${mb} MB)"
} elseif ($Full) {
    & "$Root\scripts\package_ollama_sidecar.ps1"
    Pass "OllamaSetup.exe downloaded"
} else {
    Fail "missing $ollama - run -Full or scripts\package_ollama_sidecar.ps1"
}

python -m pytest tests\test_desktop_diagnostics_redaction.py -q --tb=short -o "addopts="
Pass "diagnostics redaction tests"

Push-Location apps\desktop
npm run typecheck
Pop-Location
Pass "desktop TypeScript"

python scripts\apply_native_cms_env.py
Pass "LUMINARA_CMS_MODE=native in ~/.luminara/.env"

if ($Full) {
    python scripts\generate_build_assets.py
    Pass "build assets"
}

Write-Host ""
Write-Host "Automated gates PASSED. Manual items: docs/RELEASE_CHECKLIST.md" -ForegroundColor Cyan
Write-Host ('  Signing: set CODESIGN_CERT_FILE and CODESIGN_CERT_PASSWORD, then bash scripts/build_all.sh win')
Write-Host ('  Release: tag v{0} + GitHub Actions release-desktop workflow' -f $version)
