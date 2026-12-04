"""RIFF/ACON .ani encoder matching the platform's exact format.

Frame data: 32x32, 40-byte BITMAPINFOHEADER (same as original .cur).
anih values: w=36 h=6 nFrames fps=32 res=32 nF2=32 1 nFrames 1
"""
import struct, os
import numpy as np
import gen_frames as G

def encode_ani(rgba_frames, out_path, nframes=6):
    n = len(rgba_frames)
    idx = [int(i * (n - 1) / (nframes - 1)) for i in range(nframes)]
    w, h = 32, 32
    px = w * h
    row_bytes = ((w + 31) // 32) * 4
    and_bytes = row_bytes * h
    img_size = px * 4 + and_bytes

    frame_blobs = []
    for fi in idx:
        rgba = rgba_frames[fi]
        bgra = np.ascontiguousarray(
            np.dstack([rgba[...,2], rgba[...,1], rgba[...,0], rgba[...,3]])
        )
        # The reference platform .ani stores the image so the body sits in the
        # LOWER buffer rows (Windows renders it top-down). Our frames are
        # top-down in numpy, so flip vertically before packing.
        bgra = bgra[::-1]
        bgra = np.ascontiguousarray(bgra).tobytes()
        and_mask = b"\x00" * and_bytes
        bmp_hdr = struct.pack("<IiiHHIIiiII", 40, w, h*2, 1, 32, 0, img_size, 0, 0, 0, 0)
        cur_data = bmp_hdr + bgra + and_mask
        off = 6 + 16
        entry = struct.pack("<IHHII", 0x2020, 2, 2, len(cur_data), off)
        hdr = struct.pack("<HHH", 0, 2, 1)
        frame_blobs.append(hdr + entry + cur_data)

    anih_data = struct.pack("<IIIIIIIII", 36, 6, nframes, 32, 32, 32, 1, nframes, 1)
    anih_chunk = b"anih" + struct.pack("<I", 36) + anih_data
    list_data = b"".join(b"icon" + struct.pack("<I", len(fb)) + fb for fb in frame_blobs)
    list_chunk = b"LIST" + struct.pack("<I", len(list_data) + 4) + b"fram" + list_data
    riff_payload = anih_chunk + list_chunk
    riff = b"RIFF" + struct.pack("<I", len(riff_payload) + 4) + b"ACON" + riff_payload

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(riff)
    return len(riff)


if __name__ == "__main__":
    MAPPING = {'Arrow':'pntr','IBeam':'txt','AppStarting':'wrk','Wait':'bsy',
               'cross':'crs','Handwriting':'hnd','NO':'unvl','Help':'hlp',
               'SizeNS':'vrt','SizeWE':'hrz','SizeNWSE':'dgn1','SizeNESW':'dgn2',
               'SizeAll':'mv','UpArrow':'alt','Hand':'lnk'}
    import glob
    for slot, name in MAPPING.items():
        rgba = G.load_rgba(os.path.join(G.SRC, name + ".cur"))
        blue, warm, core = G.split_glow(rgba)
        hs = G.HOTSPOT[name]
        frames = [G.render_frame(rgba, blue, warm, core, t / 16, name, hs) for t in range(16)]
        out = os.path.join("C:/Windows/Cursors/HAXFlame", slot + ".ani")
        sz = encode_ani(frames, out)
        print(f"  {slot}.ani: {sz} bytes")
    print("All 15 .ani files written to C:/Windows/Cursors/HAXFlame/")
