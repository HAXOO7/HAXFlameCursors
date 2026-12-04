import numpy as np, os
from PIL import Image, ImageDraw
import gen_frames as g
names=g.NAMES; scale=16; pad=18; cols=5
rows=(len(names)+cols-1)//cols
cell=32*scale
sheet=Image.new("RGBA",(cols*(cell+pad)+pad, rows*(cell+pad+24)+pad),(10,10,14,255))
dr=ImageDraw.Draw(sheet)
for i,nm in enumerate(names):
    rgba=g.load_rgba(os.path.join(g.SRC,nm+".cur")); blue,warm,core=g.split_glow(rgba)
    fr=g.render_frame(rgba,blue,warm,core,0.5,nm)
    img=Image.fromarray(fr,"RGBA").resize((cell,cell),Image.NEAREST)
    x=pad+(i%cols)*(cell+pad); y=pad+(i//cols)*(cell+pad+24)
    sheet.alpha_composite(img,(x,y))
    # mark MY fingertip table (red) and the REAL shape extreme tip (green)
    for (tx,ty) in g.TIPPTS.get(nm,[]):
        dr.ellipse([x+tx*scale-5,y+ty*scale-5,x+tx*scale+5,y+ty*scale+5],outline=(255,0,0,255),width=2)
    # real topmost opaque point
    a=rgba[...,3]; ys,xs=np.where(a>60); it=int(np.argmin(ys)); 
    dr.ellipse([x+xs[it]*scale-4,y+ys[it]*scale-4,x+xs[it]*scale+4,y+ys[it]*scale+4],outline=(0,255,0,255),width=2)
    dr.text((x+4,y+cell+4),nm,fill=(255,220,120,255))
sheet.save("out/verify_pos.png"); print("ok")

