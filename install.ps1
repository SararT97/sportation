<#
.SYNOPSIS
    One-step installer for Sportation Match Analyzer on Windows.
.EXAMPLE
    .\install.ps1                  # Installs ML + Match Analyzer UI + CV
    .\install.ps1 -LightMode       # Fast install without heavy PyTorch/CV weights (CSV & Demo ready)
    .\install.ps1 -DesktopWindow   # Also installs pywebview for native desktop window mode
#>
param(
    [switch]$LightMode,
    [switch]$DesktopWindow
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

Write-Host "=== Sportation Installer (Windows) ===" -ForegroundColor Cyan

# 1. Locate Python 3.10+
$PyCmd = $null
foreach ($candidate in @("python", "py")) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        $PyCmd = $candidate
        break
    }
}
if (-not $PyCmd) {
    Write-Error "Python 3.10+ not found. Please install Python from https://www.python.org/downloads/ and check 'Add Python to PATH'."
    exit 1
}

# 2. Create virtual environment
$VenvDir = Join-Path $RepoRoot ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating virtual environment at .venv..." -ForegroundColor Yellow
    if ($PyCmd -eq "py") { & py -3 -m venv $VenvDir } else { & python -m venv $VenvDir }
}

$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

Write-Host "Upgrading pip..." -ForegroundColor Yellow
& $VenvPy -m pip install --upgrade pip

# 3. Install Sportation packages
Write-Host "Installing sportation-ml and sportation-app..." -ForegroundColor Yellow
& $VenvPip install -e "$RepoRoot\ml" -e "$RepoRoot\app"

if (-not $LightMode) {
    Write-Host "Installing sportation-cv (YOLO, Supervision, CLIP, PyTorch)..." -ForegroundColor Yellow
    & $VenvPip install -e "$RepoRoot\cv"
}

if ($DesktopWindow) {
    Write-Host "Installing pywebview for native desktop window mode..." -ForegroundColor Yellow
    & $VenvPip install pywebview
}

# 4. Prepare local .env if missing
$EnvFile = Join-Path $RepoRoot ".env"
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $RepoRoot ".env.example") $EnvFile
    Write-Host "Created local .env from .env.example." -ForegroundColor Green
}

Write-Host ""
Write-Host "Installation complete!" -ForegroundColor Green
Write-Host "Double-click 'start_sportation.bat' or run: .\.venv\Scripts\sportation-app" -ForegroundColor Cyan
