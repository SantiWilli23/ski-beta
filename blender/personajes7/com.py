import numpy as np, json
def lee(d,m='cuerpo'):
    f=lambda k,n,t='<f4':np.fromfile(f'{d}/{m}_{k}.bin',t).reshape(-1,n).astype(float if t=='<f4' else int)
    o=dict(P=f('POSITION',3),N=f('NORMAL',3),UV=f('TEXCOORD_0',2),C=f('COLOR_0',4),T=f('T',3,'<u4'))
    if m=='cuerpo': o['J']=f('JOINTS_0',4).astype(int); o['W']=f('WEIGHTS_0',4)
    return o
def comp(P,T):   # islas uniendo vértices en el mismo lugar
    _,w=np.unique(np.round(P*1e4).astype(int),axis=0,return_inverse=True); w=w.ravel(); n=w.max()+1; p=np.arange(n); E=np.concatenate([w[T[:,[0,1]]],w[T[:,[1,2]]]])
    while True:
        m=np.minimum(p[E[:,0]],p[E[:,1]]); q=p.copy(); np.minimum.at(q,E[:,0],m); np.minimum.at(q,E[:,1],m); q=q[q]
        if (q==p).all(): break
        p=q
    _,l=np.unique(p[w],return_inverse=True); return l.ravel(),w
