@echo off
chcp 65001 >nul
title ARCHHELP - serverga yuklash
cd /d "%~dp0"
echo.
echo  Kod GitHub'ga yuklanadi, server 2-3 daqiqada o'zi yangilanadi.
echo.
if not exist malumot mkdir malumot
set "LOG=malumot\yuklash.log"
echo BOSHLANDI > "%LOG%"
where git >nul 2>nul || goto xato
git add -A 2>> "%LOG%" || goto xato
git ls-files | findstr /r /i /c:"\.session" /c:"^\.env$" /c:"users\.json$" && goto xato
git diff --cached --quiet && echo O'zgarish yo'q >> "%LOG%"
git -c user.name="ARCHHELP" -c user.email="archhelp@users.noreply.github.com" commit -q -m "ARCHHELP yangilanish" >> "%LOG%" 2>&1
git push origin main >> "%LOG%" 2>&1 || goto xato
echo TAYYOR >> "%LOG%"
echo  TAYYOR.
timeout /t 5 >nul
exit /b 0
:xato
echo XATO >> "%LOG%"
echo  [XATO] Yuklanmadi. Shu oynaning rasmini Claude'ga yuboring.
pause
exit /b 1
