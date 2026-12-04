import numpy as np, os
from PIL import Image
src=r"D:\all07\MMMMMM\ZZZZZZ\Flame\Flame"
names=["pntr","hlp","wrk","bsy","txt","unvl","vrt","hrz","dgn1","dgn2","mv","lnk","crs","hnd","alt"]
for nm in names:
    rgba=np.asarray(Image.open(os.path.join(src,nm+".cur")).convert("RGBA"))
    a=rgba[...,3]; r=rgba[...,0].astype(int); g=rgba[...,1].astype(int); b=rgba[...,2].astype(int)
    white=(a>150)&(r>180)&(g>180)&(b>120)&(r>b+30)
    ys,xs=np.where(white)
    core=(int(xs.mean()),int(ys.mean())) if len(xs) else (None,None)
    ys,xs=np.where(a>60)
    bbox=(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
    # extreme points of the silhouette
    yy,xx=np.where(a>60)
    i_top=int(np.argmin(yy)); i_bot=int(np.argmax(yy)); i_left=int(np.argmin(xx)); i_right=int(np.argmax(xx))
    print(f"{nm:5} core={core} bbox={bbox} top@({xx[i_top]},{yy[i_top]}) left@({xx[i_left]},{yy[i_left]}) right@({xx[i_right]},{yy[i_right]}) bot@({xx[i_bot]},{yy[i_bot]})")

