@echo off
rem ============================================================
rem  HAX Flame Animated Cursors - one-click installer
rem  Double-click to install. No admin rights required.
rem
rem  This .bat avoids the Windows PowerShell "downloaded file"
rem  ExecutionPolicy block that stops a raw .ps1 from running.
rem  It only registers a NEW per-user cursor scheme and never
rem  modifies system cursor files.
rem ============================================================
setlocal
set "ROOT=%~dp0.."
set "PS1=%~dp0install-flame-cursors.ps1"

echo.
echo  HAX Flame animated cursors - installer
echo  Press a key to start, or Ctrl+C to cancel...
pause

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo  Done. The "Flame" scheme is registered for this user.
  echo  If it did not apply, sign out/in or pick it under
  echo  Settings ^> Personalization ^> Mouse.
) else (
  echo  Installer reported an error (code %RC%).
  echo  Check that the .cur files exist in "%ROOT%\out\32".
)
echo.
pause
endlocal
