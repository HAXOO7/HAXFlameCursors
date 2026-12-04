import numpy as np, os
from PIL import Image
src=r"D:\all07\MMMMMM\ZZZZZZ\Flame\Flame"
names=["pntr","hlp","wrk","bsy","txt","unvl","vrt","hrz","dgn1","dgn2","mv","lnk","crs","hnd","alt"]
for nm in names:
    rgba=np.asarray(Image.open(os.path.join(src,nm+".cur")).convert("RGBA"))
    a=rgba[...,3]; r=rgba[...,0].astype(int); g=rgba[...,1].astype(int); b=rgba[...,2].astype(int)
    # blue-ish pointer pixels (the shape, not the flame core)
    blue=(a>120)&(b>100)&(b>r+20)&(b>g+5)
    ys,xs=np.where(blue)
    if len(xs):
        # tip = extreme point; for most pointers the tip is the top. Report bbox + topmost point
        top_i=np.argmin(ys); left_i=np.argmin(xs); right_i=np.argmax(xs); bot_i=np.argmax(ys)
        print(f"{nm:5} blue_bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})  "
              f"topmost@({xs[top_i]},{ys[top_i]}) leftmost@({xs[left_i]},{ys[left_i]}) "
              f"rightmost@({xs[right_i]},{ys[right_i]}) bottom@({xs[bot_i]},{ys[bot_i]})")
    else:
        print(nm,"no blue")

