@echo off
rem ============================================================
rem  HAX Flame Animated Cursors - uninstaller
rem  Double-click to remove the "Flame" scheme + cursor files.
rem  Native system cursors are never touched.
rem ============================================================
setlocal
set "PS1=%~dp0install-flame-cursors.ps1"

echo.
echo  HAX Flame animated cursors - uninstaller
echo  This removes only the "Flame" scheme and its user files.
echo  Native system cursors are not affected.
echo.
echo  Press a key to continue, or Ctrl+C to cancel...
pause

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Uninstall
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo  Uninstall complete.
) else (
  echo  Uninstall reported an error (code %RC%).
)
echo.
pause
endlocal
