@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    call "%~dp0start_sportation.bat" %*
    exit /b %errorlevel%
)

echo [Sportation] Restarting Match Analyzer server cleanly on http://127.0.0.1:8000 ...
start "Sportation Match Analyzer Server" /MIN cmd /c ""%~dp0.venv\Scripts\python.exe" -m sportation_app --restart %* || pause"
exit /b 0
