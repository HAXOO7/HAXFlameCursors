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


# Per-cursor flame direction and style.
# Each entry: list of normalized direction vectors the fire tongue reaches
# toward. The flame is a fire teardrop anchored at the shape's white core and
# extending OUTWARD to (but not past) the listed fingertip(s). A vector (0,0)
# means keep a central core only. Directions below are reverse-engineered from
# the real fingertip of each pointer (see _tip.py dump):
#   arrows tip upper-left, hnd fingertip upper-right, lnk diagonal ends,
#   txt/vrt/bsy top+bottom, hrz left+right, dgn both diagonals, mv/crs 4-way.
FLAME_STYLE = {
    # Arrows: fire reaches the upper-left tip of the pointer.
    "pntr":  [(-0.60, -0.80)],
    "hlp":   [(-0.60, -0.80)],
    "wrk":   [(-0.60, -0.80)],
    "unvl":  [(-0.60, -0.80)],
    # Up-arrow (alt): flame straight up to the top tip.
    "alt":   [(0.0, -1.0)],
    # I-beam / vertical: up and down
    "txt":   [(0.0, -1.0), (0.0, 1.0)],
    "vrt":   [(0.0, -1.0), (0.0, 1.0)],
    # Horizontal: left and right
    "hrz":   [(-1.0, 0.0), (1.0, 0.0)],
    # Diagonal double-arrows: both diagonal ends
    "dgn1":  [(-0.71, -0.71), (0.71, 0.71)],
    "dgn2":  [(-0.71, 0.71), (0.71, -0.71)],
    # Move / cross: four cardinals
    "mv":    [(0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (1.0, 0.0)],
    "crs":   [(0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (1.0, 0.0)],
    # Hourglass: two ends (top + bottom)
    "bsy":   [(0.0, -1.0), (0.0, 1.0)],
    # Link (diagonal rod): both ends
    "lnk":   [(0.71, -0.71), (-0.71, 0.71)],
    # Hand: fire reaches the fingertip (upper-right).
    "hnd":   [(0.60, -0.80)],
}


# Warm/cool flame palette (RGB only; alpha is driven separately by intensity).
# Index 0 = deep core (almost black, for the hottest center), then yellow,
# orange, then fading to red at the tips.
# Warm tip palette. The hot center is kept WHITE (original look); only the
# directional tips warm up toward orange/red. Intensity 0 = white core,
# 1 = hottest red tip.
# Warm fire palette. Intensity 0 = white-hot core, 1 = bright orange tip.
# The tip is kept BRIGHT (not dim) so the flame reads as reaching the fingertip.
# Solid fire palette: a true flame body (bright, not just light), going from a
# white-hot core to a vivid orange tip. These are the ACTUAL fire colors.
_FLAME_STOPS = [
    (255, 255, 230, 0.95),   # white-hot core
    (255, 235, 150, 0.92),   # bright yellow
    (255, 180,  60, 0.90),   # vivid orange
    (255, 120,  30, 0.85),   # deep orange
    (230,  60,  20, 0.55),   # red-orange
    (150,  25,  10, 0.25),   # ember fade
]


def _flame_field(shape, core, vecs, reach, s):
    """Additive flame intensity field over a 32x32 grid.

    For each direction vector v (normalized), build a teardrop anchored at the
    shape's white CORE and tapering toward the tip, so the flame reaches the
    end without exceeding it. The center stays bright (white); the tip is the
    hottest (red). Multiple vectors sum so both/4-way shapes light up all
    their ends. `s` is the breathing scale.
    """
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    field = np.zeros(shape, np.float32)
    if not vecs:
        d = np.sqrt((xx - core[0]) ** 2 + (yy - core[1]) ** 2)
        field = np.clip(1.0 - d / (8.0 * s), 0.0, 1.0) ** 1.6
        return field
    cx, cy = core
    # Warm radial core glow around the white center (gives "bigger" viewing).
    dcore = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    field = np.clip(1.0 - dcore / (5.0 * s), 0.0, 1.0) ** 1.4
    for (vx, vy) in vecs:
        if vx == 0.0 and vy == 0.0:
            continue
        # Distance along +v (toward the tip) and perpendicular.
        along = (xx - cx) * vx + (yy - cy) * vy
        perp = (xx - cx) * -vy + (yy - cy) * vx
        # Teardrop: wide at the core, narrowing toward the tip.
        width = np.clip(5.5 - 3.5 * np.clip(along / reach, 0.0, 1.0), 0.8, 5.5) * s
        # Front half (toward the tip): tapering body, hottest at the very tip.
        d_front = np.sqrt(((along - reach) ** 2) / 1.0 + (perp / (width + 0.5)) ** 2)
        front = np.clip(1.0 - d_front / (reach * 1.05), 0.0, 1.0) ** 1.2
        # Back half (opposite the tip): only a small back-bleed (keeps core lit).
        d_back = np.sqrt(along * along + (perp * 0.7) ** 2)
        back = np.clip(1.0 - d_back / (3.6 * s), 0.0, 1.0) ** 1.7 * 0.45
        val = np.where(along < 0.0, back, front)
        field = np.maximum(field, val)
    return field


def _sample_palette(x):
    """Map intensity x in [0,1] to (r,g,b,weight)."""
    stops = _FLAME_STOPS
    if x <= 0:
        return np.zeros(3, np.float32), 0.0
    if x >= 1:
        r, g, b, w = stops[-1]
        c = np.array([r, g, b], np.float32)
        return np.array(c, np.float32), w
    # find bracketing stops
    for i in range(len(stops) - 1):
        sa, sb = stops[i], stops[i + 1]
        xa, xb = sa[0], sb[0]
        if xa <= x <= xb:
            f = (x - xa) / (xb - xa + 1e-6)
            ca = np.array(sa[1:4], np.float32)
            cb = np.array(sb[1:4], np.float32)
            c = ca * (1 - f) + cb * f
            w = sa[4 - 1] * (1 - f) + sb[4 - 1] * f
            return c, w
    r, g, b, w = stops[-1]
    return np.array([r, g, b], np.float32), w


def render_frame(rgba, blue, warm, core, t, name="pntr", hotspot=(5, 10)):
    """Render one animation frame for cursor `name` at phase t in [0,1).

    The warm flame is re-drawn as an additive directional field that follows
    the real silhouette: anchored at the shape's centroid and reaching toward
    each listed end/tip (tip, both, 4-way, etc.) without exceeding it.
    Breathing pulse (radius + brightness) + tiny tongue wobble; no flicker.
    The frozen blue shape pixels are restored on top so edges stay crisp.
    """
    H, W = rgba.shape[:2]
    out = rgba.copy().astype(np.float32)
    vecs = FLAME_STYLE.get(name, [(0.0, 0.0)])

    # Anchor: the shape's white hot CORE (from split_glow) so the flame stays
    # centered on the original flame, not the whole silhouette.
    a = rgba[..., 3]
    ys, xs = np.where(a > 40)
    core = (float(core[0]), float(core[1]))

    # Breathing: radius and brightness oscillate gently over the frame cycle.
    s = 0.85 + 0.25 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    # Subtle tongue wobble: nudge each direction vector a hair side-to-side.
    wob = 0.10 * math.sin(2 * math.pi * t)
    cosw, sinw = math.cos(wob), math.sin(wob)
    wvecs = []
    for (vx, vy) in vecs:
        if vx == 0.0 and vy == 0.0:
            wvecs.append((0.0, 0.0))
        else:
            wvecs.append((vx * cosw - vy * sinw, vx * sinw + vy * cosw))

    # How far the flame tongue reaches from the core toward each tip.
    # Reach all the way to the fingertip. Tips sit ~16-18px from the core, so
    # use a long reach; the silhouette mask clips any overshoot.
    reach = 19.0 * s
    field = _flame_field((H, W), core, wvecs, reach, s)

    # Clip the flame so it never extends past the shape silhouette margin.
    inside = a > 40
    # Allow a 2px overshoot beyond the silhouette for a soft gradient edge.
    from PIL import ImageFilter as _IF
    m = inside.astype(np.uint8)
    # 2px dilation via shift-or (avoids MaxFilter, which is broken in this PIL).
    mask = m.copy()
    for oy in (-2, -1, 0, 1, 2):
        for ox in (-2, -1, 0, 1, 2):
            if ox * ox + oy * oy > 2 * 2:
                continue
            sh = np.roll(np.roll(m, oy, axis=0), ox, axis=1)
            mask = np.maximum(mask, sh)
    field = np.where(mask, field, 0.0)

    # Smooth the field so the gradient reads as fire (soft), not noise.
    fld_img = Image.fromarray((field * 255).astype(np.uint8), "L").filter(
        _IF.GaussianBlur(1.1)
    )
    f2 = np.asarray(fld_img).astype(np.float32) / 255.0
    # Re-apply the mask so nothing bleeds off the silhouette.
    f2 = np.where(mask, f2, 0.0)

    # Sample the palette per-pixel (intensity-driven color ramp).
    # Vectorized sampling: evaluate color ramp on a small lookup table.
    lut_n = 256
    luts = []
    for x in np.linspace(0.0, 1.0, lut_n):
        c, w = _sample_palette(float(x))
        luts.append(np.concatenate([c, [w]]))
    lut = np.array(luts, dtype=np.float32)
    idx = np.clip((f2 * (lut_n - 1)).astype(np.int32), 0, lut_n - 1)
    ramp = lut[idx]  # (H,W,4): rgb + weight
    inten = ramp[..., 3]

    # The fire is a SEPARATE bright teardrop drawn over the cursor. Where the
    # fire is present, it REPLACES the base with the fire color (solid flame),
    # and fades out to the base at its edge. This avoids the violet "shadow"
    # (additive light over dark blue -> purple) and reads as a real 🔥.
    base = rgba.astype(np.float32)
    fire_rgb = ramp[..., :3]          # solid fire color (white core -> orange tip)
    fire_amt = f2                    # 0..1 how much fire at this pixel
    # Blend fire color over the base by amount; alpha ramps up with the fire so
    # the tongue is solid, the edge is soft, and there is no dark halo.
    w = fire_amt[..., None]
    rgb = base[..., :3] * (1.0 - w) + fire_rgb * w
    # Opacity: base opacity, boosted to solid inside the fire body.
    fire_alpha = np.clip(fire_amt * 255.0, 0, 255)
    alpha = np.clip(np.maximum(base[..., 3], fire_alpha), 0, 255)
    out = np.concatenate([rgb, alpha[..., None]], axis=-1)

    # Restore the frozen blue shape pixels on top (crisp outlines, no flicker).
    out_img = Image.fromarray(out.astype(np.uint8), "RGBA")
    out_img = np.array(out_img)
    out_img[blue] = rgba[blue]
    return out_img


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
    hs = HOTSPOT[name]
    frames = [render_frame(rgba, blue, warm, core, t / NFRAMES, name, hs)
              for t in range(NFRAMES)]
    make_gif(frames, name, outdir)
    for size in SIZES:
        write_cur(frames, os.path.join(outdir, f"{size}", f"{name}.cur"), hs, size)
    return frames


def encode_all():
    for name in NAMES:
        generate(name, OUT)
    print("encoded multi-frame .cur for", len(NAMES), "cursors at", SIZES)


if __name__ == "__main__":
    encode_all()
