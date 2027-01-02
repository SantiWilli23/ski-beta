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
def solda(P,pz): _,w=np.unique(np.c_[np.round(P*2e4).astype(int),pz],axis=0,return_inverse=True); return w.ravel()
def normales(P,T,w):
    n=w.max()+1; a,b_,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; f=np.cross(b_-a,c-a); X=np.zeros((n,3))
    for i in range(3): np.add.at(X,w[T[:,i]],f)
    X=X[w]; return X/(np.linalg.norm(X,axis=1,keepdims=True)+1e-12)
def alisa(X,T,w,k):
    n=w.max()+1; Y=np.zeros((n,X.shape[1])); Y[w]=X; E=np.concatenate([w[T[:,[0,1]]],w[T[:,[1,2]]],w[T[:,[2,0]]]])
    for _ in range(k): A=np.zeros_like(Y); c=np.zeros((n,1)); np.add.at(A,E[:,0],Y[E[:,1]]); np.add.at(A,E[:,1],Y[E[:,0]]); np.add.at(c,E[:,0],1); np.add.at(c,E[:,1],1); Y=(Y+A/np.maximum(c,1))/2
    return Y[w]
def sombra(P,N,T,h=.007,R=.13,nr=40):
    lo=P.min(0)-.05; dim=np.ceil((P.max(0)+.05-lo)/h).astype(int); V=np.zeros(dim,bool); rg=np.random.default_rng(1); a,b_,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; k=np.ceil(np.linalg.norm(np.cross(b_-a,c-a),axis=1)/h**2*1.5).astype(int).clip(1,60); t=np.repeat(np.arange(len(T)),k); u=rg.random((len(t),2)); f=u.sum(1)>1; u[f]=1-u[f]; X=a[t]+(b_-a)[t]*u[:,:1]+(c-a)[t]*u[:,1:]; i=((X-lo)/h).astype(int); V[tuple(i.T)]=1
    d=rg.normal(size=(nr,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); oc=np.zeros(len(P)); tot=np.zeros(len(P))
    for e in d:
        co=N @ e; e2=np.where(co[:,None]<0,e-2*co[:,None]*N,e); co=np.abs(co); hit=np.zeros(len(P)); viva=np.ones(len(P),bool)
        for q in np.arange(2.3*h,R,h*.9):
            i=((P+N*h*1.1+e2*q-lo)/h).astype(int); ok=((i>=0)&(i<dim)).all(1); v=np.zeros(len(P),bool); v[ok]=V[tuple(i[ok].T)]; n=v&viva; hit[n]=(1-q/R)**.6; viva&=~v
        oc+=co*hit; tot+=co
    return 1-oc/tot
