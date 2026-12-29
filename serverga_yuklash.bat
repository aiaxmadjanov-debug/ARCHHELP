@echo off
chcp 65001 >nul
title ARCHHELP - serverga yuklash
cd /d "%~dp0"
echo.
echo  Kod GitHub'ga yuklanadi. Eski tarix (ichida maxfiy .session fayllari bor) o'chirilib,
echo  o'rniga toza versiya qo'yiladi. Eski kod kompyuterda _eski va _zaxira papkalarida qoladi.
echo.
if not exist malumot mkdir malumot
set "LOG=malumot\yuklash.log"
echo BOSHLANDI > "%LOG%"
where git >nul 2>nul || (echo [XATO] Git o'rnatilmagan: https://git-scm.com & pause & exit /b 1)
git branch -D toza >nul 2>nul
git symbolic-ref HEAD refs/heads/toza || goto xato
git read-tree --empty 2>> "%LOG%" || goto xato
git add -A 2>> "%LOG%" || goto xato
git ls-files | findstr /r /i /c:"\.session" /c:"^\.env$" /c:"users\.json$" && (echo [XATO] Maxfiy fayl topildi, yuklanmadi. & goto xato)
git -c user.name="ARCHHELP" -c user.email="archhelp@users.noreply.github.com" commit -q -m "ARCHHELP yangi versiya" || goto xato
git branch -M main || goto xato
git push -f origin main >> "%LOG%" 2>&1 || goto xato
echo TAYYOR >> "%LOG%"
echo.
echo  TAYYOR. Kod GitHub'da. Endi Render sahifasi ochiladi.
timeout /t 8 >nul
exit /b 0
:xato
echo XATO >> "%LOG%"
echo.
echo  [XATO] Yuklanmadi. Shu oynaning rasmini Claude'ga yuboring.
pause
exit /b 1
