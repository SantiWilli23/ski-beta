import numpy as np
def raster(UV,T,A,n):
    """rasteriza triángulos en el atlas n×n. A = atributos por vértice (m). Devuelve imagen (n,n,m), máscara e índice de triángulo"""
    O=np.zeros((n,n,A.shape[1]),np.float32); I=-np.ones((n,n),np.int32); U=UV*n-.5
    a,b,c=U[T[:,0]],U[T[:,1]],U[T[:,2]]; lo=np.floor(np.minimum(np.minimum(a,b),c)).astype(int).clip(0,n-1); hi=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int).clip(0,n-1)
    for t in range(len(T)):
        x0,y0=lo[t]; x1,y1=hi[t]; gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); d=(b[t,0]-a[t,0])*(c[t,1]-a[t,1])-(c[t,0]-a[t,0])*(b[t,1]-a[t,1])
        if abs(d)<1e-9: continue
        w1=((gx-a[t,0])*(c[t,1]-a[t,1])-(c[t,0]-a[t,0])*(gy-a[t,1]))/d; w2=((b[t,0]-a[t,0])*(gy-a[t,1])-(gx-a[t,0])*(b[t,1]-a[t,1]))/d; e=.02; m=(w1>=-e)&(w2>=-e)&(w1+w2<=1+e)
        if not m.any(): continue
        w1,w2,ix,iy=w1[m],w2[m],gx[m],gy[m]; O[iy,ix]=A[T[t,0]]*(1-w1-w2)[:,None]+A[T[t,1]]*w1[:,None]+A[T[t,2]]*w2[:,None]; I[iy,ix]=t
    return O,I>=0,I
def dilata(X,M,k=6):   # estira los bordes para que el filtrado no traiga fondo
    X=X.copy(); M=M.copy()
    for _ in range(k):
        S=np.zeros_like(X); c=np.zeros(M.shape,np.float32)
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            m=np.roll(M,(dy,dx),(0,1)); S+=np.roll(X,(dy,dx),(0,1))*(m[...,None] if X.ndim>2 else m); c+=m
        q=(~M)&(c>0); X[q]=S[q]/(c[q][:,None] if X.ndim>2 else c[q]); M|=q
    return X
