from lm import *; from gl import *; from PIL import ImageDraw
F=Image.open('../n2/foto1.webp').convert('RGB'); L,f,o=cara(F,(510,520),800); print(f,L[1],L[:,2].min(),L[:,2].max())
g=G('/home/claude/ski-beta/models/nico_v1.wasm'); m=g.malla('cuerpo'); import os
v,B,M=vista(m['POSITION'],m['NORMAL'],m['TEXCOORD_0'],m['T'],g.img(0),K=3600); N=v; Ln,fn,on=cara(N,(450,450),1000); print(fn)
np.savez('lms.npz',F=L,N=Ln,Fe=np.stack([np.r_[o[k][0],o[k][1]] for k in('der','izq')]),Ne=np.stack([np.r_[on[k][0],on[k][1]] for k in('der','izq')]))
W=Image.new('RGB',(2000,1100))
for i,(im,l,oo) in enumerate(((F,L,o),(N,Ln,on))):
    im=im.copy(); d=ImageDraw.Draw(im)
    for p in l: d.ellipse((p[0]-2,p[1]-2,p[0]+2,p[1]+2),fill=(0,255,0))
    for k in oo:
        for p in oo[k][0][:16]: d.ellipse((p[0]-2,p[1]-2,p[0]+2,p[1]+2),fill=(255,0,0))
        for p in oo[k][1]: d.ellipse((p[0]-2,p[1]-2,p[0]+2,p[1]+2),fill=(0,0,255))
    W.paste(im,(i*1000,0))
W.save('p1.jpg',quality=92)
