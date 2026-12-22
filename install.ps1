<#
.SYNOPSIS
    One-click automatic installer for Sportation Match Analyzer on Windows.
    Auto-detects NVIDIA GPUs for CUDA PyTorch and downloads official YOLO models.
.EXAMPLE
    .\install.ps1                  # Full automatic install (GPU/CPU PyTorch + CV + ML + UI + Models)
    .\install.ps1 -LightMode       # Fast CPU-only install (ML + UI + Sample Demo, skips CV/PyTorch)
    .\install.ps1 -DesktopWindow   # Also installs pywebview for native desktop window mode
    .\install.ps1 -SkipModels      # Skip automatic download of official YOLO weights
#>
param(
    [switch]$LightMode,
    [switch]$DesktopWindow,
    [switch]$SkipModels
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "   Sportation Match Analyzer - Automatic Installer  " -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Locate Python 3.10+ (auto-install via winget if missing)
function Find-Python {
    foreach ($candidate in @("python", "py")) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) {
            try {
                $ver = if ($candidate -eq "py") { & py -3 --version 2>&1 } else { & python --version 2>&1 }
                if ($ver -match "Python 3\.(1[0-9]|[2-9][0-9])") {
                    return $candidate
                }
            } catch {}
        }
    }
    return $null
}

$PyCmd = Find-Python
if (-not $PyCmd) {
    Write-Host "Python 3.10+ was not found on this PC." -ForegroundColor Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Host "Installing Python 3.11 automatically via winget..." -ForegroundColor Yellow
        winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
        Write-Host ""
        Write-Host "Python 3.11 installed! Please CLOSE this window and double-click 'start_sportation.bat' again." -ForegroundColor Green
        exit 0
    } else {
        Write-Error "Please install Python 3.11 from https://www.python.org/downloads/ (check 'Add Python to PATH') and run start_sportation.bat again."
        exit 1
    }
}

Write-Host "[1/5] Python ready ($PyCmd)." -ForegroundColor Green

# 2. Create virtual environment
$VenvDir = Join-Path $RepoRoot ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "[2/5] Creating isolated virtual environment (.venv)..." -ForegroundColor Yellow
    if ($PyCmd -eq "py") { & py -3 -m venv $VenvDir } else { & python -m venv $VenvDir }
} else {
    Write-Host "[2/5] Using existing virtual environment (.venv)." -ForegroundColor Green
}

$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

& $VenvPy -m pip install --upgrade pip --quiet

$Constraints = Join-Path $RepoRoot "constraints.txt"

# 3. Install ML + Match Analyzer UI
Write-Host "[3/5] Installing ML Analytics & Match Analyzer UI..." -ForegroundColor Yellow
& $VenvPip install -c $Constraints -e "$RepoRoot\ml" -e "$RepoRoot\app"

# 4. Install CV + GPU-aware PyTorch
if (-not $LightMode) {
    $HasNvidia = $false
    if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
        try {
            $gpuName = (& nvidia-smi --query-gpu=name --format=csv,noheader 2>$null | Select-Object -First 1)
            if ($gpuName) {
                $HasNvidia = $true
                Write-Host "[4/5] NVIDIA GPU detected: $gpuName" -ForegroundColor Green
                Write-Host "      Installing CUDA-accelerated PyTorch (cu124)..." -ForegroundColor Yellow
                & $VenvPip install "torch>=2.3.0,<3.0.0" "torchvision>=0.18.0,<1.0.0" --index-url https://download.pytorch.org/whl/cu124
            }
        } catch {}
    }

    if (-not $HasNvidia) {
        Write-Host "[4/5] No NVIDIA GPU detected; installing standard CPU PyTorch..." -ForegroundColor Yellow
    }

    Write-Host "      Installing Computer Vision engine (sportation-cv)..." -ForegroundColor Yellow
    & $VenvPip install -c $Constraints -e "$RepoRoot\cv"
} else {
    Write-Host "[4/5] LightMode enabled: skipping CV & PyTorch (CSV & Demo modes ready)." -ForegroundColor Yellow
}

if ($DesktopWindow) {
    Write-Host "      Installing pywebview for native desktop window mode..." -ForegroundColor Yellow
    & $VenvPip install pywebview
}

# 5. Prepare .env and download official YOLO weights if missing
$EnvFile = Join-Path $RepoRoot ".env"
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $RepoRoot ".env.example") $EnvFile
}

$ModelsDir = Join-Path $RepoRoot "cv\models"
$PlayerModel = Join-Path $ModelsDir "player_detection.pt"
if ((-not $LightMode) -and (-not $SkipModels) -and (-not (Test-Path $PlayerModel))) {
    Write-Host "[5/5] Downloading official YOLO model weights (~165 MB, one-time)..." -ForegroundColor Yellow
    try {
        & $VenvPy -m sportation_cv download-models --models-dir $ModelsDir
    } catch {
        Write-Host "Warning: Automatic model download failed ($($_.Exception.Message)). You can retry later in the UI under 'Models & System'." -ForegroundColor Yellow
    }
} else {
    Write-Host "[5/5] Models and environment ready." -ForegroundColor Green
}

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host "  Sportation is ready! Launching via start_sportation.bat" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green
Write-Host ""
