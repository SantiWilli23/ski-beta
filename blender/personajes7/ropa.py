"""Ropa de Tomás con cuerpo: abriga la chaqueta (acolchada, con pliegues), ensancha el pantalón sobre la bota, hornea relieve, costuras y sombra propia.
python ropa.py u|l     lee <u|l>/ (dec.cjs) y deja <u|l>o/ para enc.cjs"""
import sys, os, json, numpy as np
from com import *; from ras import *; from PIL import Image, ImageFilter
LV=sys.argv[1]; U=LV=='u'; O=LV+'o'; os.makedirs(O,exist_ok=True)
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda x,c,s:np.exp(-((x-c)/s)**2)
def ruido(P,f,s=0,o=3):
    r=np.random.default_rng(s); out=0; amp=1; n=0
    for _ in range(o): D=r.normal(size=(8,3))*f; ph=r.uniform(0,6.28,8); out=out+amp*np.sin(P @ D.T+ph).mean(-1); n+=amp; f*=2; amp*=.55
    return out/n*2
b=lee(LV); g=json.load(open(LV+'/gltf.json')); BN=[g['nodes'][i]['name'][2:] for i in g['skins'][0]['joints']]; bi={k:i for i,k in enumerate(BN)}
P,N,UV,C,T=b['P'],b['N'],b['UV'],b['C'],b['T']; W=np.zeros((len(P),25)); 
for i in range(4): np.add.at(W,(np.arange(len(P)),b['J'][:,i]),b['W'][:,i])
W/=W.sum(1,keepdims=True); isl,_=comp(P,T)
def rango(i): q=P[isl==i]; return q.min(0),q.max(0)
tx=np.asarray(Image.open(LV+'/img0.webp').convert('RGB')).astype(float)/255; blanca=C[:,:3].min(1)>250
# piezas: 1 chaqueta, 2 pantalón, 3 faldón (las tres con dibujo propio en el atlas); 4 van encima de la chaqueta y la siguen; 0 lo demás
pz=np.zeros(len(P),int); poc=[]
for i in range(isl.max()+1):
    m=isl==i; lo,hi=rango(i); bl=np.median(blanca[m])>0 and UV[m][:,1].max()<.76 and m.sum()>200
    if bl: pz[m]=1 if hi[1]>1.4 else 3 if lo[1]>.8 else 2
    elif lo[1]>.815 and abs(lo[0]+hi[0])/2<.17 and hi[1]<1.40 and hi[0]<.24 and lo[0]>-.24: pz[m]=4
    elif lo[1]>.2 and lo[1]<.25 and hi[1]>.31 and hi[1]<.34: poc.append(i)   # polaina roja: queda tapada por el pantalón nuevo
cz_=[i for i in range(isl.max()+1) if (lambda lo,hi:lo[1]>1.0 and lo[1]<1.02 and hi[1]>1.37 and hi[0]<.01 and lo[2]<-.2)(*rango(i))]; poc+=cz_; uvz=UV[isl==cz_[0]].mean(0); colz=np.r_[C[isl==cz_[0],:3].mean(0),255]   # el cierre viejo termina en la cintura y deja la parka abierta abajo: va uno nuevo entero
print('piezas',np.bincount(pz),'fuera',[(i,(isl==i).sum()) for i in poc])
# ------------------------------------------------ malla más fina donde hay tela (solo Ultra)
fuera=np.isin(isl,poc); T=T[~fuera[T].any(1)]
def parte(T,sel):
    global P,N,UV,C,W,pz
    t=T[sel]; E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); u,inv=np.unique(E,axis=0,return_inverse=True); inv=inv.ravel(); o=len(P); m=lambda X:np.concatenate([X,(X[u[:,0]]+X[u[:,1]])/2])
    P,N,UV,C,W=map(m,(P,N,UV,C,W)); pz=np.concatenate([pz,pz[u[:,0]]]); k=len(t); ab,bc,ca=o+inv[:k],o+inv[k:2*k],o+inv[2*k:]
    return np.concatenate([T[~sel],np.c_[t[:,0],ab,ca],np.c_[ab,t[:,1],bc],np.c_[ca,bc,t[:,2]],np.c_[ab,bc,ca]])
tela=lambda:np.isin(pz[T[:,0]],[1,2,3])
T=parte(T,tela())
def solda(P,pz): _,w=np.unique(np.c_[np.round(P*2e4).astype(int),pz],axis=0,return_inverse=True); return w.ravel()
def normales(P,T,w):
    n=w.max()+1; a,b_,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; f=np.cross(b_-a,c-a); X=np.zeros((n,3))
    for i in range(3): np.add.at(X,w[T[:,i]],f)
    X=X[w]; return X/(np.linalg.norm(X,axis=1,keepdims=True)+1e-12)
w=solda(P,pz); Nn=normales(P,T,w); s=np.sign((Nn*N).sum(1)); print('normales al revés',(s<0).mean().round(3))
Ns=Nn.copy()    # normal suave de la tela para empujar parejo
def alisa(X,T,w,k):
    n=w.max()+1; Y=np.zeros((n,X.shape[1])); Y[w]=X; E=np.concatenate([w[T[:,[0,1]]],w[T[:,[1,2]]],w[T[:,[2,0]]]])
    for _ in range(k): A=np.zeros_like(Y); c=np.zeros((n,1)); np.add.at(A,E[:,0],Y[E[:,1]]); np.add.at(A,E[:,1],Y[E[:,0]]); np.add.at(c,E[:,0],1); np.add.at(c,E[:,1],1); Y=(Y+A/np.maximum(c,1))/2
    return Y[w]
Ns=alisa(Ns,T,w,6 if U else 3); Ns/=np.linalg.norm(Ns,axis=1,keepdims=True)+1e-9
# ------------------------------------------------ coordenadas de la prenda
J=dict(sh=(.186,1.308,-.005),el=(.311,1.107,-.005),mu=(.404,.889,-.043)); J={k:np.array(v) for k,v in J.items()}
def manga(Q):   # largo desde el hombro (m), ángulo (0 = afuera, pi = hacia el cuerpo) y qué tan doblez del codo (adelante)
    q=Q*np.array([1,1,1.]); q=q.copy(); q[:,0]=abs(q[:,0]); d1=J['el']-J['sh']; L1=np.linalg.norm(d1); d1/=L1; d2=J['mu']-J['el']; L2=np.linalg.norm(d2); d2/=L2; s1=(q-J['sh']) @ d1; s2=(q-J['el']) @ d2; k=ss(-.03,.03,s2); s=s1*(1-k)+(L1+s2)*k; c=np.where(k[:,None]>.5,J['el']+s2[:,None]*d2,J['sh']+s1[:,None]*d1); r=q-c; return s,np.arctan2(-r[:,2],r[:,0]),np.linalg.norm(r,axis=1)
ONDA=lambda x:np.sin(x)+.32*np.sin(2*x+.7)
GOM=lambda d,sp:1-np.abs(2*(d/sp-np.floor(d/sp))-1)**2.6     # bolsa de relleno entre dos costuras: 0 en la costura
SP,Y0=.062,1.235
def lineas(Q,arm):   # distancia (m) a la costura del acolchado más cercana, y peso del acolchado
    s,an,r=manga(Q); dy=Y0-Q[:,1]; dt=np.abs(dy/SP-np.round(dy/SP))*SP; da=s-.190; ds=np.abs(da/.056-np.round(da/.056))*.056; wt=ss(1.238,1.226,Q[:,1])*(1-arm); wa=arm*ss(.186,.196,s)*ss(.455,.440,s); return dt,ds,wt,wa,s,an,dy,da
def H_ch(Q,arm,gr):   # chaqueta. gr = 'g' lo que va en la malla, 'f' lo que va en el mapa
    dt,ds,wt,wa,s,an,dy,da=lineas(Q,arm); n1=ruido(Q,16,1); n2=ruido(Q,34,2); g=0
    if gr=='g':
        g=wt*.0080*GOM(dy,SP)*(.85+.35*n1)+wa*.0072*GOM(da,.056)*(.85+.35*n2)
    if gr=='g':
        q=Q.copy(); q[:,0]=abs(q[:,0]); ax=np.linalg.norm(q-np.array([.165,1.205,-.01]),axis=1)
        g=g+(1-arm)*.0045*gs(ax,0,.085)*ONDA((q[:,1]+.8*q[:,0])*105+2*n1)                                   # de la axila salen pliegues
        g=g+arm*(.0065*gs(s,.236,.060)*(.55-.45*np.cos(an-1.9-3.14))*ONDA(s*128+1.0*np.sin(an)+1.6*n1)+.0050*gs(s,.43,.04)*ONDA(s*150+1.2*np.sin(an+1)+1.5*n2))   # codo y puño
        g=g+arm*.0035*ss(.05,.15,s)+.0040*n1*(1-arm)*ss(1.24,1.28,Q[:,1])*ss(1.37,1.33,Q[:,1])           # manga con aire, hombros con caída
        return g*ss(1.385,1.335,Q[:,1])*(1-arm*ss(.455,.480,s))
    fr=.0011*ss(.018,.002,dt)*wt*np.sin((Q[:,0]*1.0+Q[:,2]*.9)*520+5*ruido(Q,26,4))+.0011*ss(.016,.002,ds)*wa*np.sin(an*26+5*ruido(Q,26,5))     # fruncido de la costura
    fr=fr-.0016*gs(dt,0,.0022)*wt-.0016*gs(ds,0,.0022)*wa+.0011*(np.abs(ruido(Q,60,7))**.7)*(wt+wa)+.0006*np.abs(ruido(Q*np.array([1,1.9,1]),42,8))**.8*(1-wt-wa)
    fr=fr+.0022*arm*gs(s,.236,.055)*(.5-.5*np.cos(an-1.9))*ONDA(s*330+2*np.sin(an*2)+2*n2)
    return g+fr
def pierna(Q):
    q=Q.copy(); q[:,0]=abs(q[:,0]); cx=np.interp(q[:,1],[.108,.482,.855],[.143,.127,.105]); cz=np.interp(q[:,1],[.108,.30,.482,.66,.855],[.016,.016,-.004,-.02,-.02]); return np.arctan2(q[:,0]-cx,-(q[:,2]-cz)),np.hypot(q[:,0]-cx,q[:,2]-cz),cx,cz   # 0 adelante, + afuera
def H_pa(Q,gr):
    y=Q[:,1]; an,r,_,_=pierna(Q); n1=ruido(Q,15,11); n2=ruido(Q,30,12); at=.5-.5*np.cos(an)
    if gr=='g':
        h=.0115*ss(.84,.74,y)*(.75+.5*n1)+.004*ss(.60,.48,y)
        h=h+.0068*gs(y,.345,.085)*ONDA(y*2*np.pi/.052+1.0*np.sin(an+.6)+.9*np.sin(2*an)+1.8*n1)            # se amontona sobre la bota
        h=h+.0062*gs(y,.500,.060)*at**1.5*ONDA(y*2*np.pi/.045+1.3*np.cos(an*2)+1.5*n1)                    # corva
        h=h+.0045*gs(y,.77,.06)*ONDA((y*.75-abs(Q[:,0])*.95)*130+1.6*n1)*ss(0,.03,abs(Q[:,0]))            # ingle y asiento
        h=h+.0040*gs(y,.63,.09)*ONDA(an*3+y*16+2*n1); return h
    return .0009*np.abs(ruido(Q*np.array([1,1.7,1]),44,13))**.8+.0019*gs(y,.35,.08)*ONDA(y*2*np.pi/.021+2*np.sin(an*2)+2.5*n2)+.0019*gs(y,.50,.055)*at*ONDA(y*2*np.pi/.019+2*np.sin(an*2)+2.5*n2)
arm=W[:,[bi[k+q] for k in ('sh','el','mu') for q in 'RL']].sum(1); arm=alisa(arm[:,None],T,w,2)[:,0]; arm=ss(.25,.75,arm)
D=np.zeros_like(P); m=np.isin(pz,[1,3]); D[m]=Ns[m]*H_ch(P[m],arm[m],'g')[:,None]
m=pz==3; fl=ss(1.00,.84,P[m,1]); ph=np.arctan2(P[m,0],-P[m,2]); rad=np.c_[P[m,0],0*fl,P[m,2]+.04]; rad/=np.linalg.norm(rad,axis=1,keepdims=True); D[m]+=rad*((.003+.011*fl)+.0035*fl*np.cos(5*ph+.8))[:,None]
m=pz==2; D[m]=Ns[m]*H_pa(P[m],'g')[:,None]; Q=P[m]+D[m]; an,r,cx,cz=pierna(P[m]); y=P[m,1]; k=ss(.45,.335,y); sg=np.sign(P[m,0]); dx,dz=np.sin(an),-np.cos(an); rt=1/np.sqrt((dx/.0945)**2+(dz/.1035)**2)*(1-.05*ss(.262,.235,y)); q2=np.hypot(abs(Q[:,0])-cx,Q[:,2]-cz); pl=.0060*ss(.43,.37,y)*ONDA(y*2*np.pi/.052+1.0*np.sin(an+.6)+.9*np.sin(2*an)+1.8*ruido(P[m],15,11))*ss(.222,.25,y)
rn=q2*(1-k)+np.maximum(q2,rt+pl)*k-.011*ss(.226,.216,y); Q[:,0]=sg*(cx+dx*rn); Q[:,2]=cz+dz*rn; Q[:,1]=np.where(y<.30,.246+(y-.216)*(.30-.246)/(.30-.216),Q[:,1]); D[m]=Q-P[m]
ny=64 if U else 36; yy=np.linspace(.832,1.384,ny); xx=np.array([-.0165,-.0150,-.0045,-.0020,.0020,.0045,.0150,.0165]); al=np.array([-.006,.0050,.0052,.0078,.0078,.0052,.0050,-.006]); fr=(np.isin(pz,[1,3]))&(abs(P[:,0])<.07)&(P[:,2]<0); Pf,If=P[fr]+D[fr],np.nonzero(fr)[0]
zs=np.array([(lambda m:Pf[m,2].min() if m.any() else np.nan)(abs(Pf[:,1]-v)<.014) for v in yy]); ok=~np.isnan(zs); zs=np.interp(yy,yy[ok],zs[ok]); zs=np.convolve(np.pad(zs,2,'edge'),np.ones(5)/5,'valid')
G=np.stack([np.stack([np.full(8,0)+xx,np.full(8,v),z-al],1) for v,z in zip(yy,zs)]); o=len(P); nq=ny*8; q=G.reshape(-1,3); d=((q[:,None]-(Pf)[None])**2).sum(2); j=If[np.argsort(d,1)[:,:6]]; i,k=np.meshgrid(np.arange(ny-1),np.arange(7),indexing='ij'); v=(o+i*8+k).ravel(); TZ=np.concatenate([np.c_[v,v+8,v+1],np.c_[v+1,v+8,v+9]]); nn=np.cross(q[TZ[:,1]-o]-q[TZ[:,0]-o],q[TZ[:,2]-o]-q[TZ[:,0]-o]).sum(0); TZ=TZ if nn[2]<0 else TZ[:,::-1]
cc=np.tile(colz,(nq,1)); mid=np.tile(np.abs(xx)<.003,ny); cc[mid,:3]=np.where((np.repeat(np.arange(ny),8)[mid]%2)[:,None]==0,70,22); P=np.r_[P,q]; D=np.r_[D,0*q]; N=np.r_[N,np.tile([0,0,-1.],(nq,1))]; Ns=np.r_[Ns,np.tile([0,0,-1.],(nq,1))]; UV=np.r_[UV,np.tile(uvz,(nq,1))]; C=np.r_[C,cc]; W=np.r_[W,W[j].mean(1)]; pz=np.r_[pz,np.full(nq,5)]; arm=np.r_[arm,np.zeros(nq)]; T=np.r_[T,TZ]; s=np.r_[s,np.ones(nq)]
mm=pz==4; B_=np.nonzero(np.isin(pz,[1,3]))[0]; A_=np.nonzero(mm)[0]      # lo cosido encima sigue a la tela de abajo
for i in range(0,len(A_),500):
    a=A_[i:i+500]; d=((P[a][:,None]-P[B_][None])**2).sum(2)+4e-4*(np.abs((N[a][:,None]*Ns[B_][None]).sum(2))<.2); j=np.argsort(d,1)[:,:4]; ww=1/(np.take_along_axis(d,j,1)+1e-6); ww/=ww.sum(1,keepdims=True); D[a]=(D[B_[j]]*ww[...,None]).sum(1)
P0=P.copy(); P=P+D; print('movido máx',np.linalg.norm(D,axis=1).max().round(4))
w=solda(P0,pz); Nf=normales(P,T,w); N2=N.copy(); m=np.isin(pz,[1,2,3,5]); N2[m]=Nf[m]*np.where(s[m]<0,-1,1)[:,None]
# ------------------------------------------------ sombra propia por vértice (rayos contra una rejilla de 7 mm)
def sombra(P,N,T,h=.007,R=.13,nr=40):
    lo=P.min(0)-.05; dim=np.ceil((P.max(0)+.05-lo)/h).astype(int); V=np.zeros(dim,bool); rg=np.random.default_rng(1); a,b_,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; k=np.ceil(np.linalg.norm(np.cross(b_-a,c-a),axis=1)/h**2*1.5).astype(int).clip(1,60); t=np.repeat(np.arange(len(T)),k); u=rg.random((len(t),2)); f=u.sum(1)>1; u[f]=1-u[f]; X=a[t]+(b_-a)[t]*u[:,:1]+(c-a)[t]*u[:,1:]; i=((X-lo)/h).astype(int); V[tuple(i.T)]=1
    d=rg.normal(size=(nr,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); oc=np.zeros(len(P)); tot=np.zeros(len(P))
    for e in d:
        co=N @ e; e2=np.where(co[:,None]<0,e-2*co[:,None]*N,e); co=np.abs(co); hit=np.zeros(len(P)); viva=np.ones(len(P),bool)
        for q in np.arange(2.3*h,R,h*.9):
            i=((P+N*h*1.1+e2*q-lo)/h).astype(int); ok=((i>=0)&(i<dim)).all(1); v=np.zeros(len(P),bool); v[ok]=V[tuple(i[ok].T)]; n=v&viva; hit[n]=(1-q/R)**.6; viva&=~v
        oc+=co*hit; tot+=co
    return 1-oc/tot
cuerpo=N2*np.where((N2*N).sum(1)<0,-1,1)[:,None]; ao=sombra(P,cuerpo,T); w2=solda(P0,pz); ao=alisa(ao[:,None],T,w2,1)[:,0]; print('ao',np.percentile(ao,[1,10,50,90]).round(2))
k=.80+0*ao; C2=C.copy(); f=np.clip(ao/np.percentile(ao[np.isin(pz,[1,2,3])],70),0,1); f=1-(1-f)*np.where(np.isin(pz,[1,3]),.72,np.where((P[:,1]>.8)&(pz==0),.45,.85)); C2[:,:3]=np.clip(C[:,:3]*f[:,None],0,255)
# ------------------------------------------------ texturas
im=[Image.open(f'{LV}/img{i}.webp') for i in range(3)]; tex=g['textures']; M=g['materials'][0]; src=lambda k:(tex[k].get('source') if tex[k].get('source') is not None else tex[k]['extensions']['EXT_texture_webp']['source']); iC,iN,iM=src(M['pbrMetallicRoughness']['baseColorTexture']['index']),src(M['normalTexture']['index']),src(M['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
n=2048 if U else 1536; col=np.asarray(im[iC].convert('RGB').resize((n,n),Image.LANCZOS)).astype(float)/255; mr=np.asarray(im[iM].convert('RGB').resize((n,n),Image.LANCZOS)).astype(float)/255; nm=np.zeros((n,n,3))+[.5,.5,1]
te=np.isin(pz[T[:,0]],[1,2,3]); A=np.c_[P0,arm,pz]; X,Ma,It=raster(UV,T[te],A,n); q=X[Ma][:,:3].astype(float); ar=X[Ma][:,3].astype(float); pi=np.round(X[Ma][:,4]).astype(int); c=col[Ma]
# clases de color del diseño de siempre (sin la sombra vieja)
R_,G_,B__=c.T; am=(R_>B__*1.9)&(G_>R_*.50); ro=(R_>G_*1.9)&(R_>B__*1.6)&~am; bl=(c.min(1)>.58); az=~(am|ro|bl); rod=az&(pi==2)&(c.max(1)<.19)&(q[:,2]<-.02)&(q[:,1]>.38)&(q[:,1]<.57); pal=dict(ro=(.735,.125,.095),am=(.86,.60,.09),bl=(.84,.83,.80),az=(.090,.135,.25),rod=(.050,.056,.072))
K=np.zeros((n,n,5),np.float32); 
for i,mk in enumerate((ro,am,bl,az&~rod,rod)): z=np.zeros((n,n),np.float32); z[Ma]=mk; z=dilata(z,Ma,5); K[...,i]=np.asarray(Image.fromarray((z*255).clip(0,255).astype(np.uint8)).filter(ImageFilter.ModeFilter(5 if U else 3)).filter(ImageFilter.GaussianBlur(.9 if U else .6)))
K/=K.sum(2,keepdims=True)+1e-6; Kc=K[Ma]; pal_=np.array([pal[k] for k in ('ro','am','bl','az','rod')]); lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4); slin=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,1)**(1/2.4)-.055); co=Kc @ lin(pal_)
ch=np.isin(pi,[1,3]); H=np.zeros(len(q)); H[ch]=H_ch(q[ch],ar[ch],'f'); H[~ch]=H_pa(q[~ch],'f'); ru=np.where((pi==2)|((y_:=q[:,1])>1.255)&(pi==1)&(ar<.5),.76,.66)
dt,ds,wt,wa,sa,ana,_,_=lineas(q,ar); an,rr,_,_=pierna(q); tono=np.ones(len(q)); y=q[:,1]; ax=abs(q[:,0]); fr_=q[:,2]<-.02
tono[ch]*=(1-.34*gs(dt,0,.0024)*wt-.34*gs(ds,0,.0024)*wa-.10*gs(dt,0,.012)*wt-.10*gs(ds,0,.012)*wa)[ch]
def costura(d,largo,m,prof=.0011,hilo=None,doble=.0):   # d = distancia a la línea (m), largo = coordenada a lo largo, m = dónde existe
    global H,tono,co
    H-=prof*gs(d,0,.0016)*m; tono*=1-.45*gs(d,0,.0014)*m
    for o in ((.0045,) if not doble else (.0045,.0045+doble)):
        pt=ss(.0011,.0004,np.abs(np.abs(d)-o) if doble==0 else np.abs(d-o))*(np.mod(largo,.0052)<.0036)*m; H+=.0004*pt
        if U: tono*=1-.22*pt
d_yugo=y-np.where(q[:,2]<0,1.267,1.246); ty=ch&(ar<.5)&(ax<.19)
costura(d_yugo*1.0+.009,q[:,0]+q[:,2],ty*1.)                                                                     # canesú
costura(np.abs(ax-.0)-.0,y,ty*(q[:,2]>0)*ss(1.26,1.27,y),.0008)                                              # espalda arriba
pn=(~ch)*1.; costura(np.abs(np.abs(an)-np.pi)*rr,y,pn*ss(.72,.70,y),.0009); costura(np.abs(an+1.75)*rr,y,pn*ss(.74,.70,y),.0009)   # costuras de la pierna
d_as=np.maximum(np.maximum(.655-y,y-.80),0); as_=pn*(q[:,2]>.0)*ss(.652,.657,y)*ss(.805,.80,y)*ss(.168,.163,ax); costura(np.minimum(abs(y-.655),abs(ax-.165)),q[:,0]+y,pn*(q[:,2]>0)*(y>.653)*(y<.80)*(ax<.167),.0011)   # refuerzo del asiento
gu=pn*ss(.345,.338,y); costura(y-.341,an*.09,pn,.0014)                                                            # protector de canto abajo
cord=np.clip(as_+Kc[:,4]+gu,0,1); co=co*(1-.45*(as_+gu).clip(0,1))[:,None]+.004*(gu+as_)[:,None]; ru+=.22*cord; H+=.0003*cord*ruido(q,420,21,1)
def cierre(a,b_,m,ancho=.0042):   # cierre con vista engomada y tirador, entre dos puntos (x con signo simétrico, y)
    global H,tono,co,ru
    a,b_=np.array(a),np.array(b_); d=b_-a; L=np.linalg.norm(d); d/=L; v=np.c_[ax,y]-a; t=v @ d; e=np.abs(v @ np.array([-d[1],d[0]])); ok=m*ss(-.003,.0,t)*ss(L+.003,L,t); vi=ss(ancho+.0055,ancho+.0045,e)*ok; zi=ss(ancho*.62,ancho*.45,e)*ok; co=co*(1-vi*.9)[:,None]+vi[:,None]*.9*np.array([.012,.015,.026]); co=co*(1-zi)[:,None]+zi[:,None]*(.02+.05*(np.mod(t,.0032)<.0017))[:,None]; H+=.0014*vi-.0012*zi; tono*=1-.30*gs(e,ancho+.0068,.0022)*ok; ru=ru*(1-vi)+.5*vi
    p=ss(.0026,.0018,np.hypot(e,0))*ss(.018,.016,t)*ss(-.001,.001,t)*m; co=co*(1-p)[:,None]+p[:,None]*np.array([.42,.44,.47]); H+=.0016*p; ru=ru*(1-p)+.32*p
cierre((.118,1.000),(.150,.905),(pi==3)*(q[:,2]<0)*1.); cierre((.085,.815),(.152,.742),pn*(q[:,2]<0)*(y>.70))
# uso: cantos y rodillas más gastados, polvo de nieve abajo
des=.5+.5*ruido(q,24,31); tono*=.93+.13*des; rod_w=Kc[:,4]; tono*=1+.35*rod_w*gs(y,.475,.03)*des; niv=pn*ss(.40,.26,y)*ss(.35,.8,.5+.5*ruido(q,95,33))*.20; co=co*(tono[:,None])*(1-niv[:,None])+niv[:,None]*np.array([.62,.68,.78]); ru=np.clip(ru+.12*(des-.5)-.10*Kc[:,2]-.12*Kc[:,1],.3,.97)
Hi=np.zeros((n,n),np.float32); Hi[Ma]=H; Hi=dilata(Hi,Ma,4); gy,gx=np.gradient(Hi.astype(np.float64))      # por texel
t_=T[te]; e1,e2=P[t_[:,1]]-P[t_[:,0]],P[t_[:,2]]-P[t_[:,0]]; u1,u2=(UV[t_[:,1]]-UV[t_[:,0]])*n,(UV[t_[:,2]]-UV[t_[:,0]])*n; de=u1[:,0]*u2[:,1]-u2[:,0]*u1[:,1]; de=np.where(abs(de)<1e-9,1e-9,de); Tu=(e1*u2[:,1:]-e2*u1[:,1:])/de[:,None]; Tv=(e2*u1[:,:1]-e1*u2[:,:1])/de[:,None]; lu,lv=np.linalg.norm(Tu,axis=1).clip(2e-4),np.linalg.norm(Tv,axis=1).clip(2e-4); ii=It[Ma]
a_=np.clip(gx[Ma]/lu[ii],-1.6,1.6); b2=np.clip(gy[Ma]/lv[ii],-1.6,1.6); v=np.c_[-a_,b2,np.ones(len(a_))]; v/=np.linalg.norm(v,axis=1,keepdims=True); nm[Ma]=v*.5+.5; print('relieve',np.percentile(abs(a_),[50,90,99]).round(3),'m/texel',np.median(lu).round(5))
col[Ma]=slin(np.clip(co,0,1)); mr[Ma,1]=ru; mr[Ma,2]=0
base=np.zeros((n,n),bool); base[:int(n*.752)]=1   # fondo del atlas: estira los bordes y borra las cuñas viejas, comprime mejor
def fondo(Z,med):
    Z=dilata(Z.astype(np.float32),Ma,10); M2=Ma.copy()
    for _ in range(10): M2|=np.roll(M2,1,0)|np.roll(M2,-1,0)|np.roll(M2,1,1)|np.roll(M2,-1,1)
    Z[base&~M2]=med; return Z
col,mr,nm=fondo(col,(.3,.1,.12)),fondo(mr,(1,.7,0)),fondo(nm,(.5,.5,1))
sv=lambda Z,k,q,s=n:Image.fromarray((Z*255+.5).clip(0,255).astype(np.uint8)).resize((s,s),Image.LANCZOS if s!=n else 0).save(f'{O}/img{k}.webp',quality=q,method=6)
sv(col,iC,88 if U else 82); sv(nm,iN,90 if U else 86); sv(mr,iM,70,n//2)
print('KB',[os.path.getsize(f'{O}/img{i}.webp')//1024 for i in range(3)])
# ------------------------------------------------ salida
us=np.unique(T); r=-np.ones(len(P),int); r[us]=np.arange(len(us)); T=r[T]; W4=np.argsort(-W,1)[:,:4]; ww=np.take_along_axis(W,W4,1); ww/=ww.sum(1,keepdims=True)
for k,X_,t in (('POSITION',P,'<f4'),('NORMAL',N2,'<f4'),('TEXCOORD_0',UV,'<f4'),('COLOR_0',C2,'<f4'),('JOINTS_0',W4,'<f4'),('WEIGHTS_0',ww,'<f4')): X_[us].astype(t).tofile(f'{O}/cuerpo_{k}.bin')
T.astype('<u4').tofile(f'{O}/cuerpo_T.bin'); print('vértices',len(us),'triángulos',len(T))
