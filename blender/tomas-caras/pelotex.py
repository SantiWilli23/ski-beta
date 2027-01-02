import numpy as np; from PIL import Image,ImageDraw
rg=np.random.default_rng(3); E=4; W,H=1024,512; al=Image.new('L',(W*E,H*E),0); lu=Image.new('L',(W*E,H*E),120); da,dl=ImageDraw.Draw(al),ImageDraw.Draw(lu); cw=W*E/8
for c in range(8):
    nm=[3,4,2,5,3,4,1,1][c]; cen=(np.arange(nm)+.5)/nm*.8+.1; 
    for k in range(230 if c<6 else 60):
        m=rg.integers(nm); r0=rg.uniform(.06,.94); r1=np.clip(cen[m]+rg.normal()*.05,.05,.95); L=H*E*np.clip(rg.normal(.80,.13) if rg.random()<.6 else rg.uniform(.35,.8),.3,.985); q=rg.uniform(1.2,2.4); s=np.linspace(0,1,24); x=(c+r0+(r1-r0)*s**q+.010*np.sin(s*7+rg.uniform(0,6)))*cw; x=np.clip(x,c*cw+14,(c+1)*cw-14); y=s*L; w=rg.uniform(5,9); l=int(np.clip(rg.normal(165,42),70,255))
        for i in range(23): ww=max(1,int(w*(1-.75*s[i]**2))); da.line([(x[i],y[i]),(x[i+1],y[i+1])],fill=255,width=ww); dl.line([(x[i],y[i]),(x[i+1],y[i+1])],fill=l,width=ww+4)
a=np.asarray(al.resize((W,H),Image.BOX)); l=np.asarray(lu.resize((W,H),Image.BOX)); Image.fromarray(np.dstack([l,l,l,a]).astype(np.uint8)).save('pelo.png')
