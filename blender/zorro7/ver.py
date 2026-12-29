import numpy as np
from PIL import Image,ImageDraw
def render(parts,az,cen,R,W=520,H=620,ss=2,L=(-.45,.55,-.7),bg=(205,214,228)):
    """parts: [(P,I,colorPorTriangulo 0..1)]; mira hacia -z como el juego"""
    W*=ss;H*=ss; im=Image.new('RGB',(W,H),bg); d=ImageDraw.Draw(im); L=np.array(L)/np.linalg.norm(L); q=[]
    c,s=np.cos(az),np.sin(az); k=H/2/R
    for P,I,C in parts:
        p=P-cen; x=p[:,0]*c+p[:,2]*s; z=-p[:,0]*s+p[:,2]*c; v=np.stack([x,p[:,1],z],1); t=v[I]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        f=np.where(n[:,2]>0,-1,1)[:,None]; back=n[:,2]>0; n=n*f
        sh=.42+.62*np.clip(n@L,0,1)
        q.append((t,np.clip(C*sh[:,None],0,1)))
    t=np.concatenate([a for a,_ in q]); C=np.concatenate([b for _,b in q]); o=np.argsort(-t[:,:,2].mean(1))
    X=W/2-t[:,:,0]*k; Y=H/2-t[:,:,1]*k; C=(np.power(C,1/1.0)*255).astype(int)
    for i in o: d.polygon([(X[i,0],Y[i,0]),(X[i,1],Y[i,1]),(X[i,2],Y[i,2])],fill=tuple(C[i]))
    return im.resize((W//ss,H//ss),Image.LANCZOS)
