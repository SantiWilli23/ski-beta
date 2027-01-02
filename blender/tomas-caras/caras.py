import sys; from gl import *; from com import comp,solda,normales,alisa; from ras import raster as rasU, dilata; from PIL import ImageFilter,ImageDraw
D=int(sys.argv[1]); rg=np.random.default_rng(5+D); S=.00045; CX,CYP=513.,452.; EY=.205
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda x,c,s:np.exp(-((x-c)/s)**2)
lin=lambda x:np.where(np.asarray(x)<=.04045,np.asarray(x)/12.92,((np.asarray(x)+.055)/1.055)**2.4); slin=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,1)**(1/2.4)-.055)
g=G('/home/claude/ski-beta/models/nico_v1.wasm'); m=g.malla('cuerpo'); P0,UV,T=m['POSITION'],m['TEXCOORD_0'],m['T']; isl,_=comp(P0,T); par=m['targets'] if 'targets' in m else None
K=3600; img2=lambda p:np.c_[450-p[:,0]*K,500-(p[:,1]-1.33)*K]
# (nico px, foto px)
L={'eoR':((243,360),(335,460)),'eiR':((382,370),(446,465)),'esR':((320,349),(393,433)),'ebR':((320,384),(393,472)),'pR':((320,360),(393,452)),
'eiL':((512,377),(583,464)),'eoL':((662,360),(695,457)),'esL':((577,351),(634,427)),'ebL':((577,388),(634,467)),'pL':((577,362),(634,447)),
'coR':((215,295),(288,420)),'cmR':((320,270),(363,387)),'ciR':((415,265),(443,378)),'ciL':((500,270),(583,383)),'cmL':((575,272),(660,382)),'coL':((685,295),(733,403)),
'puente':((450,350),(500,457)),'punta':((450,525),(505,557)),'base':((450,570),(518,603)),'aR':((372,550),(447,580)),'aL':((532,545),(590,578)),'nR':((417,550),(478,585)),'nL':((487,550),(547,585)),
'bR':((345,669),(402,663)),'bL':((565,671),(633,662)),'ls':((450,640),(513,660)),'st':((450,672),(513,678)),'li':((450,705),(513,696)),'men':((450,845),(520,828)),
'o1R':((137,250),(253,385)),'o1L':((760,250),(762,385)),'o2R':((132,360),(247,452)),'o2L':((760,360),(779,452)),'o3R':((140,470),(262,530)),'o3L':((755,470),(771,530)),'o4R':((158,560),(272,590)),'o4L':((730,560),(762,590)),'o5R':((195,670),(289,668)),'o5L':((702,670),(740,668)),'o6R':((222,760),(350,750)),'o6L':((682,760),(674,750)),'o7R':((262,815),(417,800)),'o7L':((640,815),(602,800)),'f1R':((150,150),(258,330)),'f1L':((745,150),(760,330)),'f2':((450,60),(513,230)),'f2R':((185,60),(300,238)),'f2L':((715,60),(725,238)),'frente':((450,170),(513,330))}
def tps(A,B,lam=.5):
    A=np.array(A,float); B=np.array(B,float); n=len(A); r=lambda p:(lambda d:d*d*np.log(d+1e-9))(np.linalg.norm(p[:,None]-A[None],axis=2)); M=np.zeros((n+3,n+3)); M[:n,:n]=r(A)+lam*n*np.eye(n); M[:n,n]=1; M[:n,n+1:]=A; M[n,:n]=1; M[n+1:,:n]=A.T; w=np.linalg.solve(M,np.r_[B,np.zeros((3,2))]); return lambda p:r(p) @ w[:n]+w[n]+p @ w[n+1:]
A=[v[0] for v in L.values()]; B=[v[1] for v in L.values()]; f=tps(A,B); q=img2(P0); ph=f(q); print('ajuste px',np.abs(f(np.array(A,float))-B).max(0).round(1))
# profundidad: misma escala que de frente, con rasgos de niño (ceja y nariz con menos relieve, cachetes llenos)
z=P0[:,2].copy(); esc=1.18; zs=-.19; Z=(z-(-.205))*esc*.96
def sube(nom,amp,rad):
    c=np.array(L[nom][1]); return amp*np.exp(-((ph-c)**2).sum(1)/rad**2)
fr=ss(-.10,-.15,z)
Z+=fr*(sube('cmR',.0065,48)+sube('cmL',.0065,48)+sube('ciR',.0050,40)+sube('ciL',.0050,40)+sube('punta',.0095,30)+sube('base',.0055,28)+.0085*np.exp(-(((ph-[508,500])/[24,46])**2).sum(1)))
for c in ((335,575),(700,572)): Z-=fr*.0085*np.exp(-((ph-c)**2).sum(1)/62**2)
Z-=fr*.004*np.exp(-((ph-[513,300])**2).sum(1)/110**2)
# ------ variantes: cuánto se corre cada punto (px de la foto)
dv={1:{'esR':(0,-4),'esL':(0,-4),'ebR':(0,2),'ebL':(0,2),'o4R':(-8,0),'o4L':(8,0),'o5R':(-10,0),'o5L':(10,0),'bR':(8,3),'bL':(-8,3),'men':(0,-6)},
2:{'bR':(16,12),'bL':(-16,12),'ls':(0,-3),'li':(0,8),'st':(0,1),'eoR':(-4,-7),'eoL':(4,-7),'eiR':(-2,2),'eiL':(2,2),'esR':(0,2),'esL':(0,2),'aR':(-6,2),'aL':(6,2),'punta':(0,9),'base':(0,7),'nR':(-3,5),'nL':(3,5),'cmR':(0,7),'cmL':(0,7),'ciR':(4,9),'ciL':(-4,9),'coR':(0,2),'coL':(0,2),'o4R':(14,0),'o4L':(-14,0),'o5R':(20,4),'o5L':(-20,4),'o6R':(14,6),'o6L':(-14,6),'o7R':(4,10),'o7L':(-4,10),'men':(0,9)},
3:{'bR':(20,13),'bL':(-20,13),'li':(0,3),'ls':(0,1),'esR':(0,-2),'esL':(0,-2),'ebR':(0,1),'ebL':(0,1),'eoR':(-5,3),'eoL':(5,3),'eiR':(-3,0),'eiL':(3,0),'pR':(-3,0),'pL':(3,0),'punta':(0,-13),'base':(0,-9),'nR':(4,-10),'nL':(-4,-10),'aR':(7,-7),'aL':(-7,-7),'cmR':(0,-7),'cmL':(0,-7),'o3R':(6,0),'o3L':(-6,0),'o4R':(20,0),'o4L':(-20,0),'o5R':(30,0),'o5L':(-30,0),'o6R':(30,6),'o6L':(-30,6),'o7R':(12,8),'o7L':(-12,8),'men':(0,6)}}[D]
for k_,d_ in (('men',{1:-20,2:-34,3:-30}[D]),('o7R',{1:-14,2:-22,3:-22}[D]),('o7L',{1:-14,2:-22,3:-22}[D]),('o6R',-6),('o6L',-6)): v_=dv.get(k_,(0,0)); dv[k_]=(v_[0],v_[1]+d_)
B1=np.array(B,float)
for i,k in enumerate(L): B1[i]+=dv.get(k,(0,0))
ph1=tps(B,B1,.2)(ph); ph1=np.where((ph[:,1:]<1100)&(ph[:,1:]>-200),ph1,ph)
Z+=fr*.009*ss(740,835,ph[:,1])
if D==3: Z-=fr*(.0045*np.exp(-((ph-[505,553])**2).sum(1)/22**2))
if D==2: Z+=-fr*.003*np.exp(-((ph-[513,690])**2).sum(1)/45**2)
P=np.c_[(CX-ph1[:,0])*S,EY+(CYP-ph1[:,1])*S,Z]; ojo=np.isin(isl,[29,119]); zo=P[ojo][:,2].min(); P[:,2]+=-.122-.0305-zo-.001; print('ojo z',P[ojo].min(0).round(3),P[ojo].max(0).round(3),'punta nariz z',P[:,2].min().round(3))
# ------------------------------------------------ foto: sin pecas pintadas, sin flequillo, luz pareja
F=Image.open('/home/claude/n2/foto1.webp').convert('RGB'); a0=np.asarray(F).astype(float)/255; med=np.asarray(F.filter(ImageFilter.MedianFilter(9))).astype(float)/255; yy,xx=np.mgrid[0:1024,0:1024]
ojos=np.maximum(np.exp(-(((xx-392)/78)**4+((yy-448)/40)**4)),np.exp(-(((xx-638)/78)**4+((yy-446)/42)**4))); cej=ss(372,378,yy)*ss(428,418,yy)*(((xx>275)&(xx<462))|((xx>568)&(xx<745))); boc=np.exp(-(((xx-513)/150)**4+((yy-672)/40)**4)); nar=np.exp(-(((xx-512)/85)**4+((yy-587)/22)**4)); quie=np.clip(ojos+cej+boc*.9+nar*.8,0,1)[...,None]
pec={1:.22,2:0.,3:.10}[D]; a=med+(a0-med)*np.clip(quie+pec*(1-quie),0,1)
# flequillo: la frente sigue hacia arriba con la piel que hay sobre las cejas
fila=a[346:366].mean(0); k=np.ones(41)/41; fila=np.stack([np.convolve(np.pad(fila[:,c],20,'edge'),k,'valid') for c in range(3)],1); fila[:300]=fila[300]; fila[735:]=fila[735]; t=ss(372,350,yy)[...,None]; a=a*(1-t)+fila[None]*(1-.06*ss(340,200,yy))[...,None]*t
lab=lin(a); lu=lab @ [.2126,.7152,.0722]
def bor(x,r): return np.asarray(Image.fromarray((x*60000).clip(0,65535).astype(np.int32).astype(np.float32),'F').filter(ImageFilter.GaussianBlur(r)) if 0 else gblur(x,r))
def gblur(x,r):
    n=int(r*3); k=np.exp(-.5*(np.arange(-n,n+1)/r)**2); k/=k.sum(); y=np.apply_along_axis(lambda v:np.convolve(np.pad(v,n,'edge'),k,'valid'),0,x); return np.apply_along_axis(lambda v:np.convolve(np.pad(v,n,'edge'),k,'valid'),1,y)
den=((xx>262)&(xx<762)&(yy>200)&(yy<822)); den&=(np.abs(xx-513)<np.interp(yy,[200,385,452,530,590,668,750,800,822],[240,246,250,240,232,214,160,92,40])); dm=gblur(den.astype(float),26)+1e-4; low=np.stack([gblur(lab[...,c]*den,26)/dm for c in range(3)],-1); espejo=low[:,::-1][:, (np.arange(1024)+1023-2*int(1023-513)-0).clip(0,1023)*0+np.clip(2*513-np.arange(1024),0,1023)] if 0 else low[:,np.clip(2*513-np.arange(1024),0,1023)]
gl=np.median(low[den],0); obj=.5*(low+espejo); lo=obj @ [.2126,.7152,.0722]; obj=obj*((gl @ [.2126,.7152,.0722])/np.maximum(lo,.02))[...,None]**.80; co=lab*(obj/np.maximum(low,.01))*(1-.0*quie); co=np.where(quie>0.02,co*quie+co*(1-quie),co)
LU=lambda c:c @ np.array([.2126,.7152,.0722])
for x0_ in (392,640): co=co*(1+.42*np.exp(-(((xx-x0_)/22)**2+((yy-632)/30)**2)))[...,None]
base=co[600:640,300:360].reshape(-1,3).mean(0); 
if D==1: co=co*np.array([1.0,.93,.86]); 
if D==2:
    lu=LU(co)[...,None]; g_=gl/LU(gl); rojo=ss(.0,.25,(co[...,0]/np.maximum(LU(co),.01)-g_[0]))[...,None]; co=co*(1-rojo*(1-boc[...,None])*.35)+lu*g_*rojo*(1-boc[...,None])*.35; co=co*np.array([.74,.575,.455])*1.02
if D==3:
    rj=np.exp(-(((xx-335)/82)**2+((yy-565)/62)**2))+np.exp(-(((xx-695)/82)**2+((yy-562)/62)**2))+.75*np.exp(-(((xx-510)/40)**2+((yy-553)/34)**2)); n_=np.random.default_rng(3).random((1024,1024)); n_=gblur(n_,3); n_=(n_-n_.mean())/n_.std(); rj=np.clip(rj*(.62+.16*n_),0,1)[...,None]; co=co*np.array([1.06,1.01,.97]); co=co*(1-rj)+co*np.array([.98,.66,.62])*rj
# poros: grano fino que no estaba en la foto (venía muy lisa)
W2=2048; f2=lambda x:np.stack([np.asarray(Image.fromarray(x[...,c].astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)) for c in range(x.shape[2])],-1); co2=f2(co).clip(0,1); q2=f2(quie)[...,0]; y2,x2=np.mgrid[0:W2,0:W2]/2.
nz=np.random.default_rng(1).normal(size=(W2,W2)); p1=gblur(nz,1.1); p1/=p1.std(); p2=gblur(nz[::-1],4); p2/=p2.std(); gr=(1-q2)*(.030*p1+.022*p2); co2*=(1+gr)[...,None]
# cejas pintadas pelo a pelo
def ceja(pts,gro,col,nn,largo,al):
    global co2
    im=Image.new('L',(W2*2,W2*2),0); d=ImageDraw.Draw(im); pts=np.array(pts,float); tt=np.linspace(0,1,len(pts))
    for _ in range(nn):
        t=rg.random()**.85; c=np.array([np.interp(t,tt,pts[:,i]) for i in(0,1)]); tg=np.array([np.interp(min(t+.05,1),tt,pts[:,i])-np.interp(max(t-.05,0),tt,pts[:,i]) for i in(0,1)]); tg/=np.linalg.norm(tg)+1e-9; w=gro*np.interp(t,[0,.12,.55,1],[.75,1,.85,.25]); o=rg.normal()*.42; nn_=np.array([tg[1],-tg[0]]); nn_=nn_ if nn_[1]<0 else -nn_; c=c+nn_*o*w; inc=np.interp(t,[0,.25,1],[1.25,.55,.12])-o*.35; di=tg*np.cos(inc)+nn_*np.sin(inc); l=largo*rg.uniform(.7,1.25)*np.interp(t,[0,.15,.6,1],[.8,1,1,.7]); p=[c+di*l*s-nn_*(s**2)*l*.28 for s in np.linspace(0,1,5)]; d.line([tuple(x*4) for x in p],fill=int(rg.uniform(110,235)*al),width=int(rg.choice([2,2,3])))
    mk=np.asarray(im.resize((W2,W2),Image.LANCZOS)).astype(float)/255; co2=co2*(1-mk[...,None])+np.array(col)*mk[...,None]
RJ=[(450,383),(420,382),(390,383),(355,390),(320,402),(290,420)]; LJ=[(578,388),(608,385),(640,384),(675,388),(708,397),(736,410)]
def sombra_ceja(q_,w,al,col):
    global co2
    im=Image.new('L',(W2,W2),0); d=ImageDraw.Draw(im); q_=np.array(q_); tt=np.linspace(0,1,len(q_)); 
    for t in np.linspace(0,1,160): c=[np.interp(t,tt,q_[:,i])*2 for i in(0,1)]; r=w*np.interp(t,[0,.12,.55,1],[.55,1,.85,.15]); d.ellipse((c[0]-r*1.3,c[1]-r,c[0]+r*1.3,c[1]+r),fill=255)
    mk=gblur(np.asarray(im).astype(float)/255,5)*al; co2=co2*(1-mk[...,None])+np.array(col)*mk[...,None]
if D==1:
    for q_ in(RJ,LJ): sombra_ceja(q_,10,.35,lin([.36,.24,.15])); ceja(q_,11,lin([.28,.18,.11]),420,13,.42)
if D==2:
    for q_ in(RJ,LJ): sombra_ceja(q_,15,.55,lin([.14,.10,.085])); ceja(q_,18,lin([.06,.045,.04]),1100,16,.62)
if D==3:
    for q_ in(RJ,LJ): ceja(q_,9,lin([.55,.42,.27]),260,12,.35)
# pestañas
def pest(pts,al,l):
    global co2
    im=Image.new('L',(W2*2,W2*2),0); d=ImageDraw.Draw(im); pts=np.array(pts,float); tt=np.linspace(0,1,len(pts)); c0=pts.mean(0)
    d.line([tuple(p*4) for p in np.c_[np.interp(np.linspace(0,1,40),tt,pts[:,0]),np.interp(np.linspace(0,1,40),tt,pts[:,1])]],fill=int(190*al),width=8)
    for t in np.linspace(.04,.98,58): c=np.array([np.interp(t,tt,pts[:,i]) for i in(0,1)]); dx=(c[0]-c0[0])/50; e=c+np.array([dx*l*.8,-l*(.9-.35*abs(dx))])*rg.uniform(.7,1.1); mi=(c+e)/2+[0,2]; d.line([tuple(c*4),tuple(mi*4),tuple(e*4)],fill=int(215*al),width=3)
    mk=np.asarray(im.resize((W2,W2),Image.LANCZOS)).astype(float)/255; co2=co2*(1-mk[...,None])+lin(np.array([.06,.04,.03]))*mk[...,None]
al={1:.55,2:.9,3:.40}[D]
pest([(340,458),(355,446),(375,436),(393,433),(415,437),(435,452),(444,463)],al,{1:8,2:11,3:8}[D]); pest([(587,462),(600,444),(617,431),(634,427),(655,432),(678,445),(692,455)],al,{1:8,2:11,3:8}[D])
# ------------------------------------------------ al atlas de la malla
n=2048; old=g.img(0).convert('RGB').resize((n,n)); at=np.asarray(old).astype(float)/255; piel=isl==0
w_=solda(P0,isl); N=normales(P,T,w_); N0=m['NORMAL']; N0=N0/np.linalg.norm(N0,axis=1,keepdims=True); N*=np.sign((N*N0).sum(1,keepdims=True)+1e-9); boca_in=(P0[:,2]>-.185)&(np.abs(P0[:,0])<.03)&(np.abs(P0[:,1]-1.285)<.02)
Tp=T[piel[T].all(1)]; X,Ma,It=rasU(UV,Tp,np.c_[ph,N,P],n); q=X[Ma]; px,py=q[:,0].astype(float),q[:,1].astype(float); hw=np.interp(py,[200,330,385,452,530,590,668,750,800,826],[228,244,246,250,242,235,216,154,88,30]); cxx=np.interp(py,[200,452,668,800,826],[513,513,513,511,518]); px=cxx+np.clip(px-cxx,-hw+9,hw-9); py=np.clip(py,212,815); ix=(px*2).clip(0,W2-2); iy=(py*2).clip(0,W2-2); i0,j0=iy.astype(int),ix.astype(int); u,v=(ix-j0)[:,None],(iy-i0)[:,None]; 
par_=[(L[k][1],L[k[:-1]+'R'][1]) if k.endswith('L') else (L[k][1],L[k[:-1]+'L'][1] if (k.endswith('R') and k[:-1]+'L' in L) else L[k][1]) for k in L]; esp_=tps([p[0] for p in par_],[p[1] for p in par_],.05)
def toma(px,py):
    ix=(px*2).clip(0,W2-2); iy=(py*2).clip(0,W2-2); i0,j0=iy.astype(int),ix.astype(int); u,v=(ix-j0)[:,None],(iy-i0)[:,None]; return (co2[i0,j0]*(1-u)+co2[i0,j0+1]*u)*(1-v)+(co2[i0+1,j0]*(1-u)+co2[i0+1,j0+1]*u)*v
U_=np.array([(330,462),(340,457),(355,445),(375,435),(393,432),(415,436),(435,451),(447,464)],float); D_=np.array([(330,462),(345,464),(365,470),(393,474),(420,472),(447,465)],float)
me=esp_(np.c_[px,py]); w=ss(-9,13,px-cxx)[:,None]; c=toma(px,py)*(1-w)+toma(me[:,0],me[:,1])*w; px1=np.where(px>cxx,me[:,0],px); py1=np.where(px>cxx,me[:,1],py); ab=(px1>332)&(px1<446); ins=ab*ss(-1.2,1.,py1-np.interp(px1,U_[:,0],U_[:,1]))*ss(-1.2,1.,np.interp(px1,D_[:,0],D_[:,1])-py1); c=c*(1-ins)[:,None]+lin(np.array([.66,.47,.43]))*{1:1,2:.62,3:1}[D]*ins[:,None]
if D!=2:
    for k_ in range({1:150,3:60}[D]): fx,fy=(rg.normal(513,95),rg.normal(520,26)); rr_=rg.uniform(.8,1.9); k2=np.exp(-((q[:,0]-fx)**2+(q[:,1]-fy)**2)/rr_**2)*rg.uniform(.15,.42); c=c*(1-k2[:,None]*np.array([.35,.55,.70]))

lisa=f2(np.stack([gblur(co[...,k_],22) for k_ in range(3)],-1)); fuer=ss(-14,26,np.abs(q[:,0]-cxx)-hw+9); pxs=cxx+np.clip(q[:,0]-cxx,-hw+46,hw-46)*.97; a1=(py*2).clip(0,W2-2).astype(int); b1=(pxs*2).clip(0,W2-2).astype(int); rn=np.random.default_rng(7).normal(size=(n,n)); rs=gblur(rn,1.6); rs/=rs.std(); c=c*(1-fuer)[:,None]+(lisa[a1,b1]*.97*(1+.035*rs[Ma])[:,None])*fuer[:,None]
nn=q[:,2:5]/np.linalg.norm(q[:,2:5],axis=1,keepdims=True); bajo=ss(.45,.85,-nn[:,1])*ss(770,800,q[:,1]); c=c*(1-.18*bajo)[:,None]
lbo=(np.abs(q[:,0]-515)<118)&(np.abs(q[:,1]-679)<16)&(q[:,7]>P[:,2].min()+.050); orig=lin(at[Ma]); c[lbo]=orig[lbo]*.55
z_=np.zeros((n,n,3),np.float32); z_[Ma]=slin(np.clip(c,0,1)); z_=dilata(z_,Ma,6); M2=Ma.copy()
for _ in range(6): M2|=np.roll(M2,1,0)|np.roll(M2,-1,0)|np.roll(M2,1,1)|np.roll(M2,-1,1)
at[M2]=z_[M2]
# ojo nuevo: iris con fibras, borde oscuro, blanco con rosado en los rincones
no=512; y_,x_=np.mgrid[0:no,0:no]; dx,dy=(x_-no/2)/(no/2),(y_-no/2)/(no/2); r=np.hypot(dx,dy); th=np.arctan2(dy,dx); RI=.53; fib=np.zeros_like(r)
for k_,a_ in ((17,.5),(41,.6),(83,.5),(131,.35)): fib+=a_*np.sin(k_*th+rg.uniform(0,6)+.02*k_*np.sin(r*14+rg.uniform(0,6)))
c1,c2={1:([.20,.095,.035],[.085,.038,.016]),2:([.085,.040,.020],[.032,.016,.010]),3:([.17,.235,.27],[.065,.11,.15])}[D]; c1,c2=np.array(c1),np.array(c2); t=ss(.38,.95,r/RI)[...,None]; iri=(c1*(1-t)+c2*t)*(1+.20*fib)[...,None]; iri*=(1-.75*ss(.84,1.0,r/RI))[...,None]
if D==3: iri=iri*(1-.5*gs(r/RI,.45,.10)[...,None])+np.array([.30,.24,.13])*.5*gs(r/RI,.45,.10)[...,None]
bla=np.array([.64,.60,.57])*(1-.10*ss(1.0,2.0,r/RI))[...,None]-np.array([0,.12,.12])*ss(1.5,2.1,r/RI)[...,None]; e=ss(RI+.015,RI-.015,r)[...,None]; o=bla*(1-e)+iri*e; pu=ss(.47*RI+.012,.47*RI-.012,r)[...,None]; o=o*(1-pu)+.004*pu; ly=(dy*.0+1)*(1-.45*ss(-.05,-.48,dy)); o*=ly[...,None]
Image.fromarray((slin(np.clip(o,0,1))*255).astype(np.uint8)).save(f'ojo{D}.png'); OJ=[]
for i_,pk in ((29,0),(119,0)):
    e_=P[isl==i_]; lo_,hi_=e_.min(0),e_.max(0); OJ.append([float((lo_[0]+hi_[0])/2),float((lo_[1]+hi_[1])/2),float(lo_[2])+{1:0,2:.0022,3:.0008}[D],float(max(hi_[0]-lo_[0],hi_[1]-lo_[1])/2)])
print('ojos',np.round(OJ,4))
at[int(.8535*n):,int(.70*n):int(.86*n)]=(.13,.05,.045)
Image.fromarray((at*255).clip(0,255).astype(np.uint8)).save(f'atlas{D}.png')
# relieve: poros y labios desde la claridad de la foto
h=LU(co2); h=gblur(h,1)-gblur(h,7); hh=np.zeros((n,n)); hh[Ma]=(h/np.maximum(LU(co2),.03))[i0,j0]*.0006*(1-.7*np.interp(q2[i0,j0],[0,1],[0,1]))+.000025*p1[i0,j0]; gy,gx=np.gradient(hh); esp=.00017; nm=np.stack([-gx/esp,gy/esp,np.ones((n,n))],-1); nm[~Ma]=(0,0,1); nm/=np.linalg.norm(nm,axis=2,keepdims=True); Image.fromarray(((nm*.5+.5)*255).astype(np.uint8)).save(f'normal{D}.png')
# ------------------------------------------------ qué partes quedan
pes=np.array([((isl==i).sum()<60) and UV[isl==i][:,1].mean()>.853 for i in range(isl.max()+1)]); fuera=pes[isl]|np.isin(isl,[29,60,61,91,119]); ore=(np.abs(P[:,0])>.128)|(P[:,2]>.055); T1=T[~fuera[T].any(1)&~ore[T].all(1)]
# ------------------------------------------------ pelo: mechones de cintas finas desde el borde del casco
HP,HN,HC,HT=[],[],[],[]; of=0
COL={1:lin([.43,.28,.17]),2:lin([.15,.11,.095]),3:lin([.56,.455,.335])}[D]
def hebra(raiz,pts,w,c):
    global of
    p=np.array(pts); m_=len(p); tg=np.gradient(p,axis=0); out=p-np.array([0,.20,.0]); out[:,1]*=.25; sd=np.cross(tg,out); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; nn=np.cross(sd,tg); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; nn*=np.sign((nn*out).sum(1,keepdims=True)); ww=w*2.6*np.interp(np.linspace(0,1,m_),[0,.15,.6,1],[.8,1,.8,.12])[:,None]
    HP.append(np.r_[p-sd*ww,p+nn*ww*.55,p+sd*ww]); aj=lambda v:(lambda q_:q_/np.linalg.norm(q_,axis=1,keepdims=True))(v*.6+out/np.linalg.norm(out,axis=1,keepdims=True)*.55+np.array([0,.35,0])); HN.append(np.r_[aj(nn*.6-sd*.7),aj(nn),aj(nn*.6+sd*.7)]); HC.append(np.tile(c*np.interp(np.linspace(0,1,m_),[0,.3,1],[.45,.9,1.12])[:,None],(3,1))); i=np.arange(m_-1); HT.append(np.r_[np.c_[i,i+1,i+m_],np.c_[i+1,i+m_+1,i+m_],np.c_[i+m_,i+m_+1,i+2*m_],np.c_[i+m_+1,i+2*m_+1,i+2*m_]]+of); of+=3*m_
Pf=P[piel&(P[:,2]<-.02)]
def zfrente(x,y):   # superficie de la cara en ese punto
    d=((Pf[:,:2]-[x,y])**2).sum(1); i=np.argsort(d)[:6]; return Pf[i,2].min()
mech=rg.uniform(-1,1,(64,3)); nh={1:620,2:760,3:640}[D]
for k_ in range(nh):
    t=rg.uniform(-1,1); x=t*.112; g_=int((t+1)*.5*{1:22,2:15,3:26}[D]); mc=mech[g_]; yb=.322-.075*abs(t)**2.6; la={1:.030+.012*mc[0],2:.046+.020*mc[0],3:.056+.010*mc[0]}[D]*(1+.15*rg.normal())*(1+.35*abs(t)**3); pe={1:.006*mc[1]+.005,2:.014*mc[1],3:-.018-.006*mc[1]}[D]; cx_=((g_+.5)/{1:22,2:15,3:26}[D]*2-1)*.112; nn_=9; pts=[]; fase=rg.uniform(-.3,.3)+mc[2]*3; cap=rg.uniform(0,.007)
    for s in np.linspace(0,1,nn_):
        xx_=x+pe*s**1.4+(cx_-x)*.72*s**1.3; yy_=yb-la*s
        if D==2: xx_+=.0055*np.sin(s*5.5+fase)*s; 
        zz=zfrente(np.clip(xx_,-.105,.105),min(yy_,.300))-.0030-cap*(1-.6*s)-.004*np.sin(np.pi*min(1,s*1.1))-(.004*np.sin(s*5.5+fase+1.2)*s if D==2 else 0); pts.append((xx_,yy_,zz))
    hebra(None,pts,rg.uniform(.00055,.0010),COL*rg.uniform(.6,1.35)*(1+.18*mc[2]))
for sd in (-1,1):      # patillas y nuca que asoman del casco
    for k_ in range(170 if D!=1 else 120):
        zz0=rg.uniform(-.085,-.035); x0=.113; y0=.17; l={1:.045,2:.065,3:.075}[D]*rg.uniform(.7,1.15); fa=rg.uniform(0,6)*.1; hebra(None,[(sd*(x0-.006*s+(.004*np.sin(s*5+fa) if D==2 else 0)),y0-l*s,zz0+.006*s) for s in np.linspace(0,1,8)],rg.uniform(.0006,.0010),COL*rg.uniform(.55,1.2))
for k_ in range(420):
    a_=rg.uniform(-1.15,1.15); l={1:.060,2:.085,3:.085}[D]*rg.uniform(.7,1.2); r0=rg.uniform(.098,.108); fa=rg.uniform(0,6)*.15+a_*4; hebra(None,[((r0-.012*s)*np.sin(a_)+(.005*np.sin(s*5+fa) if D==2 else 0),.155-l*s,.015+(r0+.006*s)*np.cos(a_)) for s in np.linspace(0,1,8)],rg.uniform(.0008,.0014),COL*rg.uniform(.5,1.15))
uso=np.unique(T1); r=-np.ones(len(P),int); r[uso]=np.arange(len(uso)); out=dict(OJ=np.array(OJ),P=P[uso],N=N[uso],UV=UV[uso],T=r[T1],HP=np.concatenate(HP),HN=np.concatenate(HN),HC=np.concatenate(HC),HT=np.concatenate(HT))
with open(f'cara{D}.json','w') as f_: json.dump({k:np.asarray(v).round(5).ravel().tolist() for k,v in out.items()},f_)
im=Image.new('RGB',(1800,900)); at_=Image.open(f'atlas{D}.png')
for i,a_ in enumerate((0,-.7)): v_,_,_=vista(P,N,UV,T1,at_,ang=a_,K=3300,W=900,H=900,cy=.17); im.paste(v_,(i*900,0))
im.save(f'vista{D}.jpg',quality=92); print('tris',len(T1),'pelo',len(out['HT']))
