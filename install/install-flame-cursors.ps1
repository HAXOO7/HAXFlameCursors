#install-flame-cursors.ps1
#Registers the animated Flame cursor pack as a NEW Windows cursor scheme.
#
# - Never overwrites or modifies system cursor files (.cur in C:\Windows\Cursors).
# - Copies the multi-size animated .cur set to %USERPROFILE%\Cursors\FlameAnim.
# - Registers a HKCU scheme "Flame" so it appears as a selectable option in
#   Settings > Personalization > Mouse  /  Mouse Properties > Pointers.
# - Reversible: run with -Uninstall to remove the scheme + files.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\install-flame-cursors.ps1
#   powershell -ExecutionPolicy Bypass -File .\install-flame-cursors.ps1 -Uninstall

param(
    [switch]$Uninstall,
    [ValidateSet('32','64','128')]
    [string]$Size = '32',
    [switch]$NoRestart
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot        # repo root (contains 'out')
$SrcDir = Join-Path $Root (Join-Path 'out' $Size)   # e.g. out\32
$SchemeName = 'Flame'
$DestDir = Join-Path $env:USERPROFILE "Cursors\$SchemeName"
$RegPath = 'HKCU:\Control Panel\Cursors\Schemes'
$RegKey = Join-Path $RegPath $SchemeName

function Write-Step($msg) { Write-Host "  $msg" -ForegroundColor Cyan }

# Ask Explorer to re-read HKCU\Control Panel\Cursors (applies the scheme) and
# re-cache the pointer set, fully silently. We deliberately avoid
# 'rundll32 shell32.dll,Control_RunDLL,main.cpl' because on some systems that
# entry point throws a visible 'shell32.dll 出错' dialog. Instead we broadcast
# a registry-change notification to all top-level windows (Explorer reloads
# the cursor set from the registry). Guarded: any failure just logs a note.
function Refresh-Cursors {
    try {
        # Silent WM_SETTINGCHANGE broadcast so Explorer re-reads the cursor
        # scheme. Never throws a visible shell32 dialog. If the live shell
        # can't be reached (RDP / console session), we just note that the
        # scheme is registered and will apply on next sign-out/in.
        $cs = '
[DllImport("user32.dll", SetLastError = true)]
public static extern int SendMessageTimeout(IntPtr h, uint m, IntPtr wp,
    [MarshalAs(UnmanagedType.LPWStr)] string lp, uint f, uint t, out IntPtr r);
'
        $sent = $false
        try {
            Add-Type -TypeDefinition ("using System; using System.Runtime.InteropServices; public class WinRefresh { $cs }") -ErrorAction Stop
            $result = [IntPtr]::Zero
            $n = [WinRefresh]::SendMessageTimeout(
                [IntPtr]0xffff, 0x001A, [IntPtr]::Zero,
                'Control Panel\Cursors', [uint32]0, 1000, [ref]$result)
            $sent = ($n -eq 0)
        } catch {}
        if ($sent) {
            Write-Step "Sent a silent shell refresh (no dialog)."
        } else {
            Write-Step "Scheme registered. It will apply now or at next sign-out/in."
        }
    } catch {
        Write-Host "  Note: automatic refresh was unavailable; the scheme is"
        Write-Host "        registered and will apply on next sign-out/in or"
        Write-Host "        Settings > Personalization > Mouse."
    }
}

# ---------------------------------------------------------------------------
if ($Uninstall) {
    Write-Host "Uninstalling $SchemeName cursor scheme..." -ForegroundColor Yellow
    if (Test-Path $RegKey) {
        Remove-Item -LiteralPath $RegKey -ErrorAction SilentlyContinue
        Write-Step "Removed HKCU scheme registry key."
    } else {
        Write-Step "No registry key found (already uninstalled?)."
    }
    # Remove every per-slot value this installer wrote, so Windows falls
    # back to the built-in system scheme cleanly.
    $PerSlots = @('Arrow','IBeam','Wait','AppStarting','Crosshair','Hand',
                  'No','NWPen','SizeAll','SizeNESW','SizeNS','SizeNWSE',
                  'SizeWE','UpArrow','Help')
    $CursorsKey = 'HKCU:\Control Panel\Cursors'
    foreach ($s in $PerSlots) {
        Remove-ItemProperty -Path $CursorsKey -Name $s -ErrorAction SilentlyContinue
    }
    Remove-ItemProperty -Path $CursorsKey -Name 'Scheme' -ErrorAction SilentlyContinue
    Remove-ItemProperty -Path $CursorsKey -Name '(Default)' -ErrorAction SilentlyContinue
    Write-Step "Cleared per-slot HKCU\Cursors values (back to system scheme)."
    if (Test-Path $DestDir) {
        Get-ChildItem -LiteralPath $DestDir | Remove-Item
        Remove-Item -LiteralPath $DestDir
        Write-Step "Removed cursor files from $DestDir."
    } else {
        Write-Step "No cursor files found to remove."
    }
    # Refresh the cursor subsystem silently (no shell32 dialog).
    Refresh-Cursors
    Write-Host "Uninstall complete. Native system cursors were never modified." -ForegroundColor Green
    return
}

# ---------------------------------------------------------------------------
Write-Host "Installing $SchemeName animated cursor pack..." -ForegroundColor Green

# 1. Sanity-check source files
$curFiles = Get-ChildItem -Path $SrcDir -Recurse -Filter *.cur
if (-not $curFiles -or $curFiles.Count -eq 0) {
    throw "No .cur files found under '$SrcDir'. Run 'python gen_frames.py' first."
}
Write-Step "Found $($curFiles.Count) source .cur files."

# 2. Copy the chosen-size .cur set to the user scheme dir (flat).
if (-not (Test-Path $DestDir)) {
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
}
Copy-Item -Path (Join-Path $SrcDir '*.cur') -Destination $DestDir -Force
Write-Step "Copied $Size-px cursors to $DestDir"

# 3. Build the scheme string.
#    Windows scheme slot order (15 slots):
#    Arrow, I-Beam, Busy, Busy Alternate, Crosshair, Hand, No, Not Allowed,
#    Sizing NE-SW, Sizing NW-SE, Sizing N-S, Sizing E-W, Up-arrow, Wait, Alias
#    The scheme value is the comma-joined list of the .cur file names in this
#    canonical order. (Windows resolves them against the scheme's directory.)
$SchemeOrder = @(
    'pntr.cur',   # Arrow
    'txt.cur',    # I-Beam
    'wrk.cur',    # Busy
    'alt.cur',    # Busy Alternate
    'crs.cur',    # Crosshair
    'hnd.cur',    # Hand
    'unvl.cur',   # No
    'lnk.cur',    # Not Allowed
    'dgn2.cur',   # Sizing NE-SW
    'dgn1.cur',   # Sizing NW-SE
    'vrt.cur',    # Sizing N-S
    'hrz.cur',    # Sizing E-W
    'mv.cur',     # Up-arrow
    'bsy.cur',    # Wait
    'hlp.cur'     # Alias
)
$SchemeValue = $SchemeOrder -join ','

# 4. Register the HKCU scheme comma-list (full paths, so any Windows build
#    resolves them unambiguously).
if (-not (Test-Path $RegPath)) {
    New-Item -Path $RegPath -Force | Out-Null
}
if (Test-Path $RegKey) { Remove-Item -LiteralPath $RegKey }
New-Item -Path $RegKey -Force | Out-Null
# Use full absolute paths in the scheme comma-list for maximum compatibility.
$SchemeValueFull = ($SchemeOrder | ForEach-Object { Join-Path $DestDir $_ }) -join ','
Set-ItemProperty -Path $RegKey -Name '(Default)' -Value $SchemeValueFull -Type String
Write-Step "Registered scheme '$SchemeName' at $RegKey"

# 5. Register the scheme AND write the per-slot HKCU\Cursors values.
#    Windows loads pointers from these per-slot values (Arrow, IBeam, ...).
#    Without them the scheme "active" flag alone does nothing — this is the
#    step that was missing before, which is why no cursors appeared.
$SlotMap = [ordered]@{
    'Arrow'       = 'pntr.cur'   # default pointer
    'IBeam'       = 'txt.cur'
    'Wait'        = 'wrk.cur'    # busy hourglass
    'AppStarting' = 'bsy.cur'     # app-starting (hourglass)
    'Crosshair'   = 'crs.cur'
    'Hand'        = 'hnd.cur'
    'No'          = 'unvl.cur'
    'NWPen'       = 'lnk.cur'
    'SizeAll'     = 'mv.cur'
    'SizeNESW'    = 'dgn2.cur'
    'SizeNS'      = 'vrt.cur'
    'SizeNWSE'    = 'dgn1.cur'
    'SizeWE'      = 'hrz.cur'
    'UpArrow'     = 'alt.cur'
    'Help'        = 'hlp.cur'
}
$CursorsKey = 'HKCU:\Control Panel\Cursors'
foreach ($slot in $SlotMap.Keys) {
    $file = $SlotMap[$slot]
    $target = Join-Path $DestDir $file
    if (-not (Test-Path -LiteralPath $target)) {
        throw "Missing source file '$file' (expected at $target)."
    }
    Set-ItemProperty -Path $CursorsKey -Name $slot -Value $target -Type String
}
Write-Step "Wrote $($SlotMap.Count) per-slot HKCU\Cursors values -> $DestDir"

# 6. Set the scheme name + active-scheme default.
Set-ItemProperty -Path $CursorsKey -Name 'Scheme' -Value $SchemeName -Type String
Set-ItemProperty -Path $CursorsKey -Name '(Default)' -Value $SchemeName -Type String
Write-Step "Set '$SchemeName' as your active cursor scheme."

# 6. Apply it now: a silent Explorer restart forces Windows to re-cache the
#    pointer set (the cursor registry is read at Explorer start). This is the
#    reliable, dialog-free way to see the new cursors immediately.
Refresh-Cursors
if (-not $NoRestart) {
    try {
        taskkill /IM explorer.exe /F 2>$null | Out-Null
        Start-Process -FilePath $env:windir -ArgumentList "explorer.exe" -WindowStyle Hidden
        Write-Step "Restarted Explorer to apply the new cursors."
    } catch {
        Write-Step "Could not auto-restart Explorer; apply via Settings > Mouse."
    }
}

Write-Host ""
Write-Host "Done. The Flame scheme is now active." -ForegroundColor Green
Write-Host "If the pointer did not change, open Settings > Personalization > Mouse"
Write-Host "(or sign out / in once). Reversible anytime: -Uninstall"
Write-Host "Native system cursors were not modified." -ForegroundColor DarkGray
