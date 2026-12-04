@echo off
rem HAX Flame animated cursors - uninstaller
setlocal
set "PS1=%~dp0install-hax-flame-cursors.ps1"
echo.
echo  HAX Flame animated cursors - uninstaller
echo  Removes C:\Windows\Cursors\HAXFlame\ and the HAXFlame scheme key.
echo  Original static Flame and system cursors are NOT touched.
echo.
echo  Press a key to continue...
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Uninstall
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (
  echo  Uninstall complete.
) else (
  echo  Error (code %RC%).
)
echo.
pause
endlocal
