@echo off
title Watchr AI - Review demo
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
set CLIPS=%USERPROFILE%\watchr-data\mnnit\videos\Dataset
set HOMES=%USERPROFILE%\watchr-data\charades\videos
if not exist %PY% echo Run setup.bat first.& pause & exit /b 1
if not exist "%USERPROFILE%\watchr-data\models\vjepa2-ssv2\model.safetensors" echo Video model not found. Run ai-engine\get_video_model.py& pause & exit /b 1
if not exist "%CLIPS%" echo Dataset not found in %CLIPS%& echo See training\README.md& pause & exit /b 1
start "Watchr backend" /min %PY% backend\app.py
start "Watchr dashboard" /min cmd /c "npm --prefix frontend run dev"
:menu
echo.
echo Dashboard: http://localhost:8080/dashboard/threat-monitor
echo   1  Hiding an item in a bag, found
echo   2  Hiding an item in clothes, found (Review 1 missed this one)
echo   3  Normal shopping, correct
echo   4  Normal shopping, FALSE ALARM
echo   5  Hiding an item, MISSED (walks out of view)
echo   6  Webcam
echo   7  Throwing something, found (home video)
echo   8  Eating, shown as experimental, no alert (home video)
echo   9  Normal shopping, reading a product shown as eating, no alert
echo   0  Quit
set PICK=0
set /p PICK=Choose: 
set CLIP=
if "%PICK%"=="1" set CLIP=%CLIPS%\Shoplifting\Shoplifting (43).mp4
if "%PICK%"=="2" set CLIP=%CLIPS%\Shoplifting\Shoplifting (30).mp4
if "%PICK%"=="3" set CLIP=%CLIPS%\Normal\Normal (15).mp4
if "%PICK%"=="4" set CLIP=%CLIPS%\Normal\Normal (43).mp4
if "%PICK%"=="5" set CLIP=%CLIPS%\Shoplifting\Shoplifting (47).mp4
if "%PICK%"=="6" set CLIP=0
if "%PICK%"=="7" set CLIP=%HOMES%\OT35M.mp4
if "%PICK%"=="8" set CLIP=%HOMES%\Q6290.mp4
if "%PICK%"=="9" set CLIP=%CLIPS%\Normal\Normal (36).mp4
if "%PICK%"=="0" exit /b 0
if defined CLIP if not "%CLIP%"=="0" if not exist "%CLIP%" echo Video not found: %CLIP%& goto menu
if defined CLIP %PY% ai-engine\main.py --source "%CLIP%" --no-fire
goto menu
