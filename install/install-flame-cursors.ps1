# install-flame-cursors.ps1
# Matches the original Flame .inf install mechanism exactly:
#   1. Copy .cur files to C:\Windows\Cursors\Flame\  (system cursor dir)
#   2. Register ONE HKCU scheme key: Cursors\Schemes\Flame (comma-list)
#   3. No per-slot values, no Explorer kill, no system file modification.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\install-flame-cursors.ps1
#   powershell -ExecutionPolicy Bypass -File .\install-flame-cursors.ps1 -Uninstall

param(
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'
$Root     = Split-Path -Parent $PSScriptRoot
$SrcDir   = Join-Path $Root 'out\32'
$Scheme   = 'Flame'
$DestDir  = Join-Path $env:SystemDrive "Windows\Cursors\$Scheme"
$RegPath  = 'HKCU:\Control Panel\Cursors\Schemes'
$RegKey   = Join-Path $RegPath $Scheme

function Step($msg) { Write-Host "  $msg" -ForegroundColor Cyan }

# ---------------------------------------------------------------------------
if ($Uninstall) {
    Write-Host "Uninstalling $Scheme cursor scheme..." -ForegroundColor Yellow

    if (Test-Path $RegKey) {
        Remove-Item -LiteralPath $RegKey -ErrorAction SilentlyContinue
        Step "Removed HKCU scheme key."
    }

    if (Test-Path $DestDir) {
        Get-ChildItem -LiteralPath $DestDir | Remove-Item
        Remove-Item -LiteralPath $DestDir
        Step "Removed $DestDir."
    }

    # If the user had set the per-slot values from a previous (buggy) install,
    # clean those up too.
    $PerSlots = @('Arrow','IBeam','Wait','AppStarting','Crosshair','Hand',
                  'No','NWPen','SizeAll','SizeNESW','SizeNS','SizeNWSE',
                  'SizeWE','UpArrow','Help')
    foreach ($s in $PerSlots) {
        Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name $s -ErrorAction SilentlyContinue
    }
    Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name 'Scheme' -ErrorAction SilentlyContinue
    Remove-ItemProperty 'HKCU:\Control Panel\Cursors' -Name '(Default)' -ErrorAction SilentlyContinue
    Step "Cleared per-slot cursor values (back to system defaults)."

    Write-Host "Uninstall complete. Native system cursors restored." -ForegroundColor Green
    return
}

# ---------------------------------------------------------------------------
Write-Host "Installing $Scheme animated cursor pack..." -ForegroundColor Green

# 1. Sanity-check source files
$curFiles = Get-ChildItem -Path $SrcDir -Filter *.cur
if (-not $curFiles -or $curFiles.Count -eq 0) {
    throw "No .cur files found under '$SrcDir'. Run 'python gen_frames.py' first."
}
Step "Found $($curFiles.Count) source .cur files in $SrcDir"

# 2. Copy to C:\Windows\Cursors\Flame\  (matches the original .inf)
if (-not (Test-Path $DestDir)) {
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
}
Copy-Item -Path (Join-Path $SrcDir '*.cur') -Destination $DestDir -Force
Step "Copied cursors to $DestDir"

# 3. Register the HKCU scheme (exactly what the .inf does).
#    The comma-list uses the %10% macro (= C:\Windows) + \Cursors\Flame\ + filename.
$Files = @('pntr.cur','txt.cur','wrk.cur','alt.cur','crs.cur','hnd.cur',
           'unvl.cur','lnk.cur','dgn2.cur','dgn1.cur','vrt.cur','hrz.cur',
           'mv.cur','bsy.cur','hlp.cur')
$SchemeValue = ($Files | ForEach-Object { "C:\Windows\Cursors\$Scheme\$_" }) -join ','

if (-not (Test-Path $RegPath)) {
    New-Item -Path $RegPath -Force | Out-Null
}
if (Test-Path $RegKey) { Remove-Item -LiteralPath $RegKey }
New-Item -Path $RegKey -Force | Out-Null
Set-ItemProperty -Path $RegKey -Name '(Default)' -Value $SchemeValue -Type String
Step "Registered scheme '$Scheme' at $RegKey"

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "  1. Open  Settings > Personalization > Mouse"
Write-Host "  2. Select 'Flame' under 方案 / Scheme"
Write-Host "  3. Click  Apply / 应用"
Write-Host "  (Or: sign out and back in.)"
Write-Host ""
Write-Host "Reversible:  .\install-flame-cursors.ps1 -Uninstall"
Write-Host "System cursor files were not modified." -ForegroundColor DarkGray
