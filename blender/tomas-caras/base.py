"""Cabeza de niño: la malla de Nico (con sus gestos) llevada a la forma 3D del retrato con 468 puntos de la cara."""
from gl import *; from com import comp,solda,normales,alisa; from ras import raster as rasU,dilata; from PIL import ImageFilter,ImageDraw
S=.00045; CX,CYP,EY=512.,452.,.205
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda x,c,s:np.exp(-((x-c)/s)**2)
lin=lambda x:np.where(np.asarray(x)<=.04045,np.asarray(x)/12.92,((np.asarray(x)+.055)/1.055)**2.4); slin=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,1)**(1/2.4)-.055)
LU=lambda c:c @ np.array([.2126,.7152,.0722])
def gblur(x,r):
    n=int(r*3)+1; k=np.exp(-.5*(np.arange(-n,n+1)/r)**2); k/=k.sum(); f=lambda v:np.convolve(np.pad(v,n,'edge'),k,'valid'); return np.apply_along_axis(f,1,np.apply_along_axis(f,0,x))
def gb3(x,r): return np.stack([gblur(x[...,c],r) for c in range(x.shape[2])],-1)
def tps3(A,B,lam):
    n=len(A); r=lambda p:np.linalg.norm(p[:,None]-A[None],axis=2); M=np.zeros((n+4,n+4)); M[:n,:n]=r(A)-np.diag(np.broadcast_to(lam,n)); M[:n,n]=1; M[:n,n+1:]=A; M[n,:n]=1; M[n+1:,:n]=A.T; w=np.linalg.solve(M,np.r_[B,np.zeros((4,3))]); return lambda p:np.concatenate([r(q) @ w[:n]+w[n]+q @ w[n+1:] for q in np.array_split(p,max(1,len(p)//3000))])
g=G('/home/claude/ski-beta/models/nico_v1.wasm'); m=g.malla('cuerpo'); P0,UV,T=m['POSITION'],m['TEXCOORD_0'],m['T']; isl,_=comp(P0,T); w_=solda(P0,isl); piel=isl==0
pr=g.j['meshes'][next(x for x in g.j['nodes'] if x.get('name')=='cuerpo')['mesh']]['primitives'][0]; _ns=np.array(next(x for x in g.j['nodes'] if x.get('name')=='cuerpo').get('scale',[1,1,1])); MORF={k:g.acc(t['POSITION'])*_ns for k,t in zip(g.j['meshes'][0]['extras']['targetNames'],pr['targets'])}
d=dict(np.load('lms.npz')); _a,_b=d['Fe'][0][:16].copy(),d['Fe'][1][:16].copy(); _mi=(_a[:,0]+_b[:,0]).mean(); _p=(_a+np.c_[_mi-_b[:,0],_b[:,1]+3.5])/2; d['Fe'][0][:16]=_p; d['Fe'][1][:16]=np.c_[_mi-_p[:,0],_p[:,1]-3.5+1.5]; K=3600; N=d['N'].copy(); F=d['F'].copy()
LAB=dict(us=[61,185,40,39,37,0,267,269,270,409,291],ui=[78,191,80,81,82,13,312,311,310,415,308],li=[78,95,88,178,87,14,317,402,318,324,308],ls=[61,146,91,181,84,17,314,405,321,375,291]); lab=set(sum(LAB.values(),[]))|{76,62,306,292,184,74,73,72,11,302,303,304,408,77,90,180,85,16,315,404,320,307,183,42,41,38,12,268,271,272,407,96,89,179,86,15,316,403,319,325}
lab|={33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,362,382,381,380,374,373,390,249,263,466,388,387,386,385,384,398,130,25,110,24,23,22,26,112,243,190,56,28,27,29,30,247,359,255,339,254,253,252,256,341,463,414,286,258,257,259,260,467}
bord=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
# profundidad de Nico: la de su propia malla
xy=np.c_[450-P0[:,0]*K,500-(P0[:,1]-1.33)*K]; B,M,_=raster(xy,P0[:,2],T[piel[T].all(1)],P0,900,1000); zn=lambda q:B[q[:,1].round().astype(int).clip(0,999),q[:,0].round().astype(int).clip(0,899),2]; mn=lambda q:M[q[:,1].round().astype(int).clip(0,999),q[:,0].round().astype(int).clip(0,899)]
ZF=F[:,2]*S*1.02; ZN=N[:,2]/K*1.0232-740.96/K+(N[:,1]-500)*.0587/K
ids=[i for i in range(468) if i not in lab and mn(N[i:i+1])[0] and abs(zn(N[i:i+1])[0]-ZN[i])<.016]
src=[np.r_[(450-N[i,0])/K,1.33+(500-N[i,1])/K,zn(N[i:i+1])[0]] for i in ids]; tgt=[np.r_[(CX-F[i,0])*S,EY+(CYP-F[i,1])*S,ZF[i]] for i in ids]; lam=[3e-4]*len(ids)
def mas(a,b,zb,l=1e-4):   # puntos puestos a mano: px de Nico, px de la foto y profundidad en la foto
    a=np.array(a,float); z=zn(a); ok=mn(a)
    for p,q,z_,o,zz in zip(a,b,z,ok,np.broadcast_to(zb,len(a))):
        if o: src.append(np.r_[(450-p[0])/K,1.33+(500-p[1])/K,z_]); tgt.append(np.r_[(CX-q[0])*S,EY+(CYP-q[1])*S,zz]); lam.append(l)
zfoto=lambda q:np.array([np.average(ZF[(j:=np.argsort(((F[:,:2]-p)**2).sum(1))[:4])],weights=1/(np.linalg.norm(F[j,:2]-p,axis=1)+3)) for p in np.array(q,float)])
# labios: contorno de arriba, juntura y contorno de abajo
t=np.linspace(0,1,9); ipx=lambda P_,t:np.c_[np.interp(t,np.linspace(0,1,len(P_)),np.array(P_,float)[:,0]),np.interp(t,np.linspace(0,1,len(P_)),np.array(P_,float)[:,1])]
NA=ipx([(345,669),(385,652),(425,637),(450,641),(475,637),(520,651),(565,670)],t); NJ=ipx([(345,669),(400,669),(450,667),(510,669),(565,670)],t); NJ2=NJ+[0,10]; NB=ipx([(345,672),(385,690),(450,707),(520,690),(565,672)],t)
FA=ipx([(400,663),(440,661),(482,657),(512,660),(542,657),(588,660),(630,661)],t); FJ=ipx([(400,663),(452,670),(512,677),(575,671),(630,661)],t); FB=ipx([(400,664),(450,684),(512,698),(578,684),(630,662)],t)
mas(NA[1:-1],FA[1:-1],zfoto(FA[1:-1])); mas(NJ[1:-1],FJ[1:-1],zfoto(FJ[1:-1])-.0005); mas(NJ2[1:-1],FJ[1:-1]+[0,1],zfoto(FJ[1:-1])-.0005); mas(NB[1:-1],FB[1:-1],zfoto(FB[1:-1])); mas(NA[[0,-1]],FA[[0,-1]],zfoto(FA[[0,-1]]))
# párpados
for o in (0,1): mas(d['Ne'][o][:16],d['Fe'][o][:16],zfoto(d['Fe'][o][:16]),2e-4)
src,tgt,lam=map(np.array,(src,tgt,lam)); kz=tgt[:,2].min(); 
# lados, nuca y cuello (van dentro del casco): a escala
sel=np.flatnonzero(piel&(((P0[:,2]>-.105)&(np.abs(P0[:,0])>.072))|(P0[:,2]>-.07)|(P0[:,1]>1.44)))[::37]; am=np.linalg.lstsq(np.c_[N[ids,1],np.ones(len(ids))],F[ids,1],rcond=None)[0]; ya=lambda y:EY+(CYP-((500-(y-1.33)*K)*am[0]+am[1]))*S
ref=np.array([tgt[ids.index(i)][2]-src[ids.index(i)][2]*1.30 for i in (127,356,234,454) if i in ids]); dz=ref.mean() if len(ref) else 0; A2=P0[sel]; B2=np.c_[A2[:,0]*1.235,ya(A2[:,1]),A2[:,2]*1.30+dz]
src=np.r_[src,A2]; tgt=np.r_[tgt,B2]; lam=np.r_[lam,np.full(len(A2),2e-3)]
warp=tps3(src,tgt,lam); P=warp(P0); print('puntos',len(ids),len(src),'error mm',(np.linalg.norm(warp(src[:len(ids)])-tgt[:len(ids)],axis=1)*1e3).round(1).max())
ph=np.c_[CX-P[:,0]/S,CYP-(P[:,1]-EY)/S]
# la piel de niño es lisa: fuera arrugas y ceño de Nico
m4=lambda c,r:np.exp(-(np.abs((ph-c)/r)**4).sum(1)); E=[F[[33,133],:2].mean(0),F[[362,263],:2].mean(0)]; fijo=np.maximum.reduce([m4(E[0]+[0,-3],[64,31]),m4(E[1]+[0,-3],[64,31]),m4([514,677],[122,25]),m4([510,578],[74,38]),(np.abs(P0[:,0])>.084)*1.]); mv=np.where(piel,1-fijo,0.)
def membrana(X,T,w,k,mu):   # alisa solo donde mu=1; los rasgos quedan fijos y hacen de borde
    n_=w.max()+1; Y_=np.zeros((n_,3)); Y_[w]=X; m_=np.zeros(n_); m_[w]=mu; E_=np.concatenate([w[T[:,[0,1]]],w[T[:,[1,2]]],w[T[:,[2,0]]]]); c=np.zeros(n_); np.add.at(c,E_.ravel(),1); ii=np.r_[E_[:,0],E_[:,1]]; jj=np.r_[E_[:,1],E_[:,0]]; f=(m_/np.maximum(c,1))[:,None]
    def paso(Y,l): A=np.stack([np.bincount(ii,Y[jj,q],n_) for q in range(3)],1); return Y+l*(A*f-Y*(m_*(c>0))[:,None])
    for _ in range(k): Y_=paso(paso(Y_,.60),-.585)   # Taubin: saca los bultos sin desinflar
    return Y_[w]
P=membrana(P,T[piel[T].all(1)],w_,700,mv)
zoj=P[np.isin(isl,[29,119]),2].min(); DZ=-.1535-zoj; P[:,2]+=DZ; ph=np.c_[CX-P[:,0]/S,CYP-(P[:,1]-EY)/S]
if __name__=='__main__':
    Nn=normales(P,T,w_); Te=T[~np.isin(isl,[29,119])[T].all(1)]; im=Image.new('RGB',(2400,900)); gr=Image.new('RGB',(8,8),(205,170,150))
    for i,a in enumerate((0,-.7,-1.4)): v,_,_=vista(P,Nn,UV,Te,gr,ang=a,K=3000,W=800,H=900,cy=.19,luz=(.6,.5,-.6)); im.paste(v,(i*800,0))
    im.save('b.jpg',quality=92); print(P.min(0),P.max(0))
