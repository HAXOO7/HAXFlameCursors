@echo off
rem HAX Flame animated cursors - one-click installer
setlocal
set "PS1=%~dp0install-hax-flame-cursors.ps1"
echo.
echo  HAX Flame animated cursors - installer
echo  Fully independent: uses C:\Windows\Cursors\HAXFlame\
echo  Does NOT touch the original static Flame pack.
echo.
echo  Press a key to start...
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%"
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (
  echo  Done. Select "HAXFlame" in Settings ^> Mouse ^> Scheme.
) else (
  echo  Error (code %RC%). Check that pkg\HAXFlame\ has .ani files.
)
echo.
pause
endlocal
