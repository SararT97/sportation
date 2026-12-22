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

REM Single-instance check: if Sportation is already running, just open the browser tab and close this window!
".venv\Scripts\python.exe" -m sportation_app --check-only %*
if not errorlevel 1 (
    exit /b 0
)

REM Launch ONE minimized server window in the taskbar (never spawns duplicates)
start "Sportation Match Analyzer Server" /MIN cmd /c ""%~dp0.venv\Scripts\python.exe" -m sportation_app %* || pause"
exit /b 0
