import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
from glb import load
TX=2048
M,IM,_=load(os.environ.get('SKI','/home/claude/ski-beta')+'/models/'+('nico_v1b' if os.environ.get('LV')=='l' else 'nico_v1')+'.wasm'); D=M['cuerpo']; P0=D['POSITION'].astype(float); UV=D['TEXCOORD_0'].astype(float); TI=D['I']; MO={k:v.astype(float) for k,v in D['M'].items()}; VC=D['COLOR_0'][:,:3]; BA=D['_MASC'][:,0]
OR=np.asarray(IM[0].convert('RGB').resize((TX,TX))).astype(np.float32)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
_,WE=np.unique(np.round(P0,5),axis=0,return_inverse=True); WE=WE.ravel()
def normales(P,I=TI,we=WE):
    n=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); A=np.zeros((we.max()+1,3)); [np.add.at(A,we[I[:,k]],n) for k in range(3)]; N=A[we]; return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def fblur(a,s):
    if s<=0: return a
    h,w=a.shape; fy=np.fft.fftfreq(h)[:,None]; fx=np.fft.rfftfreq(w)[None]; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*s*s*(fx*fx+fy*fy)),s=a.shape).astype(np.float32)
def raster():
    f='ras.npy'
    if os.path.exists(f): return np.load(f)
    A=np.c_[P0,normales(P0),BA].astype(np.float32); B=np.zeros((TX,TX,7),np.float32); c=np.zeros((TX,TX),bool); q=UV[TI]*TX
    for t in range(len(TI)):
        a,b,d=q[t]; x0,y0=np.maximum(np.floor(q[t].min(0)-1),0).astype(int); x1,y1=np.minimum(np.ceil(q[t].max(0)+1),TX-1).astype(int); e=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
        if abs(e)<1e-9: continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]; xx=xx+.5; yy=yy+.5; w0=((b[1]-d[1])*(xx-d[0])+(d[0]-b[0])*(yy-d[1]))/e; w1=((d[1]-a[1])*(xx-d[0])+(a[0]-d[0])*(yy-d[1]))/e; w2=1-w0-w1; m=(w0>-.06)&(w1>-.06)&(w2>-.06)
        if m.any(): ys,xs=np.nonzero(m); B[ys+y0,xs+x0]=np.stack([w0[m],w1[m],w2[m]],1)@A[TI[t]]; c[ys+y0,xs+x0]=1
    np.save(f,np.dstack([B,c])); return np.dstack([B,c])
R=raster(); X,Y,Z=R[...,0],R[...,1],R[...,2]; NZ=R[...,5]; COV=R[...,7]>0
EOF=None
