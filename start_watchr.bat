@echo off
color 0b
title Watchr AI System - Central Launch

echo =======================================================
echo          GREENOPS / WATCHR SYSTEM INITIALIZATION
echo =======================================================
echo.
echo Launching the entire stack. Please do not close this window!
echo.

echo [1/3] Spinning up the Secure Flask Backend API...
start "Watchr Backend API (Port 5050)" cmd /c "cd backend && python app.py"

timeout /t 3 /nobreak >nul

if exist frontend\package.json (
    echo [2/3] Spinning up the Next.js Dashboard Frontend...
    start "Watchr Frontend Dashboard (Port 8080)" cmd /c "cd frontend && npm run dev"
) else (
    echo [2/3] Warning: No frontend folder found in this directory. Skipping GUI.
)

timeout /t 3 /nobreak >nul

echo [3/3] Firing up the Computer Vision AI Edge Engine...
echo.
echo Connecting to the AI model and tracking engines. The system is live!
cd ai-engine
python main.py

pause
