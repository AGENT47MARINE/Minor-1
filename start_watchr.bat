@echo off
title Watchr AI
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
if not exist %PY% (
    echo Run setup.bat first.
    pause
    exit /b 1
)
start "Watchr backend" %PY% backend\app.py
start "Watchr dashboard" cmd /c "npm --prefix frontend run dev"
echo Dashboard: http://localhost:8080
echo.
rem Extra options are passed on, for example:  start_watchr.bat --source shop.mp4 --loop
%PY% ai-engine\main.py %*
pause
