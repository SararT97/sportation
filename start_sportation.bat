@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [Sportation] Virtual environment not found. Running install.ps1 first...
    powershell -ExecutionPolicy Bypass -File "%~dp0install.ps1"
    if errorlevel 1 (
        echo [Sportation] Installation failed. Please check Python 3.10+ installation.
        pause
        exit /b 1
    )
)

echo [Sportation] Launching Sportation Match Analyzer on http://127.0.0.1:8000 ...
".venv\Scripts\python.exe" -m sportation_app %*
pause
