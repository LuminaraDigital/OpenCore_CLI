# Download Ollama Windows installer for offline first-run bootstrap.
# Output: runtime/installers/OllamaSetup.exe

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path (Join-Path $Root "apps"))) {
    $Root = Split-Path -Parent $PSScriptRoot
}

$OutDir = Join-Path $Root "runtime\installers"
$OutFile = Join-Path $OutDir "OllamaSetup.exe"

# Official Ollama Windows installer (update URL when pinning a specific release).
$Url = "https://ollama.com/download/OllamaSetup.exe"

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Host "Downloading Ollama installer..."
Write-Host "  $Url"
Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing

if (-not (Test-Path $OutFile)) {
    throw "Download failed - file not found at $OutFile"
}

$sizeMb = [math]::Round((Get-Item $OutFile).Length / 1MB, 1)
Write-Host ('Saved {0} ({1} MB)' -f $OutFile, $sizeMb)
Write-Host "Bundled by electron-builder on Windows builds (extraResources)."
