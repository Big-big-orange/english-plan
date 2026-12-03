@echo off
rem ============================================================
rem  checkin.bat  --  English plan check-in
rem
rem  Double click          : check in the next lesson automatically
rem                          (reads/writes checkin.ini, no typing)
rem  checkin.bat 14        : force "completed through lesson 14"
rem
rem  Edit checkin.ini if you need to catch up or fix the number.
rem ============================================================
setlocal enableextensions
cd /d "%~dp0"
title English checkin

set "PY=python"
where python >nul 2>&1 || set "PY=py -3"
%PY% --version >nul 2>&1
if errorlevel 1 goto nopy

if not "%~1"=="" (
  set "TARGET=%~1"
  set "MODE=reset"
  for /f "delims=" %%D in ('%PY% checkin_ini.py anchor') do set "ANCHOR=%%D"
  if not defined ANCHOR set "ANCHOR=?"
  goto run
)

for /f "tokens=1,2,3" %%A in ('%PY% checkin_ini.py read') do (
  set "TARGET=%%A"
  set "MODE=%%B"
  set "ANCHOR=%%C"
)
if not defined TARGET goto fail
if not defined MODE set "MODE=plus"
if not defined ANCHOR set "ANCHOR=?"

:run
echo ============================================================
echo   English checkin
echo ------------------------------------------------------------
if /i "%MODE%"=="plus" (
  echo   recorded progress : through day %ANCHOR%
  echo   this run          : check in day %TARGET%  [auto +1]
) else (
  echo   recorded progress : through day %ANCHOR%
  echo   checkin.ini says  : through day %TARGET%
  echo   this run          : re-baseline to day %TARGET%
)
echo   file to edit      : checkin.ini  ^(DAY^=...^)
echo ============================================================
echo.

%PY% english-mail-reminder.py --checkin %TARGET%
if errorlevel 1 goto fail

%PY% checkin_ini.py write %TARGET% >nul
echo [ini] checkin.ini updated: DAY=%TARGET%
echo.

git add -A
git commit -m "checkin: day %TARGET%" >nul
if errorlevel 1 (
  echo [git] nothing changed - already at day %TARGET%
  goto done
)
echo [git] commit ok, pushing...
git push
if errorlevel 1 (
  echo.
  echo [WARN] push failed. The progress is committed locally, but the
  echo        cloud still reads the old progress.json. Run: git push
)

:done
echo.
set /a NEXT=%TARGET%+1
if %NEXT% gtr 364 set /a NEXT=364
echo [done] next mail follows lesson %NEXT%.
echo        To catch up or fix: edit checkin.ini, save, double click again.
pause
endlocal
exit /b 0

:nopy
echo [ERROR] Python not found. Install Python 3.10+ first.
pause
endlocal
exit /b 1

:fail
echo.
echo [ERROR] check-in failed, nothing was committed.
pause
endlocal
exit /b 1
