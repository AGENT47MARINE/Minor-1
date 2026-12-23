@echo off
title Watchr AI setup
cd /d "%~dp0"
where uv >nul 2>nul || (echo Install uv first: https://docs.astral.sh/uv/ & pause & exit /b 1)
where npm >nul 2>nul || (echo Install Node.js first: https://nodejs.org & pause & exit /b 1)
if not exist .venv uv venv --python 3.11 .venv || goto failed
where nvidia-smi >nul 2>nul
if errorlevel 1 (
    uv pip install --python .venv\Scripts\python.exe torch torchvision || goto failed
) else (
    echo NVIDIA GPU found. Downloading GPU support, about 3 GB...
    uv pip install --python .venv\Scripts\python.exe torch torchvision --index-url https://download.pytorch.org/whl/cu128 || goto failed
)
uv pip install --python .venv\Scripts\python.exe -r ai-engine\requirements.txt -r backend\requirements.txt pytest || goto failed
call npm --prefix frontend ci || goto failed
echo.
.venv\Scripts\python.exe ai-engine\get_video_model.py || echo Could not download the video model. Hiding detection stays off until you run ai-engine\get_video_model.py
echo Ready. Run start_watchr.bat
pause
exit /b 0
:failed
echo Setup failed. See the message above.
pause
exit /b 1
