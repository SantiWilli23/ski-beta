import numpy as np
from PIL import Image
f=lambda n,k:np.fromfile(f'eq_{n}.f32',np.float32).reshape(-1,k)
P=f('position',3);N=f('normal',3);U=f('uv',2);C=f('color',np.fromfile('eq_color.f32',np.float32).size//len(P))[:,:3]; I=np.fromfile('eq_i.u32',np.uint32).reshape(-1,3).astype(int)
def comp():
    _,q=np.unique(np.round(P,5),axis=0,return_inverse=True);q=q.ravel();lab=np.arange(q.max()+1);t=q[I]
    while 1:
        m=lab[t].min(1);l=lab.copy();[np.minimum.at(l,t[:,k],m) for k in range(3)];l=l[l]
        if (l==lab).all():break
        lab=l
    return np.unique(lab[q],return_inverse=True)[1]
if __name__=='__main__':
    im=np.asarray(Image.open('eq_map.png').convert('RGB'),float)/255; h,w=im.shape[:2]; T=im[np.clip((U[:,1]*h).astype(int),0,h-1),np.clip((U[:,0]*w).astype(int),0,w-1)]*C
    L=comp()
    for k in range(L.max()+1):
        m=L==k; print(k,m.sum(),P[m].min(0).round(3),P[m].max(0).round(3),(T[m].mean(0)*255).astype(int))
