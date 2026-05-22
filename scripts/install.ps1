# =============================================================================
# OpenCore CLI installer — Windows (PowerShell)
# =============================================================================
# Underlying engine: Hermes Agent (MIT). User-facing branding: OpenCore only.
#
# Usage:
#   irm https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/scripts/install.ps1 | iex
#
# Options:
#   -SkipMigrate   Skip legacy home migration to ~/.opencore
#   -SkipProfile   Skip setting OPENCORE_HOME in the user environment
# =============================================================================

param(
    [switch]$SkipMigrate,
    [switch]$SkipProfile
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
} catch {}

$OpenCoreRepo = "https://github.com/LuminaraDigital/OpenCore_CLI.git"
$OpenCoreRawBase = "https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main"
$OpenCoreHome = if ($env:OPENCORE_HOME) { $env:OPENCORE_HOME } else { Join-Path $env:USERPROFILE ".opencore" }
$PythonMin = "3.11"
$script:UvCmd = $null

function Write-Banner {
    Write-Host ""
    Write-Host "    ___                   ____              " -ForegroundColor Magenta
    Write-Host "   / _ \ _ __   ___ _ __ / ___|___  _ __ ___" -ForegroundColor Magenta
    Write-Host "  | | | | '_ \ / _ \ '_ \| |   / _ \| '__/ _ \" -ForegroundColor Magenta
    Write-Host "  | |_| | |_) |  __/ | | | |__| (_) | | |  __/" -ForegroundColor Magenta
    Write-Host "   \___/| .__/ \___|_| |_|\____\___/|_|  \___|" -ForegroundColor Magenta
    Write-Host "        |_|" -ForegroundColor Magenta
    Write-Host ""
    Write-Host ([char]0x26A1 + " OpenCore CLI - by Luminara Digital") -ForegroundColor Magenta
    Write-Host ""
}

function Write-Info { param([string]$Message) Write-Host "-> $Message" -ForegroundColor Cyan }
function Write-Ok { param([string]$Message) Write-Host "[OK] $Message" -ForegroundColor Green }
function Write-WarnMsg { param([string]$Message) Write-Host "[!] $Message" -ForegroundColor Yellow }
function Write-ErrMsg { param([string]$Message) Write-Host "[X] $Message" -ForegroundColor Red }

function Get-WindowsEnvironment {
    if ($env:WSL_DISTRO_NAME) {
        return @{ Label = "WSL2 (use install.sh in Linux)"; IsNativeWindows = $false }
    }
    return @{ Label = "Windows"; IsNativeWindows = $true }
}

function Resolve-Uv {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        $script:UvCmd = "uv"
        return $true
    }
    foreach ($path in @(
        "$env:USERPROFILE\.local\bin\uv.exe",
        "$env:USERPROFILE\.cargo\bin\uv.exe"
    )) {
        if (Test-Path $path) {
            $script:UvCmd = $path
            return $true
        }
    }
    return $false
}

function Install-UvPackageManager {
    Write-Info "Checking for uv..."
    if (Resolve-Uv) {
        Write-Ok "uv found ($(& $script:UvCmd --version))"
        return $true
    }

    Write-Info "Installing uv..."
    $prevEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        powershell -ExecutionPolicy Bypass -NoProfile -c "irm https://astral.sh/uv/install.ps1 | iex" 2>&1 | Out-Null
        $ErrorActionPreference = $prevEap
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" +
            [Environment]::GetEnvironmentVariable("Path", "Machine")
        if (Resolve-Uv) {
            Write-Ok "uv installed"
            return $true
        }
    } catch {
        if ($prevEap) { $ErrorActionPreference = $prevEap }
    }
    Write-WarnMsg "uv install failed"
    return $false
}

function Test-PythonVersion {
    Write-Info "Checking Python $PythonMin+..."

    if (-not $script:UvCmd) {
        foreach ($py in @("python", "python3")) {
            $cmd = Get-Command $py -ErrorAction SilentlyContinue
            if ($cmd) {
                $ver = & $cmd.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
                if ($ver -and ([version]$ver -ge [version]$PythonMin)) {
                    Write-Ok "Python $(& $cmd.Source --version 2>$null)"
                    return $true
                }
            }
        }
        Write-ErrMsg "Python $PythonMin+ required (install via winget or https://www.python.org/downloads/)"
        return $false
    }

    $prevEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $pythonPath = & $script:UvCmd python find $PythonMin 2>$null
        if ($pythonPath) {
            $ver = & $pythonPath --version 2>$null
            Write-Ok "Python $ver"
            return $true
        }
        Write-Info "Installing Python $PythonMin via uv..."
        & $script:UvCmd python install $PythonMin 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Ok "Python installed"
            return $true
        }
    } catch {
        if ($prevEap) { $ErrorActionPreference = $prevEap }
    } finally {
        if ($prevEap) { $ErrorActionPreference = $prevEap }
    }

    Write-ErrMsg "Python $PythonMin+ is required"
    return $false
}

function Install-OpenCoreUv {
    Write-Info "Installing OpenCore CLI from GitHub (uv tool)..."
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $script:UvCmd tool install --force "git+$OpenCoreRepo" 2>&1 | Out-Null
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prevEap

    $localBin = "$env:USERPROFILE\.local\bin"
    if ($env:Path -notlike "*$localBin*") {
        $env:Path = "$localBin;$env:Path"
    }

    if ($code -eq 0 -and ((Get-Command opencore -ErrorAction SilentlyContinue) -or (Get-Command hermes -ErrorAction SilentlyContinue))) {
        Write-Ok "OpenCore CLI installed to $localBin"
        return $true
    }
    return $false
}

function Install-OpenCorePip {
    Write-Info "Falling back to pip install..."
    $pip = Get-Command pip -ErrorAction SilentlyContinue
    if (-not $pip) {
        $pip = Get-Command pip3 -ErrorAction SilentlyContinue
    }
    if (-not $pip) {
        return $false
    }

    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $pip.Source install --user --upgrade "git+$OpenCoreRepo" 2>&1 | Out-Null
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prevEap

    if ($code -eq 0) {
        $env:Path = "$env:USERPROFILE\AppData\Roaming\Python\Python311\Scripts;$env:USERPROFILE\AppData\Local\Programs\Python\Python311\Scripts;$env:Path"
        Write-Ok "OpenCore CLI installed via pip (--user)"
        return $true
    }
    return $false
}

function Install-OpenCoreCli {
    if ($script:UvCmd) {
        if (Install-OpenCoreUv) { return $true }
        Write-WarnMsg "uv tool install failed - trying pip..."
    } else {
        Write-Info "Installing via pip (uv not available)..."
    }
    if (Install-OpenCorePip) {
        return $true
    }
    Write-ErrMsg "Could not install OpenCore CLI from GitHub."
    Write-Info "Try manually:"
    Write-Info "  uv tool install git+$OpenCoreRepo"
    Write-Info "  # or: pip install --user git+$OpenCoreRepo"
    return $false
}

function Invoke-Migration {
    if ($SkipMigrate) {
        Write-Info "Skipping migration (-SkipMigrate)"
        return
    }

    $legacyHome = Join-Path $env:USERPROFILE ".hermes"
    $migrateLocal = Join-Path $PSScriptRoot "migrate_to_opencore.sh"
    $migrateTemp = Join-Path $env:TEMP "migrate_to_opencore.sh"
    $bash = Get-Command bash -ErrorAction SilentlyContinue

    if ($bash -and (Test-Path $migrateLocal)) {
        Write-Info "Running migration script..."
        & $bash.Source $migrateLocal
        if ($LASTEXITCODE -eq 0) { Write-Ok "Migration complete"; return }
        Write-WarnMsg "Migration script exited with code $LASTEXITCODE - trying inline copy."
    } elseif ($bash) {
        Write-Info "Downloading migration script..."
        try {
            Invoke-WebRequest -Uri "$OpenCoreRawBase/scripts/migrate_to_opencore.sh" -OutFile $migrateTemp -UseBasicParsing
            Write-Info "Running migration script..."
            & $bash.Source $migrateTemp
            if ($LASTEXITCODE -eq 0) { Write-Ok "Migration complete"; return }
            Write-WarnMsg "Migration script failed - trying inline copy."
        } catch {
            Write-WarnMsg "Could not download migration script: $_"
        }
    }

    if (-not (Test-Path $legacyHome)) {
        Write-Info "No legacy home found - fresh install"
        return
    }
    if (Test-Path $OpenCoreHome) {
        Write-Info "OpenCore home already exists at $OpenCoreHome"
        return
    }

    Write-Info "Copying legacy home to $OpenCoreHome (source preserved)..."
    try {
        Copy-Item -Path $legacyHome -Destination $OpenCoreHome -Recurse -Force
        Write-Ok "Migration copy complete"
    } catch {
        Write-WarnMsg "Migration copy failed: $_"
        Write-Info "Re-run from the repo: bash scripts/migrate_to_opencore.sh"
    }
}

function Set-OpenCoreHomeEnv {
    if ($SkipProfile) { return }

    $current = [Environment]::GetEnvironmentVariable("OPENCORE_HOME", "User")
    if ($current -and $current -eq $OpenCoreHome) {
        Write-Info "OPENCORE_HOME already set for user"
    } else {
        [Environment]::SetEnvironmentVariable("OPENCORE_HOME", $OpenCoreHome, "User")
        Write-Ok "Set OPENCORE_HOME=$OpenCoreHome (User)"
    }
    $env:OPENCORE_HOME = $OpenCoreHome

    $localBin = "$env:USERPROFILE\.local\bin"
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -notlike "*$localBin*") {
        [Environment]::SetEnvironmentVariable("Path", "$localBin;$userPath", "User")
        Write-Ok "Added $localBin to user PATH"
    }
}

function Initialize-ConfigDir {
    $dirs = @("sessions", "logs", "cron", "skills", "memories")
    foreach ($d in $dirs) {
        New-Item -ItemType Directory -Force -Path (Join-Path $OpenCoreHome $d) | Out-Null
    }
    $envFile = Join-Path $OpenCoreHome ".env"
    if (-not (Test-Path $envFile)) {
        New-Item -ItemType File -Force -Path $envFile | Out-Null
    }
}

function Write-Success {
    $cmd = if (Get-Command opencore -ErrorAction SilentlyContinue) { "opencore" } else { "hermes" }

    Write-Host ""
    Write-Host "+---------------------------------------------------------+" -ForegroundColor Green
    Write-Host "|     OpenCore CLI installed successfully                 |" -ForegroundColor Green
    Write-Host "+---------------------------------------------------------+" -ForegroundColor Green
    Write-Host ""
    Write-Host "Home:   $OpenCoreHome"
    Write-Host "Config: $OpenCoreHome\config.yaml"
    Write-Host "Keys:   $OpenCoreHome\.env"
    Write-Host ""
    Write-Host "Quick start" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  $cmd setup              # API keys and first-time setup"
    Write-Host "  $cmd                    # interactive chat"
    Write-Host "  $cmd --tui              # terminal UI (use WSL for full PTY)"
    Write-Host "  $cmd employees list     # AI employee org chart"
    Write-Host "  $cmd gateway run        # messaging gateway"
    Write-Host ""
    Write-Host "Restart your terminal for PATH / OPENCORE_HOME changes." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Docs: https://luminaradigital.io"
    Write-Host ""
}

try {
    Write-Banner
    $envInfo = Get-WindowsEnvironment
    Write-Ok "Detected: $($envInfo.Label)"

    if (-not $envInfo.IsNativeWindows) {
        Write-WarnMsg "Run install.sh inside WSL for the best experience on Windows."
    }

    if (-not (Install-UvPackageManager)) {
        Write-WarnMsg "Continuing without uv - pip fallback only."
    }

    if (-not (Test-PythonVersion)) {
        exit 1
    }

    if (-not (Install-OpenCoreCli)) {
        exit 1
    }

    Invoke-Migration
    Set-OpenCoreHomeEnv
    Initialize-ConfigDir
    Write-Success
} catch {
    Write-Host ""
    Write-ErrMsg "Installation failed: $_"
    Write-Host ""
    Write-Info "Download and run locally:"
    Write-Host "  irm $OpenCoreRawBase/scripts/install.ps1 -OutFile install.ps1" -ForegroundColor Yellow
    Write-Host "  .\install.ps1" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}
