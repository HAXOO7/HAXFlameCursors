import numpy as np, os
from PIL import Image, ImageDraw
import gen_frames as g
# arrow comparisons: original vs mine, with fingertip ring
for nm in ["pntr","hnd","lnk","hrz","dgn1","mv","alt"]:
    rgba=g.load_rgba(os.path.join(g.SRC,nm+".cur"))
    blue,warm,core=g.split_glow(rgba)
    fr=g.render_frame(rgba,blue,warm,core,0.5,nm)
    scale=12
    base=Image.fromarray(rgba,"RGBA").resize((32*scale,32*scale),Image.NEAREST)
    fire=Image.fromarray(fr,"RGBA").resize((32*scale,32*scale),Image.NEAREST)
    sheet=Image.new("RGBA",(32*scale*2+40,32*scale+40),(30,30,38,255))
    sheet.alpha_composite(base,(10,10)); sheet.alpha_composite(fire,(32*scale+30,10))
    dr=ImageDraw.Draw(sheet)
    dr.text((10,32*scale+10),"original "+nm,fill=(200,200,200,255))
    dr.text((32*scale+30,32*scale+10),"mine "+nm,fill=(200,200,200,255))
    sheet.save(f"out/cmp3_{nm}.png")
NAMES=g.NAMES; s=8; pad=12; cols=5
grid=Image.new("RGBA",(cols*(32*s+pad)+pad, 3*(32*s+pad+20)+pad),(30,30,38,255))
dr=ImageDraw.Draw(grid)
for i,nm in enumerate(NAMES):
    rgba=g.load_rgba(os.path.join(g.SRC,nm+".cur")); blue,warm,core=g.split_glow(rgba)
    fr=g.render_frame(rgba,blue,warm,core,0.5,nm)
    img=Image.fromarray(fr,"RGBA").resize((32*s,32*s),Image.NEAREST)
    x=pad+(i%cols)*(32*s+pad); y=pad+(i//cols)*(32*s+pad+20)
    grid.alpha_composite(img,(x,y)); dr.text((x+4,y+32*s+4),nm,fill=(255,220,120,255))
grid.save("out/grid3.png"); print("ok")

