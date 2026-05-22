# Build website/static/luminara-download.json from package.json + installer SHA256.
# Usage: powershell -File scripts/generate_download_manifest.ps1 [-InstallerPath path]
param(
    [string]$InstallerPath = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Pkg = Get-Content (Join-Path $Root "apps\desktop\package.json") -Raw | ConvertFrom-Json
$Version = $Pkg.version
$OutDir = Join-Path $Root "website\static"
$OutFile = Join-Path $OutDir "luminara-download.json"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

if (-not $InstallerPath) {
    $search = Join-Path $Root "apps\desktop\dist\installers"
    if (Test-Path $search) {
        $found = Get-ChildItem -Path $search -Recurse -Filter "Luminara*.exe" -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending |
            Select-Object -First 1
        if ($found) { $InstallerPath = $found.FullName }
    }
}

$win = @{
    filename = $null
    url      = "https://github.com/LuminaraDigital/luminara-desktop/releases/download/v$Version/"
    sha256   = $null
    size_bytes = 0
}

if ($InstallerPath -and (Test-Path $InstallerPath)) {
    $hash = Get-FileHash -Path $InstallerPath -Algorithm SHA256
    $item = Get-Item $InstallerPath
    $win.filename = $item.Name
    $win.sha256 = $hash.Hash.ToLowerInvariant()
    $win.size_bytes = $item.Length
    $win.url = $win.url + $item.Name
    Write-Host "Hashed: $InstallerPath"
} else {
    Write-Host "WARN: No installer found - manifest will have null sha256 (build first)" -ForegroundColor Yellow
    $win.filename = "Luminara-Digital-Setup-$Version.exe"
    $win.url = $win.url + $win.filename
}

$manifest = [ordered]@{
    product           = "Luminara Digital"
    version           = $Version
    released_at       = (Get-Date -Format "yyyy-MM-dd")
    publisher         = "Luminara Digital Pty Ltd"
    downloads         = @{ windows = $win }
    release_notes_url = "https://github.com/LuminaraDigital/luminara-desktop/releases/tag/v$Version"
    privacy_url       = "https://github.com/LuminaraDigital/OpenCore_CLI/blob/main/docs/legal/PRIVACY.md"
    terms_url         = "https://github.com/LuminaraDigital/OpenCore_CLI/blob/main/docs/legal/TERMS.md"
}

$manifest | ConvertTo-Json -Depth 5 | Set-Content -Path $OutFile -Encoding utf8
Write-Host "Wrote $OutFile"
