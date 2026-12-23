@echo off
title Watchr AI - Review 1 demo
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
set CLIPS=%USERPROFILE%\watchr-data\mnnit\videos\Dataset
if not exist %PY% echo Run setup.bat first.& pause & exit /b 1
if not exist "%CLIPS%" echo Dataset not found in %CLIPS%& echo See training\README.md& pause & exit /b 1
start "Watchr backend" /min %PY% backend\app.py
start "Watchr dashboard" /min cmd /c "npm --prefix frontend run dev"
:menu
echo.
echo Dashboard: http://localhost:8080/dashboard/threat-monitor
echo   1  Hiding an item, found
echo   2  Normal shopping, correct
echo   3  Normal shopping, FALSE ALARM
echo   4  Hiding an item, MISSED
echo   5  Webcam
echo   0  Quit
set PICK=0
set /p PICK=Choose: 
set CLIP=
if "%PICK%"=="1" set CLIP=%CLIPS%\Shoplifting\Shoplifting (43).mp4
if "%PICK%"=="2" set CLIP=%CLIPS%\Normal\Normal (15).mp4
if "%PICK%"=="3" set CLIP=%CLIPS%\Normal\Normal (23).mp4
if "%PICK%"=="4" set CLIP=%CLIPS%\Shoplifting\Shoplifting (42).mp4
if "%PICK%"=="5" set CLIP=0
if "%PICK%"=="0" exit /b 0
if defined CLIP %PY% ai-engine\main.py --source "%CLIP%" --no-fire
goto menu
