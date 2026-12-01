@echo off
chcp 65001 >nul
cd /d %~dp0..
echo Скачиваю обновления...
git pull
cd yt-studio
echo Запускаю YT Studio...
call start.bat
