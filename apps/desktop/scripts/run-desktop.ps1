# Launch Luminara Desktop (dev). Use when in-repo npm install hits EBUSY on electron.
$ErrorActionPreference = "Stop"

$nmExternal = "$env:LOCALAPPDATA\luminara-desktop-nm\node_modules"
if (-not (Test-Path "$nmExternal\electron\dist\electron.exe")) {
  Write-Host "Installing dependencies to $nmExternal …"
  $staging = "$env:LOCALAPPDATA\luminara-desktop-nm"
  New-Item -ItemType Directory -Force -Path $staging | Out-Null
  Copy-Item (Join-Path $PSScriptRoot "..\package.json") $staging -Force
  Push-Location $staging
  npm install --legacy-peer-deps
  node node_modules\electron\install.js
  Pop-Location
}

# Prefer local Ollama; override in ~/.luminara/.env or $env:OLLAMA_HOST for a remote host.
$env:OLLAMA_HOST = if ($env:OLLAMA_HOST) { $env:OLLAMA_HOST } else { "http://127.0.0.1:11434" }
$env:LUMINARA_HOME = if ($env:LUMINARA_HOME) { $env:LUMINARA_HOME } else { "$env:USERPROFILE\.luminara" }
$env:LUMINARA_NODE_MODULES = $nmExternal

Set-Location (Resolve-Path (Join-Path $PSScriptRoot ".."))
Write-Host "Starting Luminara Desktop (Vite + Electron)…"
npm run dev
