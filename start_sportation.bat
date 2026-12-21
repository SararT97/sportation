@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [Sportation] First-time setup detected. Running automatic installer...
    powershell -ExecutionPolicy Bypass -File "%~dp0install.ps1"
    if errorlevel 1 (
        echo.
        echo [Sportation] Setup did not complete. Please check the message above.
        pause
        exit /b 1
    )
    if not exist ".venv\Scripts\python.exe" (
        pause
        exit /b 0
    )
)

echo [Sportation] Starting Match Analyzer at http://127.0.0.1:8000 ...
echo [Sportation] Keep this window open while using Sportation. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m sportation_app %*
pause
