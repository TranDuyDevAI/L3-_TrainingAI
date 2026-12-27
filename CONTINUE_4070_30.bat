@echo off
setlocal
cd /d "%~dp0"
title XRayAI - DenseNet121 - RTX 4070 - up to 30 epochs
if not exist ".venv\Scripts\python.exe" (
    echo Missing .venv. See training\README.md
    pause
    exit /b 1
)
if /I "%~1"=="--check" (
    ".venv\Scripts\python.exe" -u -B training\train_full.py --extend --check
    exit /b
)
echo XRayAI: 77700 train / 8824 validation / up to 30 epochs. Resume from last completed epoch.
echo Keep laptop plugged in and awake. Stop after 4 epochs without improved macro AP.
".venv\Scripts\python.exe" -u -B training\train_full.py --extend --batch 32
set "rc=%errorlevel%"
if "%rc%"=="0" (echo Done. See data\full4070) else (echo Training stopped. Read error above.)
pause
exit /b %rc%
