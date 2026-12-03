# Flame Animated Cursors

Windows-native **animated mouse cursor pack** built from the original *Flame*
cursor set. The blue shapes are kept pixel-perfect; only the **central flame
glow** is animated (smooth breathing pulse + subtle tongue wobble, no flicker).

* Pure Windows-native: multi-frame `.cur` files, **no resident process**, no
  system-file modification.
* Installs as a **new** cursor scheme (`Flame`) that coexists with the native
  system cursors. Fully reversible.
* Ships at 3 sizes (32 / 64 / 128 px) for 100% / 200% / 400% display scaling.
* Per-shape **correct hotspot tips** (the original shipped all hotspots at
  the top-left corner, which was wrong for non-arrow shapes).

## What it does

15 animated cursors (one per standard Windows pointer slot):

| Slot | File | Shape |
|------|------|-------|
| Arrow | `pntr.cur` | blue arrow + flame |
| I-Beam | `txt.cur` | I-beam |
| Busy | `wrk.cur` | arrow + hourglass |
| Busy Alternate | `alt.cur` | diamond |
| Crosshair | `crs.cur` | cross |
| Hand | `hnd.cur` | hand |
| No | `unvl.cur` | no-drop |
| Not Allowed | `lnk.cur` | link |
| Sizing NE-SW | `dgn2.cur` | double arrow |
| Sizing NW-SE | `dgn1.cur` | double arrow |
| Sizing N-S | `vrt.cur` | vertical double arrow |
| Sizing E-W | `hrz.cur` | horizontal double arrow |
| Up-arrow | `mv.cur` | 4-way move |
| Wait | `bsy.cur` | hourglass |
| Alias | `hlp.cur` | arrow + ? |

Each file is **16 frames** at the default ~30 fps (≈0.5 s loop). The flame
core breathes (radius + brightness oscillate slowly) and drifts gently with a
tongue wobble. The blue shape, colors, and overall look are unchanged.

## Repository layout

```
flamecursor/
  gen_frames.py                       # generator: original .cur -> animated multi-frame .cur
  out/                                # generated output (run gen_frames.py to (re)create)
    32/  15 x pntr.cur .. alt.cur     # 32px set (canonical, Win auto-scales)
    64/  15 x ..                     # 64px set (200% scaling)
    128/ 15 x ..                    # 128px set (400% / large displays)
  install/
    Install-Flame-Cursors.cmd        # double-click to install (recommended)
    Uninstall-Flame-Cursors.cmd      # double-click to uninstall
    install-flame-cursors.ps1        # the actual installer (called by the .cmd)
  README.md
```

## Prerequisites

* Windows 10 / 11
* Python 3.9+ with `Pillow` and `numpy` (only needed to **generate** the files;
  the pre-generated `out/` set is already in this repo, so you can skip straight
  to installing)

## Regenerate the cursors (optional)

```
pip install Pillow numpy
python gen_frames.py
```

This reads the original source `.cur` files (default path `SRC` in the script),
re-renders the flame glow, and writes `out/{32,64,128}/*.cur` + a `prev_*.gif`
preview per cursor.

## Install (one click, reversible)

**Easiest:** double-click `install\Install-Flame-Cursors.cmd`.

The `.cmd` exists because Windows marks GitHub-downloaded `.ps1` files as
"downloaded", and `RemoteSigned` (the default) then **refuses to run** a raw
`.ps1` from that folder. The `.cmd` wraps the installer with
`-ExecutionPolicy Bypass` so it always works. No admin rights required.

Equivalent manual command (if you prefer the terminal):

```
powershell -NoProfile -ExecutionPolicy Bypass -File install\install-flame-cursors.ps1
```

To install the larger size for high-DPI displays:

```
powershell -NoProfile -ExecutionPolicy Bypass -File install\install-flame-cursors.ps1 -Size 64
```

(Or rename `Install-Flame-Cursors.cmd` and add `-Size 64` before the pause.)

The installer:

1. Copies the `.cur` set to `%USERPROFILE%\Cursors\Flame`.
2. Registers a **new** `HKCU` cursor scheme named `Flame`
   (`HKCU\Control Panel\Cursors\Schemes\Flame`).
3. Sets it as your active scheme and asks Windows to refresh the pointer
   subsystem.

It **never touches** `C:\Windows\Cursors` or any system file, so there is no
system conflict. Your native cursors remain intact and selectable at any time.

## Uninstall

Double-click `install\Uninstall-Flame-Cursors.cmd`, or:

```
powershell -NoProfile -ExecutionPolicy Bypass -File install\install-flame-cursors.ps1 -Uninstall
```

Removes the `HKCU` scheme key and the `%USERPROFILE%\Cursors\Flame` files.
Windows falls back to the native scheme automatically.

## Applying after install

Windows usually applies it immediately. If not, sign out/in, or open
`Settings > Personalization > Mouse` and select the **Flame** scheme.

## How the animation works (technical)

* Each `.cur` is a standard Windows multi-frame cursor: 6-byte header + 16-byte
  directory entries + N `ICURHEADER` resources (one per frame), each carrying
  its hotspot. Windows animates them at its default cursor frame interval
  (~30 fps), looping.
* Frame rendering splits each source frame into **blue shape pixels** (frozen)
  and **warm glow pixels** (animated). Per frame the glow's brightness field is
  recomputed from a drifting, breathing center, then lightly blurred; blue
  pixels are restored exactly to keep the shape crisp.
* 32px frames are upsampled to 64/128 with nearest-neighbor + a small blur to
  stay smooth at high scaling.

## Notes

* Windows 11 auto-scales the 32px set for most DPI settings; use `-Size 64`
  or `-Size 128` if you want the higher-resolution set as the active one.
* Because these are *new scheme* files (not system cursors), other users on the
  same PC are unaffected — installation is per-user (`HKCU`).
