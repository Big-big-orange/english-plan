@echo off
rem ============================================================
rem  checkin.bat - mark today's lesson done, commit, push
rem  Usage: double-click, or run from cmd:  checkin.bat
rem         checkin.bat 14     <- force progress back/forward to lesson 14
rem ============================================================
setlocal enableextensions
cd /d "%~dp0"

set "PY=python"
where python >nul 2>&1 || set "PY=py -3"

%PY% --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.10+ and try again.
  pause
  exit /b 1
)

echo [checkin] marking the next lesson as done...
%PY% english-mail-reminder.py --checkin %1
if errorlevel 1 goto fail

set "DAY=?"
for /f "usebackq delims=" %%D in (`%PY% -c "import json;print(json.load(open('progress.json',encoding='utf-8'))['completed_through_day'])"`) do set "DAY=%%D"

echo.
echo [git] committing day %DAY% ...
git add -A
git commit -m "checkin: day %DAY%"
if errorlevel 1 (
  echo [git] nothing to commit - already checked in?
  goto done
)

echo [git] pushing...
git push
if errorlevel 1 (
  echo.
  echo [WARN] push failed. Progress is committed locally but the cloud
  echo        still sees the old progress.json. Re-run:  git push
)

:done
echo.
echo [done] next mail will follow progress.json (day %DAY% done).
pause
endlocal
exit /b 0

:fail
echo.
echo [ERROR] checkin failed, nothing was committed.
pause
endlocal
exit /b 1
