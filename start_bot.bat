@echo off
chcp 65001 >nul
title ARCHHELP bot
cd /d "%~dp0"
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
:qayta
"%PY%" main.py
echo.
echo Bot to'xtadi. 10 soniyadan keyin qayta ishga tushadi. Butunlay yopish uchun shu oynani yoping.
timeout /t 10 >nul
goto qayta
