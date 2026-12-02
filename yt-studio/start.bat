@echo off
chcp 65001 >nul
cd /d %~dp0
title YT STUDIO
where python >nul 2>nul || (echo [!] Python не найден. Установи Python 3.12 с python.org и отметь "Add python.exe to PATH". & pause & exit /b)
python -c "import fastapi, uvicorn, skia, kokoro_onnx, scipy, soundfile, anthropic, googleapiclient, google_auth_oauthlib, qrcode, tzdata" 2>nul || (echo Ставлю библиотеки, это один раз... & python -m pip install -r requirements.txt)
if not exist "..\shorts\tts\voices.npz" (echo Скачиваю голос для озвучки ~330 МБ, один раз... & python ..\shorts\setup_tts.py)
where ffmpeg >nul 2>nul || echo [!] FFmpeg не найден: в PowerShell выполни  winget install Gyan.FFmpeg  и перезапусти.
python run.py %*
pause
