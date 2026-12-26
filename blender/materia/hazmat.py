import numpy as np, sys; from PIL import Image
from trazos import hazlo, luz
N=512; r=np.random.default_rng(2)
def blur(a,s): f=np.fft.fftfreq(N)*N; K=np.hypot(f[:,None],f[None,:]); return np.real(np.fft.ifft2(np.fft.fft2(a)*np.exp(-(K/s)**2)))
def n01(a,lo=.5,hi=99.5): p,q=np.percentile(a,[lo,hi]); return np.clip((a-p)/(q-p),0,1)
H=hazlo(seed=8,n=30,lmin=.08,lmax=.26,ang=.3); H=blur(H,120); gx,gy,_=luz(H)
P=np.stack([gx*1.0+.5,gy*1.0+.5,n01(H,0.2,99.8)],-1); print('recorte',(np.abs(gy)>.5).mean())
Image.fromarray((np.clip(P,0,1)*255+.5).astype('uint8')).save('pliegue.webp',quality=92,method=6)
i=np.arange(N); X,Y=np.meshgrid(i,i)
# R: sarga (hilos en diagonal, cada hilo un poco distinto) con cuadrícula ripstop muy leve
T=16; hilo=.5+.5*np.cos(2*np.pi*(X+Y)/T); corte=.5+.5*np.cos(2*np.pi*(X-Y)/T*1.0+np.floor((X+Y)/T)*np.pi)
sar=hilo**.7*(.72+.28*corte); var=np.repeat(np.repeat(r.random((32,32)),16,0),16,1); sar=sar*(.8+.2*blur(var,40))+.07*r.random((N,N)); rip=((X%128<7)|(Y%128<7))*.35; sar=blur(sar+blur(rip,120),170)
# G: cuero, celdas irregulares con surcos
def celdas(n,seed):
    q=np.random.default_rng(seed); c=q.random((n,2))*N; d1=np.full((N,N),9e9); d2=d1.copy()
    for a in c:
        d=np.hypot((X-a[0]+N/2)%N-N/2,((Y-a[1]+N/2)%N-N/2)); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1)
    return d1,d2
a,b=celdas(700,3); cu=np.clip((b-a)/7,0,1)**.6; cu=blur(cu,110)*.8+.2*n01(blur(r.standard_normal((N,N)),30))
# B: piel: poros y líneas finas
a,b=celdas(1500,4); po=1-np.exp(-(a/2.6)**2)*(.5+.5*n01(blur(r.standard_normal((N,N)),14))); li=np.clip((b-a)/5,0,1)**.5; pi=blur(po*.75+li*.25,150)
M=np.stack([n01(sar),n01(cu),n01(pi)],-1); Image.fromarray((M*255+.5).astype('uint8')).save('micro.webp',quality=88,method=6)
import os; print(os.path.getsize('pliegue.webp'),os.path.getsize('micro.webp'))
Image.fromarray((np.hstack([M[...,0],M[...,1],M[...,2]])*255).astype('uint8')).save('v.png')
