@echo off
setlocal
cd /d "%~dp0"
title XRayAI - DenseNet121 - RTX 4070 - ImageNet 320 ASL + augmentation
if not exist ".venv\Scripts\python.exe" (
    echo Missing .venv. See training\README.md
    pause
    exit /b 1
)
if /I "%~1"=="--check" (
    ".venv\Scripts\python.exe" -u -B training\train_full.py --augment --check
    exit /b
)
echo XRayAI: 77700 train / 8824 validation / ImageNet 320 ASL + augmentation. Resume from last completed epoch.
echo Keep laptop plugged in and awake. First run prepares the local image cache.
".venv\Scripts\python.exe" -u -B training\train_full.py --augment
set "rc=%errorlevel%"
if "%rc%"=="0" (echo Done. See data\augmented320) else (echo Training stopped. Read error above.)
pause
exit /b %rc%
