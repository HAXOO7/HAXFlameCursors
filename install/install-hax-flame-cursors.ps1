# install-hax-flame-cursors.ps1
# HAX Flame animated cursor pack - installer
#
# Fully independent: uses its OWN folder C:\Windows\Cursors\HAXFlame\
# and its OWN scheme key "HKCU:\Control Panel\Cursors\Schemes\HAXFlame"
# (the exact path Windows uses for cursor schemes; matches the platform .inf).
# Does NOT touch C:\Windows\Cursors\Flame\ (the original static pack) and
# does NOT modify any system cursor file.
#
# This just registers a scheme - it never kills explorer, never writes
# per-slot cursor values, and is fully reversible.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\install-hax-flame-cursors.ps1
#   powershell -ExecutionPolicy Bypass -File .\install-hax-flame-cursors.ps1 -Uninstall

param(
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $PSScriptRoot
$Scheme  = 'HAXFlame'
$DestDir = Join-Path $env:SystemDrive "Windows\Cursors\$Scheme"
# The installed files are RIFF/ACON .ani (the platform's native animated format).
$AniDir  = Join-Path $Root 'pkg\HAXFlame'
$RegKey  = 'HKCU:\Control Panel\Cursors\Schemes\HAXFlame'
# Slot order must match the platform's comma-list:
#  Arrow, Help, AppStarting, Wait, Crosshair, IBeam, Hand, No,
#  NWPen(Handwriting), SizeNS, SizeWE, SizeNWSE, SizeNESW, SizeAll,
#  UpArrow, Hand(=lnk)
$SlotFiles = @('Arrow.ani','Help.ani','AppStarting.ani','Wait.ani','cross.ani',
               'IBeam.ani','Handwriting.ani','NO.ani','SizeNS.ani','SizeWE.ani',
               'SizeNWSE.ani','SizeNESW.ani','SizeAll.ani','UpArrow.ani','Hand.ani')

function Step($msg) { Write-Host "  $msg" -ForegroundColor Cyan }

# ---------------------------------------------------------------------------
if ($Uninstall) {
    Write-Host "Uninstalling $Scheme cursor scheme..." -ForegroundColor Yellow

    if (Test-Path $RegKey) {
        Remove-Item -LiteralPath $RegKey -Force
        Step "Removed scheme key '$RegKey'."
    }
    if (Test-Path $DestDir) {
        Get-ChildItem -LiteralPath $DestDir | Remove-Item
        Remove-Item -LiteralPath $DestDir
        Step "Removed $DestDir."
    }
    Write-Host "Uninstall complete. Original static Flame and system cursors untouched." -ForegroundColor Green
    return
}

# ---------------------------------------------------------------------------
Write-Host "Installing $Scheme animated cursor pack..." -ForegroundColor Green

$aniFiles = Get-ChildItem -Path $AniDir -Filter *.ani
if (-not $aniFiles -or $aniFiles.Count -eq 0) {
    throw "No .ani files found under '$AniDir'. Build them with 'python make_ani.py' first."
}
Step "Found $($aniFiles.Count) .ani files."

# Copy to our OWN folder (not C:\Windows\Cursors\Flame)
if (-not (Test-Path $DestDir)) {
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
}
Copy-Item -Path (Join-Path $AniDir '*.ani') -Destination $DestDir
Step "Copied to $DestDir (independent from original Flame)"

# Register our OWN scheme key (same path the platform .inf writes).
$RegPath = Split-Path $RegKey -Parent
if (-not (Test-Path $RegPath)) {
    New-Item -Path $RegPath -Force | Out-Null
}
if (Test-Path $RegKey) { Remove-Item -LiteralPath $RegKey -Force }
New-Item -Path $RegKey -Force | Out-Null
$SchemeValue = ($SlotFiles | ForEach-Object { "$env:SystemDrive\Windows\Cursors\$Scheme\$_" }) -join ','
Set-ItemProperty -Path $RegKey -Name '(Default)' -Value $SchemeValue -Type String
Step "Registered scheme '$Scheme' at $RegKey"

# Refresh the mouse control panel so the new scheme shows up immediately
# (same Runonce mechanism the platform .inf uses - not a process kill).
if (-not (Test-Path 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Runonce\Setup')) {
    New-Item -Path 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Runonce\Setup' -Force | Out-Null
}
Set-ItemProperty -Path 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Runonce\Setup' `
    -Name '' -Value 'rundll32.exe shell32.dll,Control_RunDLL main.cpl,,1' -Type String
Step "Scheduled control-panel refresh (applies at next sign-in)."

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "  Settings > Personalization > Mouse > select '$Scheme' > Apply"
Write-Host "  (Or sign out/in.)"
Write-Host "Reversible:  .\install-hax-flame-cursors.ps1 -Uninstall"
