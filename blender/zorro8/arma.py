# python3 arma.py u|l salida.wasm   Zorro persona: cuerpo (traje de carrera), cara con huesos y gestos, casco y ojo en un solo archivo
import numpy as np, json, sys, io, struct, os
from PIL import Image
L,OUT,ID=sys.argv[1:4]; U_=L=='u'; D=os.environ.get('DATOS','/home/claude/m/d')+'/'; rng=np.random.default_rng(44)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nv=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9); gg=lambda x,c,a:np.exp(-((x-c)/a)**2)
S=dict(np.load(f'cz{ID}_{L}.npz')); K=1.25*.88/.76; OF=np.array([0,-1.250*K+.045,.088*K]); hd=lambda p:p*K+OF   # de la cabeza de MakeHuman a la cabeza del muñeco (grupo hd, escala 0,76)
P=S['P']; DT=S['DIE']&(S['UV'][:,0]<.5); P[DT&S['arriba']]+=(0,-.0042,.0015); P[DT&~S['arriba']]+=(0,-.0010,.0015); N=S['N']; UV=S['UV']; T=S['I']; C=S['C'][:,:3]; n=len(P); ME={k[2:]:S[k].astype(float) for k in S if k[:2]=='m_'}
# el ojo va aparte: gira
ojo=S['ojo']; T=T[~S['OJO'][T].any(1)]
# ---- pelo, cuello de tela y borde del casco (en el mismo espacio de la cabeza)
Cc=np.array([0,1.388,-.112]); Rr=np.array([.0885,.098,.110]); nor=lambda p:nv((p-Cc)/Rr**2)
def sobre(k): return Cc+nv(rng.normal(size=(k,3)))*Rr
X=dict(P=[],N=[],C=[],T=[],w=[],h=[]); nb=[0]
def mas(p,nn,c,t,w=None,h=0): X['P'].append(p);X['N'].append(nn);X['C'].append(np.broadcast_to(c,p.shape));X['T'].append(t+nb[0]);X['w'].append(np.zeros(len(p)) if w is None else w);X['h'].append(np.full(len(p),h));nb[0]+=len(p)
PEL={'1':((58,24,12),(142,66,32)),'2':((54,24,13),(132,64,34)),'3':((74,30,14),(168,80,38))}[{'4':'3','z':'3','n':'3'}.get(ID,ID)]; NF,LF={'1':(620,.62),'2':(460,.34),'3':(900,1.0)}[{'4':'3','z':'3','n':'3'}.get(ID,ID)]
def crece(p,d,L_,ancho,grosor,flujo,seg,lev,tieso,g,h,punta=1.0):
    k_=len(p); Q=[p+nor(p)*.001]; q=Q[0].copy(); d=nv(d); L_=np.broadcast_to(L_,(k_,)); lev=np.broadcast_to(lev,(k_,))
    for k in range(1,seg+1):
        t=k/seg; f=flujo(q,t); d=nv(d*tieso+f*(1-tieso)+np.array([0,-1,0])*g*t); q=q+d*(L_/seg)[:,None]; e=(q-Cc)/Rr; r=np.linalg.norm(e,axis=1); m=1+(lev*np.sin(np.pi*min(1,t+.12))**.7+.002)/.095; q=np.where((r<m)[:,None],Cc+(q-Cc)/r[:,None]*m[:,None],q)
        rr=np.hypot(q[:,0],q[:,2]+.075); b=(q[:,1]<1.30)&(rr<.070); q[:,0]=np.where(b,q[:,0]/rr*.070,q[:,0]); q[:,2]=np.where(b,(q[:,2]+.075)/rr*.070-.075,q[:,2]); Q.append(q.copy())
    Q=np.stack(Q,1); Tn=nv(np.gradient(Q,axis=1)); NN=nor(Q.reshape(-1,3)).reshape(Q.shape); NN=nv(NN-Tn*(NN*Tn).sum(-1,keepdims=True)); B=np.cross(Tn,NN); t=np.linspace(0,1,seg+1)
    w=(np.clip(t/.10+.45,0,1)*np.clip((1-t)/.55,0,1)**.75)[None,:,None]*np.broadcast_to(ancho,(k_,))[:,None,None]; al=(np.clip((1-t)/.6,0,1)**.7)[None,:,None]*grosor
    V=np.stack([Q-B*w,Q+NN*al,Q+B*w],2); nn=np.stack([nv(NN-B*.8),NN,nv(NN+B*.8)],2); tono=rng.uniform(.72,1.18,k_)[:,None,None]; lr=rng.random(k_)[:,None,None]; c0,c1=[np.array(c)/255. for c in PEL]; mz=np.clip(t[None,:,None]*.55+lr*.45,0,1)[...,None]; c=np.broadcast_to((c0*(1-mz)+c1*mz)*tono[...,None],(k_,seg+1,3,3)).copy(); c[:,:,(0,2)]*=.66; c*=(.55+.45*np.clip(t/.25,0,1))[None,:,None,None]
    a=(np.arange(k_)[:,None]*(seg+1)*3+np.arange(seg)[None]*3).ravel(); I=np.concatenate([np.stack([a+j,a+j+1,a+j+3],1) for j in (0,1)]+[np.stack([a+j+1,a+j+4,a+j+3],1) for j in (0,1)])
    mas(V.reshape(-1,3),nn.reshape(-1,3),np.clip(np.power(c,2.2),0,1).reshape(-1,3),I,np.broadcast_to((t**1.4)[None,:,None],(k_,seg+1,3)).ravel(),h)
def linea(P):
    x,y,z=P.T; fr=1.439-.45*np.clip(abs(x)-.050,0,1); az=np.where(z<-.150,fr,1.375); az=np.where((z>=-.140)&(z<-.118),1.352,az); az=np.where(z>=-.07,1.315,az); return y>az
raiz=lambda k,ex:(lambda P:P[linea(P)&ex(P)])(sobre(k))
F=raiz(90000,lambda P:(P[:,2]<-.164)&(P[:,1]>1.440)&(P[:,1]<1.462)&(P[:,0]<.049))[:NF if U_ else 90]; k=np.clip(F[:,0]/.05,-1,1); cl=np.sin(F[:,0]*230+1.3)*.35+.12*np.sin(F[:,0]*610); a_=1 if U_ else 2.0
crece(F,nv(np.stack([.45+cl,np.full(len(F),-.15),np.full(len(F),-.8)],-1))+rng.normal(0,.12,F.shape),LF*rng.uniform(.032,.066,len(F))*np.where(k>0,1-.50*k,1-.1*k),rng.uniform(.0005,.0013,len(F))*a_,.0011*a_**.5,lambda q,t:nv(np.stack([.85+cl*1.2,-.85+0*cl,-.12+0*cl],-1)),6 if U_ else 3,.004+rng.uniform(0,.005,len(F)),.72,.28,1)
Z=raiz(40000,lambda P:(P[:,1]<1.342)&(P[:,2]>-.085))[:520 if U_ else 80]
crece(Z,np.tile([0,-1,.12],(len(Z),1))+rng.normal(0,.14,Z.shape),rng.uniform(.026,.048,len(Z)),rng.uniform(.0009,.0017,len(Z))*a_,.0011*a_**.5,lambda q,t:nv(np.stack([q[:,0]*2,-1+0*q[:,0],.25+0*q[:,0]],-1)),4 if U_ else 2,.007,.8,.25,2)
# base de pelo bajo el casco: que no asome piel en la nuca ni en la frente
th=np.linspace(.35,np.pi*.80,22 if U_ else 12); ph=np.linspace(0,2*np.pi,44 if U_ else 24); A,B=np.meshgrid(th,ph,indexing='ij'); v=np.stack([np.sin(A)*np.sin(B),np.cos(A),np.sin(A)*np.cos(B)],-1).reshape(-1,3); q=Cc+v*Rr*.985; m_=len(ph); a=(np.arange(len(th)-1)[:,None]*m_+np.arange(m_-1)[None]).ravel(); I=np.concatenate([np.stack([a,a+m_,a+1],1),np.stack([a+1,a+m_,a+m_+1],1)]); ok=linea(q-np.array([0,.004,0])); mas(q,nor(q),np.power(np.array(PEL[0])*.75/255,2.2),I[ok[I].all(1)])
# cuello de tela pegado a la mandíbula
nn_,mm_=(64,12) if U_ else (32,7); th=np.linspace(0,2*np.pi,nn_); fre=-np.cos(th); u_=np.clip((.96-fre)/.52,0,1); u_=u_*u_*(3-2*u_); alto=1.246+(.008 if ID=='n' else .002)+.094*u_; H=P[(P[:,1]>1.20)&(P[:,1]<1.36)&~S['OJO']&~S['DIE']&~S['BOC']]; ha=np.arctan2(H[:,0],H[:,2]+.070); hr=np.hypot(H[:,0],H[:,2]+.070); R_=[]
for j in range(mm_):
    v=j/(mm_-1); y=1.120+(alto-1.120)*v; f_=1-.22*np.clip((v-.55)/.45,0,1)**1.5; pl=1+.012*np.sin(v*22+2*np.sin(th)); r=np.stack([np.sin(th)*.092*f_*pl,y,-.070+np.cos(th)*.086*f_*pl],1)
    if v>.6:
        z=[]
        for i in range(nn_-1): c_=(abs((ha-np.arctan2(r[i,0],r[i,2]+.070)+np.pi)%(2*np.pi)-np.pi)<.12)&(abs(H[:,1]-r[i,1])<.010); z.append(np.clip(hr[c_].max()+(.0110+.006*abs(r[i,0])/.05 if ID=='n' else .0080+.005*abs(r[i,0])/.05),.056,.094) if c_.any() else np.hypot(r[i,0],r[i,2]+.070))
        z=np.array(z); z=sum(np.roll(z,k)*w for k,w in zip((-1,0,1),(.25,.5,.25))); w=np.clip((v-.62)/.33,0,1); w=w*w*(3-2*w); r0=np.hypot(r[:,0],r[:,2]+.070); f2=(1-w)+w*np.r_[z,z[:1]]/r0; r[:,0]*=f2; r[:,2]=-.070+(r[:,2]+.070)*f2
    R_.append(r)
q=np.concatenate(R_); a=(np.arange(mm_-1)[:,None]*nn_+np.arange(nn_-1)[None]).ravel(); mas(q,nv(np.stack([q[:,0]/.07**2,0*q[:,0],(q[:,2]+.074)/.066**2],1)),np.power(np.array((52,44,66))/255,2.2),np.concatenate([np.stack([a,a+1,a+nn_],1),np.stack([a+1,a+nn_+1,a+nn_],1)]),w=np.concatenate([ss(-.05,.6,fre)*ss(.40,.85,j/(mm_-1))*.95 for j in range(mm_)]),h=3)
xP=hd(np.concatenate(X['P'])); xN=np.concatenate(X['N']); xC=np.concatenate(X['C']); xT=np.concatenate(X['T']); xw=np.concatenate(X['w']); xh=np.concatenate(X['h'])
# casco: el que Zorro ya usa, sin orejas; al 88 % y un poco más arriba
import eq
def comps(P,I):
    _,q=np.unique(np.round(P,5),axis=0,return_inverse=True); q=q.ravel(); lab=np.arange(q.max()+1); t=q[I]
    while 1:
        m=lab[t].min(1); l=lab.copy(); [np.minimum.at(l,t[:,k],m) for k in range(3)]; l=l[l]
        if (l==lab).all(): return np.unique(lab[q],return_inverse=True)[1]
        lab=l
if U_: eP,eN,eU,eC,eI=eq.P,eq.N,eq.U,eq.C,eq.I
else: g=lambda k,c:np.fromfile(D+f'zorro_v3l__head__{k}.f32',np.float32).reshape(-1,c); eP,eN,eU,eC=g('position',3),g('normal',3),g('uv',2),g('color',4)[:,:3]; eI=np.fromfile(D+'zorro_v3l__head__I.u32',np.uint32).reshape(-1,3).astype(int)
if eC.max()>2: eC=eC/255
lab=comps(eP,eI); CP={}
for k in range(lab.max()+1): m=lab==k; CP[k]=(m.sum(),eP[m].min(0).round(3),eP[m].max(0).round(3))
if not U_: print(CP)
def tipo(k):   # 0 cáscara y correa, 1 borde blanco, 2 lente, -1 mechón del zorro
    c,a,b=CP[k]; 
    if b[2]<-.14 and b[0]-a[0]<.06 and a[1]>.30 and b[1]<.37: return -1
    if a[1]<.099 and b[0]<.165 and b[1]<.36: return 1
    if b[0]<.137 and a[1]>.36 and b[2]<-.10: return 2
    return 0
ti=np.array([tipo(k) for k in range(lab.max()+1)])[lab]; print('casco piezas',{t:int((ti==t).sum()) for t in (-1,0,1,2)})
def saca(m): r=np.cumsum(m)-1; return eP[m]*.88+np.array([0,.045,0]),eN[m],eU[m],eC[m],r[eI[m[eI].all(1)]]
CAS=saca(ti==0); LEN=saca(ti==2); BOR=saca(ti==1)
# ---- una sola malla de cara
b0=len(xP); xP=np.r_[xP,BOR[0]]; xN=np.r_[xN,BOR[1]]; xC=np.r_[xC,np.full((len(BOR[0]),3),.62)]; xT=np.r_[xT,BOR[4]+b0]; xw=np.r_[xw,np.zeros(len(BOR[0]))]; xh=np.r_[xh,np.full(len(BOR[0]),4)]
Q=hd(P); nt=n+len(xP); e_=hd(ojo[:3]); er=ojo[3]*K; M={k:np.r_[v*K,np.zeros((len(xP),3))] for k,v in ME.items()}; W={}; Bn={}; par={}
fuera=np.r_[np.zeros(n,bool),np.ones(len(xP),bool)]; PT=np.r_[Q,xP]; pr=np.r_[S['P0'],np.zeros((len(xP),3))]
def hu(k,p,pa): Bn[k]=np.array(p,float); par[k]=pa
hu('cabeza',(0,0,0),None); rot=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
peso=lambda J,d:np.clip((J*d).sum(1)/np.maximum((J*J).sum(1),1e-10),0,1)
for k in ['cabeza','mandibula','labioS','labioI','comisuraR','comisuraL','cejaR','cejaL','entreR','entreL','parpadoR','parpadoL','ojeraR','ojeraL','cacheteR','cacheteL','fleco','nuca']: W[k]=np.zeros(nt)
# mandíbula: gira en la articulación, delante de la oreja; cuánto la sigue cada punto sale del gesto de susto del modelo
AB=-.30; piv=hd(np.array([0,1.338,-.112]))[1:]; an=AB; hu('mandibula',(0,*piv),'cabeza'); pc=np.array([0,*piv]); Jm=(PT-pc)@rot(an).T+pc-PT; su=np.r_[S['su'],np.zeros((len(xP),3))]*K; dm=np.linalg.norm(su,axis=1); J2=(PT-pc)@rot(-.36).T+pc-PT; wj=np.clip(dm/np.maximum(np.linalg.norm(J2,axis=1),1e-6),0,1); wj*=1-ss(1.293,1.305,pr[:,1])*(~np.r_[S['BOC']|S['DIE'],fuera[n:]]); DT=S['DIE']&(UV[:,0]<.5); lb=~S['BOC']&~S['DIE']&(abs(S['P0'][:,0])<.012)&(S['P0'][:,1]>1.276)&(S['P0'][:,1]<1.284)&(S['P0'][:,2]<-.19); wl_=float(wj[:n][lb].mean()); print('labio de abajo',lb.sum(),round(wl_,2)); wj[np.r_[DT&~S['arriba'],fuera[n:]*False]]=wl_*1.75; wj[np.r_[DT&S['arriba'],fuera[n:]*False]]=0; wj[fuera]=0; wj[n:]=xw*(xh==3)
op=np.zeros((nt,3)); ang={}; RES={}; xs=np.where(pr[:,0]>=0,1,-1)
for s,sd in (('R',1),('L',-1)):
    e=e_*[sd,1,1]; d=M['bl'+s]; r=PT-e; l=np.linalg.norm(d,axis=1); q=r+d; a0=np.arctan2(r[:,1],-r[:,2]); a1=np.arctan2(q[:,1],-q[:,2]); da=a1-a0; f=(l>2e-4)&(r[:,2]<er*.2)&(np.linalg.norm(r,axis=1)<er*1.5); ab=np.degrees(np.percentile(da[f&(da<0)],3)); su=np.degrees(np.percentile(da[f&(da>0)],97)) if (f&(da>0)).any() else 3.; ang[s]=(ab,su)
    for nm,g,m in (('parpado',ab,da<0),('ojera',su,da>0)):
        J=r@rot(np.radians(g)).T-r; wt=peso(J,d)*(l>1e-5)*m*ss(er*1.9,er*1.3,np.linalg.norm(r,axis=1)); W[nm+s]=wt; hu(nm+s,e,'cabeza'); d=d-wt[:,None]*J
    RES['bl'+s]=d
print('parpados',ang)
dy=np.percentile(M['bu'][:,1][M['bu'][:,1]>1e-4],97); wb=np.clip(M['bu'][:,1]/dy,0,1); inn=ss(.040,.020,abs(pr[:,0]))
for s,sd in (('R',1),('L',-1)):
    m=np.clip(.5+sd*pr[:,0]/.008,0,1); W['ceja'+s]=wb*(1-inn)*m; W['entre'+s]=wb*inn*m; hu('ceja'+s,hd(np.array([sd*.045,1.40,-.185])),'cabeza'); hu('entre'+s,hd(np.array([sd*.018,1.395,-.20])),'cabeza')
sk=~fuera&~np.r_[S['DIE']|S['BOC']|S['OJO']|S['PEL'],fuera[n:]]; x,y,z=pr.T; ad=ss(-.13,-.165,z)*sk; li=gg(x,0,.022)*gg(y,1.279,.0080)*ad; W['labioI']=wj*li; W['mandibula']=wj*(1-li)
lib=np.clip(1-wj-sum(W[k] for k in W if k[:4] in('parp','ojer','ceja','entr')),0,1); ls=gg(x,0,.020)*gg(y,1.2945,.0080)*ad; W['labioS']=lib*ls; lib=lib*(1-ls)
for s,sd in (('R',1),('L',-1)): c=gg(x,sd*.0245,.010)*gg(y,1.2865,.011)*ad; W['comisura'+s]=lib*c; lib=lib*(1-c)
for s,sd in (('R',1),('L',-1)): c=gg(x,sd*.046,.020)*gg(y,1.325,.020)*ss(-.10,-.15,z)*sk; W['cachete'+s]=lib*c*.9; lib=lib*(1-c*.9)
hu('labioS',hd(np.array([0,1.2945,-.215])),'cabeza'); hu('labioI',hd(np.array([0,1.279,-.213])),'mandibula')
for s,sd in (('R',1),('L',-1)): hu('comisura'+s,hd(np.array([sd*.0245,1.2865,-.205])),'cabeza'); hu('cachete'+s,hd(np.array([sd*.046,1.325,-.19])),'cabeza')
W['fleco'][n:]=xw*(xh==1); W['nuca'][n:]=xw*(xh==2); lib[n:]-=W['fleco'][n:]+W['nuca'][n:]; hu('fleco',hd(np.array([0,1.45,-.17])),'cabeza'); hu('nuca',hd(np.array([0,1.34,-.03])),'cabeza')
if 0: pass
W['cabeza']=np.clip(lib,0,1); nom=list(W); A=np.stack([W[k] for k in nom],1); idx=np.argsort(-A,1)[:,:4]; val=np.take_along_axis(A,idx,1); val/=val.sum(1,keepdims=True); idx[val<.004]=0; val[val<.004]=0; val/=val.sum(1,keepdims=True); v8=np.floor(val*255+.5); v8[:,0]+=255-v8.sum(1)
MF={k:{'op':op}.get(k,RES.get(k,M[k])) for k in ['sm','sad','pk','gr','sk','bd','bw','blR','blL','sq','wi']}; print('resto mm',{k:round(float(np.linalg.norm(d,axis=1).max())*1e3,1) for k,d in MF.items()})
for s,sd in (('R',1),('L',-1)):   # el párpado cerrado no se mete en el ojo
    e=e_*[sd,1,1]; r=PT-e; q=PT.copy()
    for nm,g in (('parpado',ang[s][0]),('ojera',ang[s][1])): q=q+W[nm+s][:,None]*(r@rot(np.radians(g)).T-r)
    q=q+MF['bl'+s]; v_=q-e; l=np.linalg.norm(v_,axis=1); m=(W['parpado'+s]>.15)&(v_[:,2]<-er*.15)&(l<er*1.05)&(l>er*.6); MF['bl'+s]=MF['bl'+s].copy(); MF['bl'+s][m]+=v_[m]*((er*1.05/l[m])-1)[:,None]
FP,FN,FU,FC=PT,np.r_[N,xN],np.r_[UV,np.tile([.93,.93],(len(xP),1))],np.r_[C,xC]; FT=np.r_[T,xT+n]
# ojo: esfera con el iris al frente (-z)
u,v=(24,14) if U_ else (14,9); A,B=np.meshgrid(np.linspace(0,np.pi*.62,v),np.linspace(0,2*np.pi,u+1),indexing='ij'); oN=d=np.stack([np.sin(A)*np.cos(B),np.sin(A)*np.sin(B),-np.cos(A)],-1).reshape(-1,3); oP=d*er*.985; cu=(266+144.5)/2048; cv=(1751+144.5)/2048; rad=np.minimum(np.hypot(d[:,0],d[:,1]),.985)*np.where(d[:,2]>0,0,1)+np.where(d[:,2]>0,.985,0); az=np.arctan2(d[:,1],d[:,0]); esc=144/2048
oU=np.c_[cu+np.cos(az)*rad*esc,cv-np.sin(az)*rad*esc]; a=(np.arange(v-1)[:,None]*(u+1)+np.arange(u)[None]).ravel(); oT=np.concatenate([np.stack([a,a+1,a+u+1],1),np.stack([a+1,a+u+2,a+u+1],1)])
# ---- cuerpo
def tra(f,m): g=lambda k,c:np.fromfile(D+f'{f}__{m}__{k}.f32',np.float32).reshape(-1,c); r=dict(P=g('position',3),N=g('normal',3),U=g('uv',2),C=g('color',4)[:,:3],T=np.fromfile(D+f'{f}__{m}__I.u32',np.uint32).reshape(-1,3).astype(int)); return r
f_='zorro_t2' if U_ else 'zorro_t2l'; CU=tra(f_,'cuerpo'); CU['J']=np.fromfile(D+f_+'__cuerpo__skinIndex.f32',np.float32).reshape(-1,4); CU['W']=np.fromfile(D+f_+'__cuerpo__skinWeight.f32',np.float32).reshape(-1,4)
u0=tra('zorro_t2','cuerpo'); bI=np.fromfile(os.environ.get('CORTE','/home/claude/lib/z/4_bI.bin'),np.uint32).reshape(-1,3).astype(int)
if U_: CU['T']=bI
else:   # la liviana es la completa con menos triángulos (la textura sí es la chica)
    import subprocess; f_='zorro_t2'; CU=dict(u0); CU['J']=np.fromfile(D+f_+'__cuerpo__skinIndex.f32',np.float32).reshape(-1,4); CU['W']=np.fromfile(D+f_+'__cuerpo__skinWeight.f32',np.float32).reshape(-1,4)
    # el zorro de la espalda, la estrella y las tiras son piezas sueltas pegadas encima de la chaqueta: van completas y un poco más afuera, si no la tela simplificada las atraviesa
    PZ=u0['P'].copy(); _,wv=np.unique(np.round(PZ*2e4).astype(int),axis=0,return_inverse=True); wv=wv.ravel(); pa=np.arange(wv.max()+1)
    for _i in range(400):
        q=pa[wv[bI]]; mn=q.min(1); p2=pa.copy(); np.minimum.at(p2,wv[bI].ravel(),np.repeat(mn,3)); p2=p2[p2]
        if (p2==pa).all(): break
        pa=p2
    co=pa[wv[bI[:,0]]]; ce=PZ[bI].mean(1); chi=np.zeros(len(bI),bool)
    for c in np.unique(co):
        i=co==c; e=np.ptp(PZ[bI[i]].reshape(-1,3),axis=0); m=ce[i].mean(0)
        if m[1]>1.12 and m[1]<1.62 and abs(m[0])<.45 and e.max()<.42 and i.sum()<600: chi|=i; print('pieza suelta',i.sum(),m.round(2),e.round(3))
    vz=np.unique(bI[chi]); PZ[vz]+=u0['N'][vz]*.0022; CU['P']=PZ
    PZ.astype(np.float32).tofile('/tmp/liv_P'); np.c_[u0['N'],u0['U']].astype(np.float32).tofile('/tmp/liv_A'); bI[~chi].astype(np.uint32).tofile('/tmp/liv_I'); print(subprocess.run(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'liviano.mjs'),'14200'],capture_output=True,text=True).stdout.strip()); CU['T']=np.r_[np.fromfile('/tmp/liv_O',np.uint32).reshape(-1,3).astype(int),bI[chi]]; f_='zorro_t2l'
def limpia(d):
    us=np.zeros(len(d['P']),bool); us[d['T']]=1; r=np.cumsum(us)-1; o={k:(v[us] if k!='T' else r[v]) for k,v in d.items()}; return o
CU=limpia(CU); s=CU['W'].sum(1,keepdims=True); w=np.floor(CU['W']/s*255+.5); w[:,0]+=255-w.sum(1); CU['W']=w
meta=json.load(open(D+'meta.json')); SK=meta[f_]['cuerpo']['sk']; IV=np.array(SK['iv']).reshape(-1,4,4)
# ---- GLB
BIN=bytearray(); bv=[]; ac=[]
def view(b,tg=None):
    while len(BIN)%4: BIN.append(0)
    d=dict(buffer=0,byteOffset=len(BIN),byteLength=len(b)); BIN.extend(b)
    if tg: d['target']=tg
    bv.append(d); return len(bv)-1
def acc(a,ty,ct,norm=False,mm=False,tg=34962):
    st=a.shape[1] if a.ndim>1 else 1; k={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[ty]; d=dict(componentType=ct,count=len(a),type=ty)
    b=view(a.tobytes(),tg)
    if a.ndim>1 and st>k: bv[b]['byteStride']=st*a.itemsize
    d['bufferView']=b
    if norm:d['normalized']=True
    if mm:d['min']=a[:,:k].min(0).tolist();d['max']=a[:,:k].max(0).tolist()
    ac.append(d); return len(ac)-1
q16=lambda a:np.round(np.clip(a,-1,1)*32767).astype('<i2'); q8=lambda a:np.round(np.clip(a,-1,1)*127).astype('i1'); pad=lambda a:np.c_[a,np.zeros(len(a),a.dtype)]
def malla(P,N,UV,C,T,mat,skin=None,morph=None):
    gr=abs(P).max()>1; at=dict(POSITION=acc(P.astype('<f4'),'VEC3',5126,False,True) if gr else acc(pad(q16(P)),'VEC3',5122,True,True),NORMAL=acc(pad(q8(N)),'VEC3',5120,True),TEXCOORD_0=acc(np.round(np.clip(UV,0,1)*65535).astype('<u2'),'VEC2',5123,True),COLOR_0=acc(np.c_[np.clip(C,0,1)*255+.5,np.full(len(P),255)].astype('u1'),'VEC4',5121,True))
    if skin is not None: at['JOINTS_0']=acc(skin[0].astype('u1'),'VEC4',5121); at['WEIGHTS_0']=acc(skin[1].astype('u1'),'VEC4',5121,True)
    c=len(P)<65536; pr=dict(attributes=at,indices=acc(T.astype('<u2' if c else '<u4').ravel(),'SCALAR',5123 if c else 5125,tg=34963),material=mat); me=dict(primitives=[pr])
    if morph:
        pr['targets']=[]
        for k,d in morph.items():
            i=np.where(np.linalg.norm(d,axis=1)>8e-5)[0]; q=q16(d[i]); pr['targets'].append(dict(POSITION=len(ac))); ac.append(dict(componentType=5122,normalized=True,count=len(P),type='VEC3',min=np.minimum(q.min(0),0).tolist(),max=np.maximum(q.max(0),0).tolist(),sparse=dict(count=len(i),indices=dict(bufferView=view(i.astype('<u2').tobytes()),componentType=5123),values=dict(bufferView=view(q.tobytes())))))
        me['extras']=dict(targetNames=list(morph)); me['weights']=[0]*len(morph)
    return me
ID_=ID
if ID=='n': ms=[malla(FP,FN,FU,FC,FT,0,(idx,v8),MF),malla(oP,oN,oU,np.ones_like(oP),oT,0)]
else: ms=[malla(CU['P'],CU['N'],CU['U'],CU['C'],CU['T'],0,(CU['J'],CU['W'])),malla(FP,FN,FU,FC,FT,1,(idx,v8),MF),malla(*CAS,2),malla(*LEN,2),malla(oP,oN,oU,np.ones_like(oP),oT,1)]
SOLO=ID=='n'   # la cara de 14 años: solo cara y ojo; cuerpo, casco y esquís son los de zorro_p
nd=[dict(name='cuerpo',mesh=0,skin=0),dict(name='cara4',mesh=1,skin=1),dict(name='casco4',mesh=2),dict(name='lente4',mesh=3),dict(name='ojo4',mesh=4)]; raices=[0,1,2,3,4]
if SOLO: nd=[dict(name='cara4',mesh=0,skin=0),dict(name='ojo4',mesh=1)]; raices=[0,1]
for k in () if SOLO else ('poleR','poleL','skiR','skiL'): t=tra(f_,k); ms.append(malla(t['P'],t['N'],t['U'],t['C'],t['T'],0)); nd.append(dict(name=k,mesh=len(ms)-1)); raices.append(len(nd)-1)
b0=len(nd); nd+=[] if SOLO else [dict(name=b) for b in SK['b']]; raices+=range(b0,len(nd))
c0=len(nd); id_={k:c0+i for i,k in enumerate(nom)}
for k in nom: nd.append(dict(name='c_'+k,translation=[float(x) for x in (Bn[k]-(Bn[par[k]] if par[k] else 0))]))
for k in nom:
    if par[k]: nd[id_[par[k]]].setdefault('children',[]).append(id_[k])
raices.append(id_['cabeza']); ib=np.stack([np.block([[np.eye(3),-Bn[k][:,None]],[np.zeros((1,3)),1]]).T.ravel() for k in nom]).astype('<f4')
im=[]; 
def web(f,s,q): b=io.BytesIO(); i=Image.open(f).convert('RGB' if 'tex0' not in f and 'tex3' not in f else 'RGBA'); i=i if i.size[0]<=s else i.resize((s,s),Image.LANCZOS); i.save(b,'WEBP',quality=q,method=6); im.append(dict(mimeType='image/webp',bufferView=view(b.getvalue()))); return dict(index=len(im)-1)
t=('zorro_t2_tex0','zorro_t2_tex1','zorro_t2_tex2') if U_ else ('zorro_t2l_tex3','zorro_t2l_tex4','zorro_t2l_tex5')
if SOLO: mt=[dict(name='cara4',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=web(f'p{ID}.png',2048 if U_ else 1024,88),metallicFactor=0,roughnessFactor=.6))]
else: mt=[dict(name='traje_carrera',doubleSided=True,alphaMode='MASK',alphaCutoff=.42,pbrMetallicRoughness=dict(baseColorTexture=web(D+t[0]+'.png',2048,84),metallicRoughnessTexture=web(D+t[2]+'.png',2048,78),metallicFactor=1,roughnessFactor=1),normalTexture=web(D+t[1]+'.png',2048,82)),
    dict(name='cara4',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=web(f'p{ID}.png',2048 if U_ else 1024,88),metallicFactor=0,roughnessFactor=.6)),
    dict(name='casco4',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=web(('/home/claude/z/eq_map.png' if U_ else D+'zorro_v3l_tex6.png'),1024,86),metallicFactor=0,roughnessFactor=.3))]
ex=dict(ang=[round(float(np.radians(x)),4) for x in (np.degrees(an),ang['R'][0],ang['R'][1])],ceja=float(dy),ojo=[float(x) for x in e_],er=float(er),persona=1)
J=dict(asset=dict(version='2.0',generator='ski-beta zorro7'),scene=0,scenes=[dict(nodes=raices,extras=ex)],nodes=nd,meshes=ms,skins=([] if SOLO else [dict(joints=list(range(b0,c0)),inverseBindMatrices=acc(IV.reshape(-1,16).astype('<f4'),'MAT4',5126,tg=None))])+[dict(joints=[id_[k] for k in nom],inverseBindMatrices=acc(ib,'MAT4',5126,tg=None))],images=im,textures=[dict(source=i,sampler=0) for i in range(len(im))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],materials=mt,accessors=ac,bufferViews=bv,extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'])
for i,b in [] if SOLO else enumerate(SK['b']): m=np.linalg.inv(IV[i].T).T; nd[b0+i]['matrix']=[float(x) for x in m.ravel()]
while len(BIN)%4: BIN.append(0)
J['buffers']=[dict(byteLength=len(BIN))]; js=json.dumps(J,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(BIN))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(BIN),0x004E4942)+bytes(BIN)); print(OUT,(28+len(js)+len(BIN))//1024,'KB; texturas',[bv[i['bufferView']]['byteLength']//1024 for i in im],'tri cuerpo',len(CU['T']),'cara',len(FT),'pelo y cuello',len(xT),'casco',len(CAS[4])+len(LEN[4]),ex)
