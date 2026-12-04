# install-hax-flame-cursors.ps1
# HAX Flame animated cursor pack - installer
#
# Fully independent: uses its OWN folder C:\Windows\Cursors\HAXFlame\
# and its OWN scheme key HKCU\Cursors\Schemes\HAXFlame
# Does NOT touch C:\Windows\Cursors\Flame\ (the original static pack)
# Does NOT modify any system cursor file.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\install-hax-flame-cursors.ps1
#   powershell -ExecutionPolicy Bypass -File .\install-hax-flame-cursors.ps1 -Uninstall

param(
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $PSScriptRoot
$SrcDir  = Join-Path $Root 'out\32'
$Scheme  = 'HAXFlame'
$DestDir = Join-Path $env:SystemDrive "Windows\Cursors\$Scheme"
$RegPath = 'HKCU:\Control Panel\Cursors\Schemes'
$RegKey  = Join-Path $RegPath $Scheme

function Step($msg) { Write-Host "  $msg" -ForegroundColor Cyan }

# ---------------------------------------------------------------------------
if ($Uninstall) {
    Write-Host "Uninstalling $Scheme cursor scheme..." -ForegroundColor Yellow

    if (Test-Path $RegKey) {
        Remove-Item -LiteralPath $RegKey
        Step "Removed HKCU scheme key."
    }
    if (Test-Path $DestDir) {
        Get-ChildItem -LiteralPath $DestDir | Remove-Item
        Remove-Item -LiteralPath $DestDir
        Step "Removed $DestDir."
    }
    # Clean up any per-slot values from previous buggy installs
    $PerSlots = @('Arrow','IBeam','Wait','AppStarting','Crosshair','Hand',
                  'No','NWPen','SizeAll','SizeNESW','SizeNS','SizeNWSE',
                  'SizeWE','UpArrow','Help')
    foreach ($s in $PerSlots) {
        Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name $s -ErrorAction SilentlyContinue
    }
    Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name 'Scheme' -ErrorAction SilentlyContinue
    Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name '(Default)' -ErrorAction SilentlyContinue
    Step "Cleared per-slot values."

    Write-Host "Uninstall complete. Original static Flame and system cursors untouched." -ForegroundColor Green
    return
}

# ---------------------------------------------------------------------------
Write-Host "Installing $Scheme animated cursor pack..." -ForegroundColor Green

$curFiles = Get-ChildItem -Path $SrcDir -Filter *.cur
if (-not $curFiles -or $curFiles.Count -eq 0) {
    throw "No .cur files found under '$SrcDir'. Run 'python gen_frames.py' first."
}
Step "Found $($curFiles.Count) source .cur files."

# Copy to our OWN folder (not C:\Windows\Cursors\Flame)
if (-not (Test-Path $DestDir)) {
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
}
Copy-Item -Path (Join-Path $SrcDir '*.cur') -Destination $DestDir
Step "Copied to $DestDir (independent from original Flame)"

# Register our OWN scheme key
$Files = @('pntr.cur','txt.cur','wrk.cur','alt.cur','crs.cur','hnd.cur',
           'unvl.cur','lnk.cur','dgn2.cur','dgn1.cur','vrt.cur','hrz.cur',
           'mv.cur','bsy.cur','hlp.cur')
$SchemeValue = ($Files | ForEach-Object { Join-Path $DestDir $_ }) -join ','

if (-not (Test-Path $RegPath)) {
    New-Item -Path $RegPath -Force | Out-Null
}
if (Test-Path $RegKey) { Remove-Item -LiteralPath $RegKey }
New-Item -Path $RegKey -Force | Out-Null
Set-ItemProperty -Path $RegKey -Name '(Default)' -Value $SchemeValue -Type String
Step "Registered scheme '$Scheme' at $RegKey"

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "  Settings > Personalization > Mouse > select '$Scheme' > Apply"
Write-Host "  (Or sign out/in.)"
Write-Host "Reversible:  .\install-hax-flame-cursors.ps1 -Uninstall"
