"""Esquís, bastones, guantes y botas de Tomás. Va después de ropa.py y antes de enc.cjs.
python equipo.py u|l     lee <u|l>/gltf.json, la matriz del hueso de la muñeca y <u|l>o/ ; deja ahí mismo el cuerpo con guantes y botas nuevas, skiR, poleR y mano (guante abierto de las escenas)"""
import sys, json, struct, numpy as np
from com import *; from ras import *; from PIL import Image, ImageDraw, ImageFont, ImageFilter
LV=sys.argv[1]; U=LV=='u'; O=LV+'o'; n=2048 if U else 1536
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda x,c,s:np.exp(-((x-c)/s)**2)
lin=lambda x:np.where(np.asarray(x)<=.04045,np.asarray(x)/12.92,((np.asarray(x)+.055)/1.055)**2.4); slin=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,1)**(1/2.4)-.055)
def ruido(P,f,s=0,o=3):
    r=np.random.default_rng(s); out=0; amp=1; m=0
    for _ in range(o): D=r.normal(size=(8,3))*f; ph=r.uniform(0,6.28,8); out=out+amp*np.sin(P @ D.T+ph).mean(-1); m+=amp; f*=2; amp*=.55
    return out/m*2
b=open('t1_viejo.wasm' if U else 't1l_viejo.wasm','rb').read(); k=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+k]); bi=b[28+k:]; a=g['accessors'][g['skins'][0]['inverseBindMatrices']]; v=g['bufferViews'][a['bufferView']]
IB=np.frombuffer(bi[v.get('byteOffset',0):v.get('byteOffset',0)+25*64],'<f4').reshape(-1,4,4).transpose(0,2,1).astype(float); BN=[g['nodes'][i]['name'][2:] for i in g['skins'][0]['joints']]; bix={k:i for i,k in enumerate(BN)}
MU=IB[bix['muR']]; MI=np.linalg.inv(MU); h1=lambda P,M:np.c_[P,np.ones(len(P))] @ M.T[:,:3]
B=lee(O); P,N,UV,C,T=B['P'],B['N'],B['UV'],B['C'],B['T']; W=np.zeros((len(P),25))
for i in range(4): np.add.at(W,(np.arange(len(P)),B['J'][:,i]),B['W'][:,i])
Z=np.load(O+'/tex.npy').astype(np.float32)/255; col,nm,mr=Z; iC,iN,iM=json.load(open(O+'/tex.json'))
MET,GOM,PLA,TEL=(.485,.785),(.415,.785),(.275,.785),(.345,.785)   # puntos blancos del atlas: metal, goma, plástico, tela
# ================================================= lo viejo que se va
isl,_=comp(P,T); ab=P.copy(); ab[:,0]=abs(ab[:,0]); L=h1(ab,MU); fuera=np.zeros(isl.max()+1,bool); manga_=(ab[:,0]>.28)&(ab[:,1]<1.12)
anillo=[]
for i in np.unique(isl[(ab[:,1]<.10)&(ab[:,2]>.10)]):   # lo que salía de la fijación vieja
    m=isl==i
    if ab[m,1].max()<.10 and ab[m,2].max()>.1185 and m.sum()<120: fuera[i]=1
for i in np.unique(isl[manga_]):
    m=isl==i
    if not manga_[m].all() or L[m,1].max()>.095: continue
    if L[m][:,0].max()>.060 and L[m,1].min()>0: anillo.append(i)
    else: fuera[i]=1
print('fuera',fuera.sum(),'puños',anillo)
# manga: más angosta al llegar a la mano y terminada dentro del puño
m=manga_&(L[:,1]<.11)&~fuera[isl]; y=L[m,1]; an=np.isin(isl[m],anillo); f=ss(.105,.03,y); q=L[m].copy(); rr=np.hypot(q[:,0],q[:,2])+1e-9; f2_=ss(.088,.064,y); k=np.where(an,.84,1-.10*f+((np.minimum(rr*(1-.10*f),.0485)/rr)-(1-.10*f))*f2_); q[:,0]*=k; q[:,2]*=k; q[:,1]=np.where(an,y,np.where(y<.055,.012+(y+.030)*(.043/.085),y)); q=h1(q,MI); q[:,0]*=np.sign(P[m,0]); P[m]=q
T=T[~fuera[isl[T[:,0]]]]
# ================================================= superficie a partir de una función de distancia (surface nets)
def malla(F,lo,hi,h):
    lo,hi=np.array(lo,float),np.array(hi,float); d=np.ceil((hi-lo)/h).astype(int)+1; ax=[lo[i]+np.arange(d[i])*h for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3); V=np.concatenate([F(G[i:i+200000]) for i in range(0,len(G),200000)]).reshape(d); S=V<0
    c=np.zeros(tuple(d-1)+(3,)); w=np.zeros(tuple(d-1)); cor=[(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]; sl=lambda q:tuple(slice(q[t],d[t]-1+q[t]) for t in range(3))
    for a_ in cor:
        for t in range(3):
            if a_[t]: continue
            b_=list(a_); b_[t]=1; va,vb=V[sl(a_)],V[sl(b_)]; x=(va<0)!=(vb<0); u=np.where(x,va/np.where(x,va-vb,1),0); p=np.array(a_,float)+u[...,None]*np.eye(3)[t]; c+=p*x[...,None]; w+=x
    act=w>0; idx=-np.ones(act.shape,int); idx[act]=np.arange(act.sum()); ce=np.argwhere(act); Q=lo+(ce+c[act]/w[act][:,None])*h; tr=[]
    for t in range(3):
        u_,v_=(t+1)%3,(t+2)%3; sa=[slice(None)]*3; sb=[slice(None)]*3; sa[t]=slice(0,-1); sb[t]=slice(1,None); x=S[tuple(sa)]!=S[tuple(sb)]; e=np.argwhere(x); e=e[(e[:,u_]>0)&(e[:,v_]>0)&(e[:,u_]<d[u_]-1)&(e[:,v_]<d[v_]-1)]; s0=S[tuple(e.T)]; eu,ev=np.eye(3,dtype=int)[u_],np.eye(3,dtype=int)[v_]; i0,i1,i2,i3=[idx[tuple((e-o).T)] for o in (eu+ev,ev,0*ev,eu)]; t1=np.where(s0[:,None],np.c_[i0,i1,i2],np.c_[i0,i2,i1]); t2=np.where(s0[:,None],np.c_[i0,i2,i3],np.c_[i0,i3,i2]); tr+=[t1,t2]
    TT=np.concatenate(tr)
    def gr(Q,e=4e-4): return np.stack([(F(Q+np.eye(3)[t]*e)-F(Q-np.eye(3)[t]*e))/(2*e) for t in range(3)],1)
    for _ in range(3): G_=gr(Q); Q=Q-np.clip(F(Q),-h/2,h/2)[:,None]*G_/np.maximum((G_**2).sum(1,keepdims=True),.2)
    G_=gr(Q,1.2e-3); return Q,G_/(np.linalg.norm(G_,axis=1,keepdims=True)+1e-9),TT
smin=lambda a,b,k:np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)
def caps(p,a,b_,ra,rb):
    a,b_=np.array(a,float),np.array(b_,float); d=b_-a; t=np.clip((p-a) @ d/(d @ d),0,1); q=p-a-t[:,None]*d; return np.linalg.norm(q,axis=1)-(ra+(rb-ra)*t),t,q
def caja(p,c,hf,r): q=np.abs(p-np.array(c))-(np.array(hf)-r); return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
# ================================================= guante. Marco: u = hacia la palma, y = hacia el brazo, z = hacia atrás
ESC=1.10; INC=.224; LD=[.95,1.05,1.0,.84]; ZD=[-.0315,-.0105,.0105,.0305]; RD=[.0146,.0150,.0146,.0134]
def dedo(i,puno):
    if puno:
        R=.0285; c=np.array([.0285,-.069]); A=np.radians(np.linspace(180,357,10)); pts=[(.001,-.050)]+[(c[0]+R*np.cos(t),c[1]+R*np.sin(t)) for t in A]
    else: l=LD[i]; pts=[(.0,-.048),(.0,-.057),(.0015,-.057-.033*l),(.005,-.057-.056*l),(.0105,-.057-.0735*l)]
    return [np.array([u,y_,ZD[i]]) for u,y_ in pts]
def pulgar(puno): return [np.array(q) for q in ([(.006,-.012,-.026),(.024,-.026,-.044),(.052,-.037,-.044),(.068,-.053,-.036)] if puno else [(.010,-.010,-.030),(.014,-.016,-.040),(.014,-.016-.0234,-.040-.0218),(.014,-.016-.0234-.0200,-.040-.0218-.0150)])]
def partes(p,puno):
    """distancias por pieza; en cada dedo también dónde va a lo largo (m) y qué tan hacia la palma mira"""
    q=p.copy(); 
    if puno: q[:,1]=p[:,1]+INC*p[:,2]
    R=[]
    for i in range(5):
        pts=dedo(i,puno) if i<4 else pulgar(puno); r0=RD[i] if i<4 else .0166; best=None; s=0
        for a_,b_ in zip(pts[:-1],pts[1:]):
            l=np.linalg.norm(b_-a_); d,t,w=caps(q,a_,b_,r0*(1-s*.9),r0*(1-(s+l)*.9)); e=(b_-a_)/l; pa=np.array([0,0,1.])
            if i<4: de=np.cross(pa,e); de*=np.sign(de @ (np.array([.0285,-.069,0])-np.array([a_[0],a_[1],0])) or 1) if puno else np.sign(de[0])
            else: de=np.array([.3,-.6,.75]) if puno else np.array([.8,0,.6]); de=de-e*(de @ e); de/=np.linalg.norm(de)
            pl=(w @ de)/(np.linalg.norm(w,axis=1)+1e-9); la=s+t*l
            if best is None: best=[d,la,pl]
            else: m=d<best[0]; best=[smin(best[0],d,.003),np.where(m,la,best[1]),np.where(m,pl,best[2])]
            s+=l
        R.append(best+[s])
    pal=caja(q,(.0015,-.029,-.001),(.0165,.032,.043),.0145); ten=caps(q,(.010,-.006,-.012),(.016,-.034,-.030),.0155,.0150)[0]; hip=caps(q,(.010,-.006,.014),(.013,-.040,.028),.0130,.0120)[0]; pal=smin(smin(pal,ten,.010),hip,.010)
    rr=np.hypot(p[:,0]/1.0,p[:,2]/1.13); rc=np.interp(p[:,1],[-.012,.0,.012,.055],[.027,.0305,.034,.0415]); cu=np.maximum(rr-rc,np.maximum(-.001-p[:,1],p[:,1]-.055)); co=np.maximum(rr-rc-.0024,np.abs(p[:,1]-.0125)-.0085)   # puño y correa
    vel=caja(p,(-.0365,.0125,.006),(.006,.0065,.018),.0025); nud=np.min([caja(q,(-.0163,-.0490,zd),(.0036,.0115,.0084),.0034) for zd in ZD],0)
    return R,pal,cu,co,vel,nud,q
def F(p,puno):
    R,pal,cu,co,vel,nud,_=partes(p,puno); d=R[0][0]
    for i in (1,2,3): d=smin(d,R[i][0],.0028)
    d=smin(d,pal,.007); d=smin(d,R[4][0],.0035); d=smin(d,nud,.0022); d=smin(d,cu,.010); return smin(smin(d,co,.0012),vel,.0010)
PA=dict(am=lin([.86,.60,.07]),am2=lin([.77,.50,.05]),cu=lin([.115,.118,.130]),az=lin([.090,.135,.25]),bl=lin([.86,.86,.84]))
def pinta_guante(p,nn,puno):
    R,pal,cu,co,vel,nud,q=partes(p,puno); D=np.stack([r[0] for r in R]+[pal,cu,co-.0008,vel-.0008,nud-.0006],1); w=D.argmin(1); m=len(p); c=np.tile(PA['am'],(m,1)); H=.00022*np.abs(ruido(p,620,3,2)); ru=np.full(m,.66); in_=np.clip(nn[:,0],-1,1); arr=(ss(.18,.30,in_)); d5=np.where((w==5),arr,0.); cos_=np.zeros(m); col_=np.ones(m)
    for i in range(5):
        r=R[i]; mk=w==i; s=r[1]; pl=r[2]; d5=np.where(mk,ss(.20,.30,pl),d5); cos_=np.where(mk,gs(pl,.24,.055),cos_); jt=[.033,.058] if i<4 else [.026,.046]
        if puno and i<4: jt=[.030,.060,.086]
        for j in jt: z=gs(s,j,.0016)*mk; H-=.0011*z; col_*=1-.30*z; H+=.0006*gs(s,j+.005,.003)*mk+.0006*gs(s,j-.005,.003)*mk
        H+=.0009*mk*ss(-.1,-.6,pl)*gs((s-(jt[0]/2+.004)),0,.011)     # acolchado del dorso de cada dedo
        pu=mk*ss(r[3]-.014,r[3]-.008,s); col_*=1-.22*pu
    cos_=np.where(w==5,gs(in_,.22,.05),cos_); c=c*(1-d5)[:,None]+PA['cu']*d5[:,None]; ru=np.where(d5>.5,.80,ru); H-=.0010*cos_; col_*=1-.45*cos_
    dor=(w==5)&(nn[:,0]<-.35); 
    for zl in (-.021,.0,.021): z=gs(q[:,2],zl,.0013)*dor*ss(-.008,-.014,q[:,1]); H-=.0009*z; col_*=1-.35*z        # costuras del dorso
    est=lambda y0,z0,R0:(lambda a,r:r-R0*(.62+.38*np.cos(5*a))) (np.arctan2(q[:,2]-z0,q[:,1]-y0),np.hypot(q[:,2]-z0,q[:,1]-y0))
    nd=w==9; c[nd]=PA['az']; ru=np.where(nd,.58,ru); H+=nd*.0006*(np.abs(np.mod(q[:,2]*1e3+40,8.)-4)/4-.5)
    cf=w==6; c[cf]=PA['az']; ru=np.where(cf,.78,ru); H+=cf*.0008*np.sin(p[:,1]*1300)*ss(.022,.026,p[:,1]); z=cf*ss(.0018,.0010,abs(p[:,1]-.0485)); c=c*(1-z)[:,None]+PA['am']*z[:,None]
    st=(w==7); c[st]=PA['cu']*.55; ru=np.where(st,.84,ru); vl=(w==8); c[vl]=PA['az']*.8; z=vl*ss(.0012,.0004,np.hypot(p[:,1]-.0125,p[:,2]-.006)-.0046*(.62+.38*np.cos(5*np.arctan2(p[:,2]-.006,p[:,1]-.0125)))); c=c*(1-z)[:,None]+PA['bl']*z[:,None]
    des=.5+.5*ruido(p,70,9); col_*=.86+.22*des; ru=np.clip(ru+.10*(des-.5),.45,.92); return c*col_[:,None],H,ru
# ================================================= cartas: cada triángulo mira a uno de seis lados; el color sale de la posición, así no se ven los cortes
class Hoja:
    def __init__(s): s.x,s.y,s.h=1691,4,0
    def pon(s,w,h):
        if s.x+w>2044: s.x=1691; s.y+=s.h+5; s.h=0
        assert s.x+w<=2044,w; r=(s.x,s.y); s.x+=w+5; s.h=max(s.h,h); assert s.y+s.h<1536,(s.y,s.h); return r
HO=Hoja(); ESC_G,ESC_B=840,690
def cartas(Q,Tq,esc,orden=((0,1),(0,-1),(2,-1),(2,1),(1,1),(1,-1)),giro=()):
    f=np.cross(Q[Tq[:,1]]-Q[Tq[:,0]],Q[Tq[:,2]]-Q[Tq[:,0]]); ax=np.abs(f).argmax(1); sg=np.where(f[np.arange(len(f)),ax]<0,-1,1); ids=[]; uv=[]; Tn=np.zeros_like(Tq); o=0
    # cada trozo conectado que mira al mismo lado lleva su propia carta: así la palma y las puntas de los dedos no comparten dibujo
    lab=ax*2+(sg>0); _,w_=np.unique(np.round(Q*2e4).astype(int),axis=0,return_inverse=True); w_=w_.ravel(); E=np.sort(np.concatenate([w_[Tq[:,[0,1]]],w_[Tq[:,[1,2]]],w_[Tq[:,[2,0]]]]),1); tt=np.tile(np.arange(len(Tq)),3); o_=np.lexsort(E.T); E,tt=E[o_],tt[o_]; ig=(E[1:]==E[:-1]).all(1); ve=np.c_[tt[1:][ig],tt[:-1][ig]]
    fn_=f/(np.linalg.norm(f,axis=1,keepdims=True)+1e-12)
    for _ in range(6):
        vo=np.zeros((len(Tq),6)); np.add.at(vo,(ve[:,0],lab[ve[:,1]]),1); np.add.at(vo,(ve[:,1],lab[ve[:,0]]),1); mir=np.stack([fn_[:,0]*-1,fn_[:,0],fn_[:,1]*-1,fn_[:,1],fn_[:,2]*-1,fn_[:,2]],1); vo[mir<.30]=-1; vo[np.arange(len(Tq)),lab]+=.5; lab=vo.argmax(1)
    mir=np.stack([-fn_[:,0],fn_[:,0],-fn_[:,1],fn_[:,1],-fn_[:,2],fn_[:,2]],1)
    def grupos():
        gr=np.arange(len(Tq)); vv=ve[lab[ve[:,0]]==lab[ve[:,1]]]
        while True:
            m_=np.minimum(gr[vv[:,0]],gr[vv[:,1]]); g2_=gr.copy(); np.minimum.at(g2_,vv[:,0],m_); np.minimum.at(g2_,vv[:,1],m_); g2_=g2_[g2_]
            if (g2_==gr).all(): return gr
            gr=g2_
    for paso in range(8):   # los pedacitos se juntan con el vecino
        gr=grupos(); cam=0; k_,c_=np.unique(gr,return_counts=True)
        for i_ in k_[c_<(len(Tq)//90)]:
            m=gr==i_; bo=ve[m[ve[:,0]]!=m[ve[:,1]]]; fu=np.where(m[bo[:,0]],bo[:,1],bo[:,0])
            if not len(fu): continue
            cu=np.bincount(lab[fu],minlength=6).astype(float)*(mir[m].mean(0)>.12)*(mir[m].min(0)>-.35)
            if cu.max()>0 and cu.argmax()!=lab[np.flatnonzero(m)[0]]: lab[m]=cu.argmax(); cam+=1
        if not cam: break
    gr=grupos()
    ids_=np.unique(gr); tam=[]
    for i_ in ids_:
        m=gr==i_; a_=lab[i_]//2; u_,v_=[(2,1),(0,2),(0,1)][a_]; q=Q[np.unique(Tq[m])]; tam.append(np.ptp(q[:,v_] if (a_,2*(lab[i_]%2)-1) not in giro else q[:,u_]))
    print('cartas',len(ids_))
    for i_ in ids_[np.argsort(-np.array(tam))]:
        m=gr==i_; a_=lab[i_]//2; s_=2*(lab[i_]%2)-1
        us,inv=np.unique(Tq[m],return_inverse=True); q=Q[us]; u_,v_=[(2,1),(0,2),(0,1)][a_]
        if (a_,s_) in giro: u_,v_=v_,u_
        e=np.c_[q[:,u_],-q[:,v_]]; lo=e.min(0); w,h=np.ceil((e.max(0)-lo)*esc).astype(int)+2; x0,y0=HO.pon(w,h); ids.append(us); uv.append((np.array([x0+1,y0+1])+(e-lo)*esc)/2048); Tn[m]=inv.reshape(-1,3)+o; o+=len(us)
    return np.concatenate(ids),np.concatenate(uv),Tn
def hornea(Q,Nq,UVq,Tq,pinta,Q0=None):
    global col,nm,mr
    X,Ma,It=raster(UVq,Tq,np.c_[Q if Q0 is None else Q0,Nq],n); q=X[Ma].astype(float); nn=q[:,3:]/(np.linalg.norm(q[:,3:],axis=1,keepdims=True)+1e-9); co,H,ru=pinta(q[:,:3],nn); Hi=np.zeros((n,n),np.float32); Hi[Ma]=H; Hi=dilata(Hi,Ma,4); gy,gx=np.gradient(Hi.astype(np.float64)); ii=It[Ma]
    e1,e2=Q[Tq[:,1]]-Q[Tq[:,0]],Q[Tq[:,2]]-Q[Tq[:,0]]; u1,u2=(UVq[Tq[:,1]]-UVq[Tq[:,0]])*n,(UVq[Tq[:,2]]-UVq[Tq[:,0]])*n; de=u1[:,0]*u2[:,1]-u2[:,0]*u1[:,1]; de=np.where(abs(de)<1e-9,1e-9,de); lu=np.linalg.norm((e1*u2[:,1:]-e2*u1[:,1:])/de[:,None],axis=1).clip(2e-4); lv=np.linalg.norm((e2*u1[:,:1]-e1*u2[:,:1])/de[:,None],axis=1).clip(2e-4)
    a_=np.clip(gx[Ma]/lu[ii],-1.4,1.4); b2=np.clip(gy[Ma]/lv[ii],-1.4,1.4); v=np.c_[-a_,b2,np.ones(len(a_))]; v/=np.linalg.norm(v,axis=1,keepdims=True)
    def mete(Zt,val): z=np.zeros((n,n,3),np.float32); z[Ma]=val; z=dilata(z,Ma,4); M2=Ma.copy(); 
    nueva=[]
    for val in (slin(np.clip(co,0,1)),v*.5+.5,np.c_[np.ones(len(ru)),ru,np.zeros(len(ru))]): z=np.zeros((n,n,3),np.float32); z[Ma]=val; nueva.append(z)
    M2=Ma.copy()
    for _ in range(4): M2|=np.roll(M2,1,0)|np.roll(M2,-1,0)|np.roll(M2,1,1)|np.roll(M2,-1,1)
    for Zt,z in zip((col,nm,mr),nueva): z=dilata(z,Ma,4); Zt[M2]=z[M2]
x0=int(1545*n/2048); col[:int(1540*n/2048),x0:]=(.2,.2,.22); nm[:int(1540*n/2048),x0:]=(.5,.5,1); mr[:int(1540*n/2048),x0:]=(1,.7,0)
h=.0027 if U else .0044
hechos={}
for puno in (True,False):
    Q,Nq,Tq=malla(lambda p:F(p,puno),(-.046,-.150,-.085) if not puno else (-.046,-.125,-.072),(.040,.060,.062) if not puno else (.096,.060,.062),h); ids,uvq,Tn=cartas(Q,Tq,ESC_G); Q,Nq=Q[ids],Nq[ids]; hornea(Q,Nq,uvq,Tn,lambda p,nn:pinta_guante(p,nn,puno)); hechos[puno]=(Q*ESC,Nq,uvq,Tn); print('guante','puño' if puno else 'abierto',len(Q),len(Tn))
def suma(Q,Nq,uvq,Cq,Wq,Tq):
    global P,N,UV,C,W,T
    o=len(P); P=np.r_[P,Q]; N=np.r_[N,Nq]; UV=np.r_[UV,uvq]; C=np.r_[C,Cq]; W=np.r_[W,Wq]; T=np.r_[T,Tq+o]; return np.arange(o,o+len(Q))
Q,Nq,uvq,Tn=hechos[True]; loc=Q*np.array([-1,1,1]); nl=Nq*np.array([-1,1,1]); Tm=Tn[:,::-1]; bp=h1(loc,MI); bn=nl @ MI[:3,:3].T; nuevos=[]
for s in (1,-1):
    Wq=np.zeros((len(Q),25)); e=ss(.015,.055,loc[:,1]); S='R' if s>0 else 'L'; Wq[:,bix['mu'+S]]=1-.55*e; Wq[:,bix['el'+S]]=.55*e; nuevos.append(suma(bp*np.array([s,1,1]),bn*np.array([s,1,1]),uvq,np.full((len(Q),4),255.),Wq,Tm if s>0 else Tn))
# ================================================= botas: cáscara con pintura propia, correas negras y hebillas de metal
isl,_=comp(P,T); esP=np.abs(UV-np.array(PLA)).max(1)<.004; esM=np.abs(UV-np.array(MET)).max(1)<.004; esB=np.abs(UV-np.array(GOM)).max(1)<.004; baj=P[:,1]<.40; cas=np.zeros(len(P),bool); raya=np.zeros(len(P),bool); corr=np.zeros(len(P),bool)
for i in np.unique(isl[baj&esP]):
    m=isl==i
    if not (esP[m].all() and baj[m].all()): continue
    c=np.median(C[m],0)
    if c[0]>70 and c[1]>60: cas|=m
    elif c[0]>c[2]*1.5: corr|=m
    elif c.max()<25: raya|=m
print('bota: cáscara',cas.sum(),'correas',corr.sum(),'raya',raya.sum())
C[corr,:3]=np.clip(C[corr,:3].max(1,keepdims=True)/105,.25,1)*np.array([20,21,25]); m=baj&esM; C[m,:3]=np.clip(C[m,:3]*2.3,0,215)
mt=cas[T].all(1); Ty=T[mt]; us=np.unique(Ty); r=-np.ones(len(P),int); r[us]=np.arange(len(us)); der=P[us,0]>0
ao=np.clip(C[us,:3].max(1)/np.percentile(C[us,:3].max(1),88),.30,1)**.75
def pinta_bota(p,nn):
    x=p[:,0]-.1455; y,z=p[:,1],p[:,2]; m=len(p); c=np.tile(lin([.80,.82,.845]),(m,1)); H=.00010*ruido(p,300,41,2); ru=np.full(m,.34); ton=np.ones(m)
    bc=-.108-.55*np.clip(y-.030,-.02,.10)+.20*x**2*30; pu=ss(.0015,-.0015,z-bc); bt=.072+.45*np.clip(y-.02,0,.2); ta=ss(-.0015,.0015,z-bt)*ss(.118,.115,y); su=ss(.0295,.0280,y); gr=np.clip(pu+ta+su,0,1); H-=.0016*gs(z-bc,0,.0014)+.0016*gs(z-bt,0,.0014)*(y<.118)+.0010*gs(y,.029,.0012); H+=.0006*gr
    c=c*(1-gr)[:,None]+lin([.17,.18,.205])*gr[:,None]; ru=np.where(gr>.5,.47,ru)
    H-=gr*.0010*(np.abs(np.mod(z+y*.4,.009)-.0045)<.0009)*(pu>.5)*(nn[:,1]>.2)                                            # puntera ranurada
    ft=(1-gr); lado=np.abs(nn[:,0])>.45; out=x>0
    rj=ft*ss(.0012,-.0012,np.abs(y-(.052+.10*(z+.02)))-.0042)*lado*ss(-.10,-.094,z)*ss(.060,.054,z); rj*=0 if raya.any() else 1
    am=ft*ss(.0010,-.0010,np.abs(y-(.066+.10*(z+.02)))-.0016)*lado*ss(-.098,-.092,z)*ss(.066,.060,z); c=c*(1-am)[:,None]+lin([.86,.60,.07])*am[:,None]
    pn=ft*ss(.0015,-.0015,np.abs(z-(.030-.28*(y-.14)))-.026)*ss(.145,.149,y)*lado; c=c*(1-pn)[:,None]+lin([.090,.135,.25])*pn[:,None]; H-=.0009*gs(np.abs(z-(.030-.28*(y-.14)))-.026,0,.0013)*lado*ss(.145,.149,y)*ft; H+=.0007*pn*np.sin(y*900)*(y<.20)
    ce=(.030-.28*(.222-.14),.222); a_=np.arctan2(z-ce[0],y-ce[1]); rr=np.hypot(z-ce[0],y-ce[1]); es=pn*ss(.0006,-.0006,rr-.0165*(.66+.34*np.cos(5*a_)))*out; c=c*(1-es)[:,None]+lin([.88,.64,.10])*es[:,None]
    for y0,inc in ((.150,.25),(.118,-.35)): H-=.0012*gs(y-(y0+inc*(z+.01)),0,.0015)*ft*lado; ton*=1-.28*gs(y-(y0+inc*(z+.01)),0,.0016)*ft*lado
    pv=np.hypot(z-.016,y-.110); H+=.0014*ss(.0125,.0110,pv)*lado-.0010*gs(pv,.0062,.0012)*lado; z_=ss(.0125,.0115,pv)*lado*ft; c=c*(1-z_)[:,None]+lin([.17,.18,.205])*z_[:,None]
    ra=np.abs(ruido(p*np.array([1,6,.8]),85,51,2)); sc=ss(.035,.0,ra)*ss(.2,.7,ruido(p,22,52))*ss(.16,.05,y); ton*=1-.30*sc; H-=.0003*sc; ru=ru+.22*sc     # rayones
    mg=.5+.5*ruido(p,20,53); ton*=.90+.12*mg; ru=np.clip(ru+.10*(mg-.5),.2,.9); nv=ss(.55,.85,.5+.5*ruido(p,75,54))*(ss(.055,.018,y)*.75+.55*ss(.5,.9,nn[:,1])*ss(.12,.06,y)); c=c*(ton*(1-nv))[:,None]+nv[:,None]*lin([.86,.89,.94]); ru=ru*(1-nv)+.85*nv; return c,H,ru
Qb=P[us].copy(); Qb[:,0]=abs(Qb[:,0]); Nb=N[us].copy(); Nb[~der,0]*=-1; Tb=r[Ty]; td=der[Tb[:,0]]; fn=np.cross(Qb[Tb[:,1]]-Qb[Tb[:,0]],Qb[Tb[:,2]]-Qb[Tb[:,0]]); inv=(fn*Nb[Tb[:,0]]).sum(1)<0; Td=np.where(inv[:,None],Tb[:,::-1],Tb)
ids,uvb,Tn=cartas(Qb,Td,ESC_B,giro=((1,1),(1,-1))); dd=np.ones(len(td),bool); hornea(Qb[ids],Nb[ids],uvb,Tn[dd],pinta_bota); Tn=np.where(inv[:,None],Tn[:,::-1],Tn); T=T[~mt]; cc=np.full((len(ids),4),255.); cc[:,:3]=255*ao[ids][:,None]; suma(P[us][ids],N[us][ids],uvb,cc,W[us][ids],Tn)
# ================================================= sombra propia de los guantes
import com
ao=com.sombra(P,N,T,h=.005,R=.06)
for q in nuevos: f=np.clip(ao[q]/np.percentile(ao[q],75),0,1); C[q,:3]=255*(1-(1-f)*.75)[:,None]
Q,Nq,uvq,Tn=hechos[False]; f=com.sombra(Q,Nq,Tn,h=.004,R=.05); f=np.clip(f/np.percentile(f,75),0,1); MANO=(Q*np.array([-1,1,1]),Nq*np.array([-1,1,1]),uvq,np.c_[np.repeat((255*(1-(1-f)*.7))[:,None],3,1),np.full(len(Q),255.)],Tn[:,::-1])
# ================================================= piezas duras: cajas redondeadas y tubos
class Pieza:
    def __init__(s): s.q=[[],[],[],[],[]]; s.o=0
    def mas(s,Q,Nq,uv,c,Tq): Q=np.asarray(Q,float); m=len(Q); s.q[0].append(Q); s.q[1].append(Nq); s.q[2].append(np.broadcast_to(uv,(m,2))); s.q[3].append(np.broadcast_to(np.r_[np.asarray(c,float),255.] if np.ndim(c)==1 else c,(m,4))); s.q[4].append(Tq+s.o); s.o+=m
    def caja(s,c,hf,r,color,uv,rot=(0,0,0),conv=None):
        k=5; hf=np.array(hf,float); r=min(r,hf.min()*.98); 
        for a_ in range(3):
            for sg in (-1,1):
                u_,v_=(a_+1)%3,(a_+2)%3; e=lambda H:np.r_[-H,-H+r*.45,-H+r,H-r,H-r*.45,H]; gu,gv=np.meshgrid(e(hf[u_]),e(hf[v_]),indexing='ij'); q=np.zeros((36,3)); q[:,a_]=sg*hf[a_]; q[:,u_]=gu.ravel(); q[:,v_]=gv.ravel(); i_=np.clip(q,-(hf-r),hf-r); d=q-i_; d/=np.linalg.norm(d,axis=1,keepdims=True); q=i_+d*r
                if conv is not None: q=conv(q)
                cx,cy,cz=np.cos(rot); sx,sy,sz=np.sin(rot); Rm=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]) @ np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]) @ np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); i,j=np.meshgrid(np.arange(5),np.arange(5),indexing='ij'); v0=(i*6+j).ravel(); t=np.r_[np.c_[v0,v0+6,v0+1],np.c_[v0+1,v0+6,v0+7]]; t=t if sg>0 else t[:,::-1]; s.mas(q @ Rm.T+np.array(c),d @ Rm.T,uv,color,t)
    def tubo(s,pts,rs,color,uv,nl=14,aplasta=1.,cols=None):
        pts=np.array(pts,float); rs=np.broadcast_to(rs,len(pts)); m=len(pts); tg=np.gradient(pts,axis=0); l_=np.linalg.norm(tg,axis=1,keepdims=True); z_=np.flatnonzero(l_[:,0]<1e-7); tg[z_]=pts[np.minimum(z_+1,m-1)]-pts[z_]; tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-12; up=np.array([0,0,1.]) if abs(tg[0][2])<.8 else np.array([1,0,0.]); A=np.cross(tg,up); A/=np.linalg.norm(A,axis=1,keepdims=True)+1e-12; B_=np.cross(tg,A); th=np.linspace(0,2*np.pi,nl,endpoint=False); ce,se=np.cos(th),np.sin(th)*aplasta; d=A[:,None]*ce[None,:,None]+B_[:,None]*se[None,:,None]; Q=pts[:,None]+d*rs[:,None,None]; dr=np.gradient(rs)/np.maximum(np.linalg.norm(np.gradient(pts,axis=0),axis=1),1e-6); nn=d-tg[:,None]*dr[:,None,None]; nn/=np.linalg.norm(nn,axis=2,keepdims=True)+1e-12; i,j=np.meshgrid(np.arange(m-1),np.arange(nl),indexing='ij'); a_=(i*nl+j).ravel(); b_=(i*nl+(j+1)%nl).ravel(); t=np.r_[np.c_[a_,b_,a_+nl],np.c_[b_,b_+nl,a_+nl]]; qf=Q.reshape(-1,3); fn=np.cross(qf[t[0,1]]-qf[t[0,0]],qf[t[0,2]]-qf[t[0,0]]); t=t if fn @ nn.reshape(-1,3)[t[0,0]]>0 else t[:,::-1]; s.mas(qf,nn.reshape(-1,3),uv,np.array(color) if cols is None else np.c_[np.repeat(np.array(cols,float),nl,0),np.full(m*nl,255.)],t)
    def tapa(s,c,nor,r,color,uv,nl=14): nor=np.array(nor,float); th=np.linspace(0,2*np.pi,nl,endpoint=False); A=np.cross(nor,[0,0,1.] if abs(nor[2])<.8 else [1,0,0.]); A/=np.linalg.norm(A); B_=np.cross(nor,A); Q=np.r_[[c],np.array(c)+r*(np.cos(th)[:,None]*A+np.sin(th)[:,None]*B_)]; s.mas(Q,np.tile(nor,(nl+1,1)),uv,color,np.c_[np.zeros(nl,int),1+np.arange(nl),1+(np.arange(nl)+1)%nl])
    def fin(s): return [np.concatenate(x) for x in s.q]
NE,GR,RO,AM,PLT=(5,5,7),(24,26,31),(140,9,6),(185,92,4),(205,210,218)
# ---- esquí: -z es la punta; el origen queda 20,5 cm delante del tobillo
ski=Pieza(); Z0,Z1=-.656,.736; m=72 if U else 44; z=np.r_[np.linspace(Z0,Z0+.16,m//3,endpoint=False),np.linspace(Z0+.16,Z1,m-m//3)]; u=(z-Z0)/(Z1-Z0)
an=np.interp(z,[Z0+.10,-.25,.10,.45,Z1-.05],[.0585,.0480,.0430,.0470,.0535]); an=np.convolve(np.pad(an,3,'edge'),np.ones(7)/7,'valid'); e=np.clip((z-Z0)/.10,0,1); an=an*np.sqrt(np.clip(1-(1-e)**2.6,0,1)).clip(.10); e=np.clip((Z1-z)/.030,0,1); an=an*np.sqrt(np.clip(1-(1-e)**2.2,0,1)).clip(.45)
yb=.088*np.clip((-.40-z)/(.256),0,1)**2.1+.016*np.clip((z-.58)/.156,0,1)**2+.0035*np.exp(-((z-.17)/.28)**2); gr_=np.interp(z,[Z0,Z0+.10,-.20,.02,.33,.55,Z1],[.0055,.0075,.0120,.0180,.0180,.0120,.0070])
perf=[(-1,0),(-1,.13),(-.985,.14),(-.94,.70),(-.84,1.0),(-.28,1.035),(.28,1.035),(.84,1.0),(.94,.70),(.985,.14),(1,.13),(1,0)]; G_=np.stack([np.stack([an*a_,yb+gr_*b_,z],1) for a_,b_ in perf],1)     # m × 12 × 3
def banda(k0,k1,uv,color,uvp=None,arriba=False):
    a_,b_=G_[:,k0:k1+1],np.arange(k1-k0+1); w=k1-k0+1; Q=a_.reshape(-1,3); dz=np.gradient(a_,axis=0); dx=np.gradient(a_,axis=1); nn=np.cross(dz,dx).reshape(-1,3); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12; i,j=np.meshgrid(np.arange(len(z)-1),np.arange(w-1),indexing='ij'); v0=(i*w+j).ravel(); t=np.r_[np.c_[v0,v0+w,v0+1],np.c_[v0+1,v0+w,v0+w+1]]; ce=np.c_[np.zeros(len(Q)),np.repeat(yb+gr_*.4,w),Q[:,2]]; s_=np.sign(((Q-ce)*nn).sum()); nn=nn*s_; f=np.cross(Q[t[:,1]]-Q[t[:,0]],Q[t[:,2]]-Q[t[:,0]]); t=t if (f*nn[t[:,0]]).sum()>0 else t[:,::-1]; ski.mas(Q,nn,uv if uvp is None else uvp(Q),color,t)
X0,WS,Y0,HS=1555,130,5,1522; uvs=lambda Q:np.c_[X0+2+(Q[:,0]/.0595*.5+.5)*(WS-4),Y0+2+(Q[:,2]-Z0)/(Z1-Z0)*(HS-4)]/2048
banda(3,8,None,(255,255,255),uvs); banda(2,3,GOM,RO); banda(8,9,GOM,RO); banda(0,2,MET,(190,195,205)); banda(9,11,MET,(190,195,205))
Q=np.stack([G_[:,0],G_[:,11]],1).reshape(-1,3); i=np.arange(len(z)-1)*2; t=np.r_[np.c_[i,i+1,i+2],np.c_[i+1,i+3,i+2]]; fn=np.cross(Q[t[0,1]]-Q[t[0,0]],Q[t[0,2]]-Q[t[0,0]]); t=t if fn[1]<0 else t[:,::-1]; ski.mas(Q,np.tile([0,-1.,0],(len(Q),1)),GOM,NE,t)
for s_,ix in ((-1,0),(1,len(z)-1)): q=G_[ix]; nn=np.tile([0,0,float(s_)],(12,1)); t=np.array([(0,k,k+1) for k in range(1,11)]); fn=np.cross(q[t[3,1]]-q[t[3,0]],q[t[3,2]]-q[t[3,0]]); t=t if fn[2]*s_>0 else t[:,::-1]; ski.mas(q,nn,MET,(150,155,165),t)
ys=lambda zz:np.interp(zz,z,yb+gr_)
# fijación: placa, puntera con alas, talonera con palanca y frenos. La bota va de z=.013 (punta) a .339 (talón)
ski.caja((0,ys(.17)+.0035,.165),(.034,.0055,.215),.004,GR,GOM); ski.caja((0,ys(.17)+.0085,.075),(.030,.0025,.040),.002,PLT,MET); ski.caja((0,ys(.17)+.0080,.300),(.030,.0035,.045),.003,NE,GOM)
ski.caja((0,.046,-.030),(.029,.016,.040),.011,NE,PLA,conv=lambda q:q*np.array([1,1,1])+np.c_[0*q[:,0],-.35*np.clip(-q[:,2],0,1)*(q[:,1]>0),0*q[:,0]]); ski.caja((0,.060,-.018),(.019,.0055,.026),.005,RO,PLA,rot=(-.16,0,0)); ski.caja((0,.0655,-.030),(.006,.0016,.010),.0014,PLT,MET,rot=(-.16,0,0))
for s_ in (-1,1): ski.caja((s_*.033,.048,.012),(.0075,.0105,.021),.006,NE,PLA,rot=(0,s_*.30,0)); ski.caja((s_*.0405,.048,.014),(.0016,.006,.012),.0014,RO,PLA,rot=(0,s_*.30,0))
ski.tubo([(0,.043,-.060),(0,.043,-.082)],[.0135,.0125],NE,PLA); ski.tapa((0,.043,-.082),(0,0,-1),.0125,PLT,MET)
ski.caja((0,.030,.385),(.027,.0085,.065),.005,GR,PLA); ski.caja((0,.056,.372),(.024,.026,.026),.012,NE,PLA); ski.caja((0,.060,.345),(.019,.010,.010),.005,NE,PLA); ski.caja((0,.088,.398),(.013,.0055,.040),.005,RO,PLA,rot=(-.42,0,0)); ski.caja((0,.066,.3985),(.0165,.012,.0035),.003,PLT,MET,rot=(-.10,0,0)); ski.caja((0,.034,.440),(.010,.009,.016),.005,NE,PLA)
for s_ in (-1,1): ski.tubo([(s_*.030,.030,.245),(s_*.044,.030,.262),(s_*.047,.026,.320),(s_*.047,.021,.385)],[.0028]*4,PLT,MET,8); ski.caja((s_*.047,.019,.398),(.0055,.0040,.026),.0035,NE,PLA)
ss_=3 if U else 3; im=Image.new('RGB',(WS*ss_,HS*ss_),(18,30,62)); d=ImageDraw.Draw(im); W_,H_=im.size; pz=lambda zz:(zz-Z0)/(Z1-Z0)*H_; A_,R_,V_,B__,NG=(219,160,26),(186,26,20),(232,234,236),(18,30,62),(13,15,20)
def franja(z0,z1,c,inc=.030): d.polygon([(0,pz(z0)),(W_,pz(z0+inc)),(W_,pz(z1+inc)),(0,pz(z1))],fill=c)
franja(-.70,-.475,R_); franja(-.475,-.462,V_); franja(-.452,-.445,A_); franja(-.20,-.19,A_); franja(-.18,-.10,R_); franja(-.09,-.084,V_); franja(.44,.447,V_); franja(.457,.535,R_); franja(.545,.555,A_); franja(.66,.78,R_); franja(.645,.652,V_)
for k in range(9): franja(.565+.008*k,.5665+.008*k,(34,54,104))
est=lambda cx,cy,r,c:d.polygon([(cx+r*(1 if i%2==0 else .42)*np.sin(i*np.pi/5),cy-r*(1 if i%2==0 else .42)*np.cos(i*np.pi/5)) for i in range(10)],fill=c)
est(W_/2,pz(-.545),W_*.27,V_); est(W_/2,pz(.60),W_*.20,A_)
ft=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf',int(W_*.66)); tx=Image.new('L',(int(ft.getlength('TOMÁS'))+40,int(W_*1.0)),0); ImageDraw.Draw(tx).text((20,int(W_*.06)),'TOMÁS',font=ft,fill=255); tx=tx.rotate(90,expand=True); im.paste(V_,(int((W_-tx.size[0])/2),int(pz(-.432)+ (pz(-.205)-pz(-.432)-tx.size[1])/2)),tx)
d.rectangle((0,0,W_*.035,H_),fill=NG); d.rectangle((W_*.965,0,W_,H_),fill=NG)
w_,h_=int(WS*n/2048),int(HS*n/2048); gz=np.asarray(im.resize((w_,h_),Image.LANCZOS)).astype(float)/255; yy,xx=np.mgrid[0:h_,0:w_]; pp=np.c_[(xx.ravel()/w_-.5)*.119,np.zeros(w_*h_),Z0+yy.ravel()/h_*(Z1-Z0)]; co=lin(gz.reshape(-1,3)); zz=pp[:,2]
ra=np.abs(ruido(pp*np.array([2.2,1,.35]),120,61,2)); sc=ss(.030,0,ra)*ss(.1,.7,ruido(pp,14,62)); ng=np.abs(pp[:,0])>.050; sc=sc*(1+1.2*ng); nv=ss(.58,.80,.5+.5*ruido(pp*np.array([1,1,.6]),48,63,4))*(.30+.55*gs(zz,-.02,.10)+.55*gs(zz,.47,.10)+.35*ss(-.5,-.62,zz)); nv=np.clip(nv,0,.92); co=co*(1-.28*sc.clip(0,1))[:,None]; co=co*(1-nv)[:,None]+nv[:,None]*lin([.87,.90,.95]); ru=np.clip(.27+.25*sc+.08*ruido(pp,9,64),.16,.6)*(1-nv)+.86*nv
H=(.0007*nv-.00010*sc).reshape(h_,w_); gy,gx=np.gradient(H); e=.119/w_; v=np.stack([-gx/e,gy/e,np.ones_like(gx)],-1); v/=np.linalg.norm(v,axis=2,keepdims=True); x_,y_=int(X0*n/2048),int(Y0*n/2048); s_=(slice(y_,y_+h_),slice(x_,x_+w_)); col[s_]=slin(np.clip(co,0,1)).reshape(h_,w_,3); nm[s_]=v*.5+.5; mr[s_]=np.stack([np.ones_like(gx),ru.reshape(h_,w_),np.zeros_like(gx)],-1)
# ---- bastón: y=0 es el centro de la mano, baja hasta -0,845
po=Pieza(); nl=16 if U else 10; AZ=(6,10,31); ps=[(-.070,.0112),(-.066,.0138),(-.048,.0128),(-.036,.0139),(-.024,.0128),(-.012,.0139),(.0,.0128),(.012,.0139),(.024,.0128),(.040,.0136),(.052,.0140),(.055,.0195),(.060,.0212),(.070,.0208),(.078,.0165),(.082,.0060)]
po.tubo([(0,y,0) for y,_ in ps],[r for _,r in ps],NE,GOM,nl); po.tubo([(0,y,0) for y in (.0715,.0740,.0785,.0830)],[.0195,.0200,.0165,.0010],RO,PLA,nl)
cañ=[(-.066,AZ),(-.16,AZ),(-.161,AM),(-.166,AM),(-.167,AZ),(-.240,AZ),(-.241,AM),(-.330,AM),(-.331,PLT),(-.336,PLT),(-.337,AZ),(-.60,AZ),(-.601,RO),(-.625,RO),(-.626,AZ),(-.790,AZ)]; po.tubo([(0,y,0) for y,_ in cañ],[.0082+.0022*(y+.066)/.724 for y,_ in cañ],AZ,PLA,nl,cols=[c for _,c in cañ])
po.tubo([(0,y,0) for y in (-.735,-.742,-.752,-.756,-.752)],[.0085,.018,.0335,.0345,.0300],NE,GOM,nl+4); po.tubo([(0,y,0) for y in (-.775,-.790,-.800)],[.0085,.0085,.0062],GR,PLA,nl); po.tubo([(0,y,0) for y in (-.800,-.835,-.845)],[.0052,.0045,.0008],PLT,MET,nl)
for i in range(4): a_=i*np.pi/2+.4; po.caja((.021*np.cos(a_),-.7535,.021*np.sin(a_)),(.0125,.0022,.0026),.0018,GR,GOM,rot=(0,-a_,0))
# ================================================= salida
uo=np.unique(T); r=-np.ones(len(P),int); r[uo]=np.arange(len(uo)); T=r[T]; W4=np.argsort(-W,1)[:,:4]; ww=np.take_along_axis(W,W4,1); ww/=ww.sum(1,keepdims=True)
for k,X_ in (('POSITION',P),('NORMAL',N),('TEXCOORD_0',UV),('COLOR_0',C),('JOINTS_0',W4),('WEIGHTS_0',ww)): X_[uo].astype('<f4').tofile(f'{O}/cuerpo_{k}.bin')
T.astype('<u4').tofile(f'{O}/cuerpo_T.bin'); print('cuerpo',len(uo),len(T))
for nom,q in (('skiR',ski.fin()),('poleR',po.fin()),('mano',MANO)):
    for k,X_ in zip(('POSITION','NORMAL','TEXCOORD_0','COLOR_0'),q): np.asarray(X_).astype('<f4').tofile(f'{O}/{nom}_{k}.bin')
    q[4].astype('<u4').tofile(f'{O}/{nom}_T.bin'); print(nom,len(q[0]),len(q[4]))
sv=lambda Zt,k,q,s=n:Image.fromarray((Zt*255+.5).clip(0,255).astype(np.uint8)).resize((s,s),Image.LANCZOS if s!=n else 0).save(f'{O}/img{k}.webp',quality=q,method=6)
sv(col,iC,88 if U else 83); sv(nm,iN,90 if U else 86); sv(mr,iM,74,n//2)
