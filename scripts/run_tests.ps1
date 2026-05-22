# Windows helper — run the same pytest policy as CI (requires Git Bash or WSL).
# Usage:
#   powershell -File scripts/run_tests.ps1
#   powershell -File scripts/run_tests.ps1 tests/test_employees.py
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Sh = Join-Path $Root "scripts\run_tests.sh"

if (-not (Test-Path $Sh)) { throw "Missing $Sh" }

$bash = $null
foreach ($c in @(
    "${env:ProgramFiles}\Git\bin\bash.exe",
    "${env:ProgramFiles(x86)}\Git\bin\bash.exe",
    "C:\Program Files\Git\usr\bin\bash.exe"
)) {
    if (Test-Path $c) { $bash = $c; break }
}

if (-not $bash) {
    Write-Host @"
Git Bash not found. Options:
  1. Install Git for Windows and re-run this script
  2. Use WSL: wsl bash scripts/run_tests.sh
  3. CI is canonical — push to main and wait for green .github/workflows/ci.yml

For a small local check only (not CI-parity):
  python -m pytest tests/ -q -o "addopts=" -p no:xdist
"@ -ForegroundColor Yellow
    exit 1
}

$argsLine = if ($args.Count -gt 0) { $args -join ' ' } else { '-q' }
& $bash -lc "cd '$($Root -replace '\\','/')' && bash scripts/run_tests.sh $argsLine"
exit $LASTEXITCODE
