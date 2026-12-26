# pliegues trazados uno a uno: cresta marcada, un lado empinado y otro tendido, puntas que se pierden; baldosa de 0,5 m que se repite sin borde
import numpy as np, sys
from PIL import Image
def hazlo(N=512, L=.5, n=46, seed=5, ang=.38, lmin=.05, lmax=.20):
    r=np.random.default_rng(seed); g=(np.arange(N)+.5)/N*L; X,Y=np.meshgrid(g,g); H=np.zeros((N,N))
    pts=[]
    for i in range(n):
        # reparto parejo (mejor candidato)
        b=None
        for _ in range(12):
            c=r.random(2)*L; d=min([np.hypot(*[(c[k]-p[k]+L/2)%L-L/2 for k in(0,1)]) for p in pts] or [1]); 
            if b is None or d>b[0]: b=(d,c)
        c=b[1]; pts.append(c)
        ln=lmin+(lmax-lmin)*r.random()**1.6; a=r.normal(0,ang); k=r.normal(0,3.2); amp=.0022*(.35+r.random()**1.5)*(ln/.12)**.5; w1=.0035+.004*r.random(); w2=.010+.014*r.random()
        if r.random()<.5: w1,w2=w2,w1
        dx=(X-c[0]+L/2)%L-L/2; dy=(Y-c[1]+L/2)%L-L/2; u=dx*np.cos(a)+dy*np.sin(a); v=-dx*np.sin(a)+dy*np.cos(a)-k*(u*u)+.0025*np.sin(u*55+i)
        t=np.clip(1-(u/(ln/2))**2,0,1)**1.3; w=np.where(v>0,w1,w2)*(.55+.45*t); q=np.sqrt((v/w)**2+.12)-.12**.5
        h=amp*t*np.exp(-q); H=np.sqrt(H**2+h**2)+.35*np.minimum(H,h)
    f=np.fft.fftfreq(N,L/N); K=np.hypot(f[:,None]*1.0,f[None,:]*1.5); nz=np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((N,N)))*np.exp(-(K/9)**2))); H+=nz/nz.std()*.0004
    return H
def luz(H,L=.5):
    N=len(H); d=L/N; gx=(np.roll(H,-1,1)-np.roll(H,1,1))/2/d; gy=(np.roll(H,-1,0)-np.roll(H,1,0))/2/d; l=np.sqrt(gx**2+gy**2+1); return gx,gy,(-.4*gx+.6*gy+.69)/l
if __name__=='__main__':
    o=[]
    for s,k in ((5,dict(n=46)),(8,dict(n=30,lmin=.08,lmax=.26,ang=.3)),(11,dict(n=70,lmin=.03,lmax=.16,ang=.5))):
        H=hazlo(seed=s,**k); gx,gy,sh=luz(H); print(np.abs(gx).mean(),np.abs(gy).mean(),np.abs(gy).max(),H.max()); o.append(sh)
    Image.fromarray((np.clip(np.hstack(o),0,1)*255).astype('uint8')).save('v.png')
