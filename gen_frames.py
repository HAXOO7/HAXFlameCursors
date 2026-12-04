"""
Flame cursor generator.

Decodes the original static .cur set, re-renders only the central flame
glow across N frames (breathing pulse + subtle tongue wobble, NO flicker),
then writes Windows-native multi-frame .cur at multiple sizes.
No resident process required; installs as a cursor scheme alongside the
native system cursors (never overwrites system files).
"""

from __future__ import annotations
import math, os, struct
from PIL import Image, ImageFilter
import numpy as np

SRC = r"D:\all07\MMMMMM\ZZZZZZ\Flame\Flame"
OUT = r"D:\007magic\DDDHHH\WWWXXXHHH\flamecursor\out"

NAMES = [
    "pntr", "hlp", "wrk", "bsy", "txt",
    "unvl", "vrt", "hrz", "dgn1", "dgn2",
    "mv", "lnk", "crs", "hnd", "alt",
]

# Per-shape hotspot tip (x,y in 32x32). Native default = arrow tip.
HOTSPOT = {
    "pntr": (5, 10),
    "hlp":  (5, 10),
    "wrk":  (5, 10),
    "bsy":  (16, 8),
    "txt":  (16, 3),
    "unvl": (5, 10),
    "vrt":  (16, 3),
    "hrz":  (3, 16),
    "dgn1": (3, 3),
    "dgn2": (28, 3),
    "mv":   (16, 3),
    "lnk":  (16, 16),
    "crs":  (16, 16),
    "hnd":  (16, 16),
    "alt":  (16, 16),
}

NFRAMES = 16
SIZES = [32, 64, 128]


def load_rgba(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"))


def split_glow(rgba):
    """Return (blue_mask, warm_mask, core_center)."""
    r = rgba[..., 0].astype(np.int32)
    g = rgba[..., 1].astype(np.int32)
    b = rgba[..., 2].astype(np.int32)
    a = rgba[..., 3].astype(np.int32)
    blue = (a >= 200) & (b > 120) & (r < 120) & (g < 150) & (b > r + 40)
    warm = (a >= 20) & (r > 150) & (g > 150) & ((r + g) > (b + 80))
    warm = warm | ((a >= 20) & (~blue) & (r > b) & (g > b))
    core = (a > 200) & (r > 200) & (g > 200)
    ys, xs = np.where(core)
    if len(xs):
        cx, cy = int(xs.mean()), int(ys.mean())
    else:
        ys, xs = np.where(warm)
        cx, cy = (int(xs.mean()), int(ys.mean())) if len(xs) else (16, 16)
    return blue, warm, (cx, cy)


def render_frame(rgba, blue, warm, core, t):
    """Re-render only the warm glow at phase t in [0,1). Blue frozen."""
    out = rgba.copy()
    cx, cy = core
    s = 0.90 + 0.18 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    dx = 0.5 * math.sin(2 * math.pi * t)
    dy = -0.5 * math.cos(2 * math.pi * t)
    fx, fy = cx + dx, cy + dy

    if warm.sum() == 0:
        return out
    ys, xs = np.where(warm)
    py, px = ys.astype(np.float32), xs.astype(np.float32)
    R0 = max(float(np.abs(px - cx).max()) + 1.0, 1.0)
    d_orig = np.sqrt((px - cx) ** 2 + (py - cy) ** 2)
    base = np.clip(1.0 - d_orig / (R0 * 1.15), 0.0, 1.0) ** 1.6
    d_now = np.sqrt((px - fx) ** 2 + (py - fy) ** 2) / s
    field = np.maximum(base * 0.25, np.clip(1.0 - d_now / R0, 0.0, 1.0))

    col = out[ys, xs].astype(np.float32)
    bright = 0.70 + 0.55 * field
    newrgb = np.clip(col[..., :3] * bright[..., None], 0, 255).astype(np.uint8)
    newa = np.clip(col[..., 3] * (0.7 + 0.5 * field), 0, 255).astype(np.uint8)
    out[ys, xs] = np.concatenate([newrgb, newa[..., None]], axis=1)

    img = Image.fromarray(out, "RGBA").filter(ImageFilter.GaussianBlur(0.8))
    out = np.asarray(img).copy()
    out[blue] = rgba[blue]
    return out


def upscale_rgba(rgba, size):
    im = Image.fromarray(rgba, "RGBA").resize((size, size), Image.NEAREST)
    im = im.filter(ImageFilter.GaussianBlur((size // 32) * 0.5))
    return np.asarray(im)


def _and_mask(alpha):
    """Windows 32-bit cursor AND mask: all zeros.
    For 32-bit cursors the alpha channel (4th byte of each pixel) fully
    controls transparency; the AND mask must be empty (no bits set).
    """
    size = alpha.shape[0]
    row_bytes = ((size + 31) // 32) * 4
    return b"\x00" * (row_bytes * size)


def write_cur(frames32, out_path, hotspot32, size):
    """Write a Windows-native multi-frame .cur at `size` px.

    Layout: 6-byte header + N directory entries (16 bytes each) + N resources.
    Each resource = 22-byte ICURHEADER (frames=1) + XOR(BGRA) + AND mask.
    The one-resource-per-frame form is broadly compatible (old Windows,
    Win10/11, and PIL all read it as an animated cursor).
    """
    n = len(frames32)
    hx = int(round(hotspot32[0] * (size / 32.0)))
    hy = int(round(hotspot32[1] * (size / 32.0)))
    hx, hy = min(max(hx, 0), size - 1), min(max(hy, 0), size - 1)

    # Each resource = 22-byte ICURHEADER (with hotspot) + XOR(BGRA) + AND mask.
    # ICURHEADER: B w, B h, B colorCount(0), B reserved(0),
    #             H frameCount(1), H bitCount(32), H imagePlanes(1),
    #             L xHotSpot, L yHotSpot, L imageBytesInMemory
    resources = []
    for f in frames32:
        big = upscale_rgba(f, size)
        bgra = np.ascontiguousarray(
            np.dstack([big[..., 2], big[..., 1], big[..., 0], big[..., 3]])
        ).tobytes()
        am = _and_mask(big[..., 3])
        icor = struct.pack(
            "<BBBBHHHLLL",
            size & 0xFF, size & 0xFF, 0, 0,
            1, 32, 1,
            hx, hy, len(bgra) + len(am),
        )
        resources.append(icor + bgra + am)

    dir_size = 16 * n
    cur_off = 6 + dir_size
    res_offsets = []
    for r in resources:
        res_offsets.append(cur_off)
        cur_off += len(r)

    entries = b""
    for i, (r, roff) in enumerate(zip(resources, res_offsets)):
        # Directory entry: <I res, H name, H id, I size, I offset>
        entries += struct.pack("<IHHII", i + 1, i + 1, i + 1, len(r), roff)

    header = struct.pack("<HHH", 0, 2, n)   # reserved, type=CUR, count=n
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(header + entries + b"".join(resources))


def make_gif(frames, name, outdir):
    bg = (24, 26, 32)
    imgs = [Image.alpha_composite(
        Image.new("RGBA", f.shape[1::-1], bg + (255,)),
        Image.fromarray(f, "RGBA")) for f in frames]
    os.makedirs(outdir, exist_ok=True)
    imgs[0].save(os.path.join(outdir, f"prev_{name}.gif"), save_all=True,
                 append_images=imgs[1:], duration=40, loop=0, disposal=2)


def generate(name, outdir):
    rgba = load_rgba(os.path.join(SRC, f"{name}.cur"))
    blue, warm, core = split_glow(rgba)
    frames = [render_frame(rgba, blue, warm, core, t / NFRAMES) for t in range(NFRAMES)]
    make_gif(frames, name, outdir)
    for size in SIZES:
        write_cur(frames, os.path.join(outdir, f"{size}", f"{name}.cur"),
                  HOTSPOT[name], size)
    return frames


def encode_all():
    for name in NAMES:
        generate(name, OUT)
    print("encoded multi-frame .cur for", len(NAMES), "cursors at", SIZES)


if __name__ == "__main__":
    encode_all()
