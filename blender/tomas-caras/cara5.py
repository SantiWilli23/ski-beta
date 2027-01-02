"""Cara 1B de Tomás, con huesos y gestos, para el juego. python3 cara5.py  -> trabajo.npz y texturas; después arma5.py u|l"""
import sys; from base import *
D=2; rg=np.random.default_rng(22); n=2048; W2=2048
# ================= forma: cada rasgo se corre con suavidad (px de la foto; z en metros, menos = hacia adelante)
q0=ph.copy(); X,Y=q0[:,0].copy(),q0[:,1].copy(); Zc=np.zeros(len(P)); fr=ss(-.045,-.10,P[:,2])
def gk(c,r,p=2): return np.exp(-(np.abs((X-c[0])/r[0])**p+np.abs((Y-c[1])/r[1])**p))
def corre(c,r,dx=0,dy=0,dz=0,p=2):
    global X,Y,Zc
    k=gk(c,r,p)*fr; X,Y,Zc=X+dx*k,Y+dy*k,Zc+dz*k
def escala(c,r,sx,sy,sz=None,p=4):
    global X,Y
    k=gk(c,r,p); X,Y=X+(X-c[0])*(sx-1)*k,Y+(Y-c[1])*(sy-1)*k
def ancho(ys,fs):   # ancho de la cara según la altura
    global X
    X=512+(X-512)*(1+(np.interp(Y,ys,fs)-1)*ss(0,60,np.abs(X-512)))
OD,OI=(390,452),(634,447)
def ojos(sx,sy,dx=0,dy=0,sube=0):
    for c,s in((OD,-1),(OI,1)): escala(c,(80,46),sx,sy); corre(c,(78,46),s*dx,dy); corre((c[0]+s*50,c[1]),(34,34),0,-sube)
def boca(com,dz=0,izq=0,der=0,sx=1): escala((512,672),(150,40),sx,1); corre((402,664),(46,40),0,-com-izq); corre((628,662),(46,40),0,-com-der)
# lo que tienen todos por ser niños: nariz corta y chica, cachetes, frente redonda, boca sin pliegues
def forma():
    corre((508,582),(52,46),dz=.0165); corre((508,520),(36,50),dz=.0115); corre((508,455),(44,42),dz=.0035); escala((510,578),(80,40),.94,.92)
    for c in((345,600),(690,597)): corre(c,(70,62),dz=-.0055)
    corre((512,800),(80,46),dz=-.0030); corre((512,300),(150,70),dz=-.0030)
    ancho([380,460,560,640,720,800,830],[1.0,.985,.945,.90,.84,.76,.74]); corre((512,820),(170,90),dy=-3,dz=.0075); escala((510,565),(74,60),.84,.95); corre((510,592),(50,32),dy=-13,dz=-.0035); corre((508,530),(30,36),dz=.0030); ojos(1.05,1.07,-1,1,6); boca(-3,izq=3.5,der=0,sx=.985)
    for c in((345,600),(690,597)): corre(c,(58,50),dz=.0035)
    corre((684,443),(36,34),0,9); corre((586,452),(30,30),0,-4)   # el ojo izquierdo venía más inclinado que el otro
forma()
def mueve(Pa):  # aplica la misma deformación a otras posiciones (gestos, puntos de los párpados)
    return Pa
PV=np.c_[(CX-X)*S,EY+(CYP-Y)*S,P[:,2]+Zc]
DI=[]
# los dos ojos a la misma altura y distancia: el juego usa un solo centro, en espejo
q2_=np.c_[CX-PV[:,0]/S,CYP-(PV[:,1]-EY)/S]; cen=[]
for E_ in d['Fe']:
    k_=[np.flatnonzero(piel&(P0[:,2]<-.15))[np.argmin(((q0[piel&(P0[:,2]<-.15)]-p)**2).sum(1))] for p in E_[:16]]; cen.append(PV[k_].mean(0))
mx=(abs(cen[0][0])+abs(cen[1][0]))/2; my=(cen[0][1]+cen[1][1])/2; mz=(cen[0][2]+cen[1][2])/2
for c_,(cx_,cy_),sg in zip(cen,(OD,OI),(1,-1)): k=np.exp(-(((q0-[cx_,cy_])/[88,62])**4).sum(1))[:,None]*fr[:,None]; PV+=k*np.array([sg*mx-c_[0],my-c_[1],mz-c_[2]])
d0=warp(P0+MORF['parpadeo'])-warp(P0); guarda=(X.copy(),Y.copy(),Zc.copy()); X,Y=q0[:,0]-d0[:,0]/S,q0[:,1]-d0[:,1]/S; Zc=np.zeros(len(P)); forma(); CER=np.c_[-(X-guarda[0])*S,-(Y-guarda[1])*S,d0[:,2]+Zc-guarda[2]]; X,Y,Zc=guarda
Pf=PV; Nn=normales(Pf,T,w_)
# ================= foto
Fo=Image.open('/home/claude/n2/foto1.webp').convert('RGB'); a0=np.asarray(Fo).astype(float)/255; med=np.asarray(Fo.filter(ImageFilter.MedianFilter(11))).astype(float)/255; yy,xx=np.mgrid[0:1024,0:1024].astype(float)
e4=lambda c,r:np.exp(-(((xx-c[0])/r[0])**4+((yy-c[1])/r[1])**4))
oj=np.maximum(e4((390,450),(72,32)),e4((634,446),(72,34))); bo=e4((513,676),(138,34)); na=e4((510,588),(78,17)); qu=np.clip(oj+bo+na,0,1)[...,None]; a=med+(a0-med)*qu
fila=a[348:368].mean(0); k=np.ones(61)/61; fila=np.stack([np.convolve(np.pad(fila[:,c],30,'edge'),k,'valid') for c in range(3)],1); fila[:318]=fila[318]; fila[722:]=fila[722]; t=ss(376,352,yy)[...,None]; a=a*(1-t)+fila[None]*t
co=lin(a)
# fuera las cejas de la foto: se rellenan con la piel de alrededor
ce=[F[[46,53,52,65,55],:2]*.45+F[[70,63,105,66,107],:2]*.55, F[[276,283,282,295,285],:2]*.45+F[[300,293,334,296,336],:2]*.55]
mk=Image.new('L',(1024,1024),0); dd=ImageDraw.Draw(mk)
for c in ce:
    for s in np.linspace(0,1,60): p=ipx(c,np.array([s]))[0]; dd.ellipse((p[0]-22,p[1]-17,p[0]+22,p[1]+17),fill=255)
mk=np.asarray(mk)/255.*ss(434,424,yy); mk=np.maximum(mk,0); fu=1-(mk>.02)*1.; r_=gb3(co*fu[...,None],16)/(gblur(fu,16)[...,None]+1e-4); mb=gblur(mk,4)[...,None].clip(0,1); co=co*(1-mb)+r_*mb
# luz pareja: la sombra grande de un lado se iguala con el otro, y los brillos se apagan
hw_y=([200,330,385,452,530,590,668,750,800,826],[228,244,246,250,242,235,216,154,88,30]); den=(np.abs(xx-513)<np.interp(yy,*hw_y)-4)&(yy>205)&(yy<822); dm=gblur(den*1.,34)+1e-4; low=gb3(co*den[...,None],34)/dm[...,None]; mi=low[:,np.clip(1026-np.arange(1024),0,1023)]; gl=np.median(low[den],0); ob=.5*(low+mi); lo=LU(ob); ob=ob*(LU(gl)/np.maximum(lo,.02))[...,None]**.72; co=co*(ob/np.maximum(low,.01))
cr=np.maximum(ob,1e-4)/np.maximum(LU(ob),1e-4)[...,None]; cg=np.median(cr[den],0); co=co*(1-qu*.5)*((cr*.35+cg*.65)/cr)+co*qu*.5
bl=gb3(co,12); ex=np.clip(LU(co)/np.maximum(LU(bl),.01)-1.03,0,1)[...,None]*(1-qu); co=co*(1-ex*.9); hi=ss(.0,.35,LU(bl)/LU(gl)-1.06)[...,None]*(1-oj[...,None]); co=co*(1-hi)+bl*(LU(gl)*1.06/np.maximum(LU(bl),.01))[...,None]*hi
# piel limpia: la sombra de los pliegues que venía en la foto se va; queda el detalle fino y una variación suave
fe=np.clip(np.maximum.reduce([e4((390,447),(76,37)),e4((634,443),(76,38)),e4((513,677),(124,25)),e4((510,589),(66,15))]),0,1)[...,None]; plie=np.clip(e4((396,636),(30,40))+e4((640,632),(30,40))+e4((391,484),(60,12))+e4((634,480),(60,12)),0,1)[...,None]; det=np.clip(co/np.maximum(gb3(co,10),.01),.955,1.035); det=det*(1-plie)+np.clip(det,.97,1.03)*plie; sua=np.median(co[den&(fe[...,0]<.05)],0)*(np.maximum(gb3(co*den[...,None],70)/(gblur(den*1.,70)[...,None]+1e-4),.01)/gl)**.35; lim=sua*det; lim=lim*(1-.10*np.exp(-(((xx-512)/34)**2+((yy-622)/22)**2))[...,None]); co=co*fe+lim*(1-fe)
sk=np.median(co[den&(fe[...,0]<.05)],0); nk=e4((510,586),(70,20))[...,None]; co=co*(1-nk)+nk*np.maximum(co,.0)**.62*sk**.38
# alrededor del ojo: sin el brillo blanco del párpado ni los cortes de color de la foto
for c_ in((390,424),(634,420)): k_=e4(c_,(84,17))[...,None]; co=co*(1-k_)+k_*(np.minimum(LU(co),LU(sk)*.97)/np.maximum(LU(co),.01))[...,None]*(co*.4+.6*LU(co)[...,None]*sk/LU(sk))
ar_=np.clip(e4((390,452),(104,62))+e4((634,447),(104,62)),0,1)*(1-np.clip(e4((390,449),(66,24))+e4((634,445),(66,24)),0,1)); ar_=ar_[...,None]; co=co*(1-ar_)+gb3(co,9)*ar_
# el color parejo: lo gris verdoso sobre el labio y la pera toma el tono de la piel
k_=((1-fe[...,0])*(.55+.45*np.clip(e4((512,628),(110,24))+e4((512,735),(110,45)),0,1)))[...,None]; co=co*(1-k_)+LU(co)[...,None]*sk/LU(sk)*k_
# tono
piel_c=gl/LU(gl); TO={1:np.array([1.0,.955,.90]),2:np.array([.97,.90,.82]),3:np.array([.86,.745,.64])}[D]; co=co*TO
CH={1:.48,2:.13,3:.10}[D]; rub=np.clip(np.exp(-(((xx-330)/78)**2+((yy-590)/58)**2))+np.exp(-(((xx-706)/78)**2+((yy-587)/58)**2))+.55*np.exp(-(((xx-510)/40)**2+((yy-570)/28)**2)),0,1)[...,None]*(1-qu); co=co*(1-rub*CH*np.array([.05,.62,.60]))
def g2(x): return np.stack([np.asarray(Image.fromarray(x[...,c].astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)) for c in range(x.shape[2])],-1)
co2=g2(co).clip(0,1); q2=g2(qu)[...,0]; y2,x2=np.mgrid[0:W2,0:W2]/2.; rn=np.random.default_rng(1); nz=rn.normal(size=(W2,W2)); p1=gblur(nz,1.0); p1/=p1.std(); p2=gblur(nz[::-1],4); p2/=p2.std(); p3=gblur(rn.normal(size=(512,512)),5); p3/=p3.std(); p3=np.asarray(Image.fromarray(p3.astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)); pr_=rn.random((W2,W2))>.9965; poro=gblur(pr_*1.,1.35); poro/=poro.max(); poro=np.clip(poro*1.6,0,1)*np.exp(-((x2-511)/95)**4-((y2-560)/75)**4)**.5
p4=gblur(rn.normal(size=(512,512)),14); p4/=p4.std(); p4=np.asarray(Image.fromarray(p4.astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)); co2*=(1+(1-.7*q2)*(.010*p1+.008*p2-.026*poro))[...,None]; co2*=1+np.stack([p3*.012+p4*.007,-p3*.009-p4*.009,-p3*.012-p4*.006],-1)*(1-q2)[...,None]
def capa(dib,col,esc=4):
    global co2
    im=Image.new('L',(1024*esc,1024*esc),0); dib(ImageDraw.Draw(im),esc); m_=np.asarray(im.resize((W2,W2),Image.BOX)).astype(float)/255; co2=co2*(1-m_[...,None])+np.array(col)*m_[...,None]
# pecas naturales, pocas y de distinto tamaño
PE={1:150,2:230,3:0}[D]
for _ in range(PE):
    fx,fy=rg.normal(511,80),rg.normal(536,26); 
    if abs(fx-511)<30 and fy>570: continue
    r=rg.choice([1.1,1.4,1.8,2.4],p=[.45,.3,.18,.07])*rg.uniform(.85,1.2); i0,i1,j0,j1=int(2*fy-14),int(2*fy+15),int(2*fx-14),int(2*fx+15); k2=np.exp(-(((x2[i0:i1,j0:j1]-fx)**2+(y2[i0:i1,j0:j1]-fy)**2)/r**2)**1.3)[...,None]*rg.uniform(.16,.48); co2[i0:i1,j0:j1]*=1-k2*np.array([.42,.62,.76])
# cejas: pelo a pelo, tupidas pero de niño
def ceja(eje,gro,col,nn_,lar,al,dy=0,arco=0,lev=0):
    global ejes; eje=np.array(eje)[::-1].copy()   # de adentro hacia afuera
    tt=np.linspace(0,1,5); eje[:,1]+=dy-arco*np.sin(np.pi*tt)+lev*(1-tt); ejes.append(eje.copy())
    def som(d,e):
        for s in np.linspace(.0,1,140): p=ipx(eje,np.array([s]))[0]; r=gro*np.interp(s,[0,.15,.6,1],[.6,1,.8,.18])*.8; d.ellipse([(p[0]-r)*e,(p[1]-r)*e,(p[0]+r)*e,(p[1]+r)*e],fill=int(255*al*.62))
    im=Image.new('L',(2048,2048),0); som(ImageDraw.Draw(im),2); ms=gblur(np.asarray(im)/255.,5); global co2; co2=co2*(1-ms[...,None])+np.array(col)*1.25*ms[...,None]
    def pel(d,e):
        for _ in range(nn_):
            s=rg.random()**.9; p=ipx(eje,np.array([s]))[0]; tg=ipx(eje,np.array([min(s+.06,1)]))[0]-ipx(eje,np.array([max(s-.06,0)]))[0]; tg/=np.linalg.norm(tg)+1e-9; up=np.array([tg[1],-tg[0]]); up=up if up[1]<0 else -up; w=gro*np.interp(s,[0,.15,.6,1],[.62,1,.8,.18]); o=np.clip(rg.normal()*.45,-1,1); c=p+up*o*w; an=np.interp(s,[0,.2,.5,1],[1.35,.75,.30,.05])-o*.45; di=tg*np.cos(an)+up*np.sin(an); l=lar*rg.uniform(.65,1.2)*np.interp(s,[0,.2,.7,1],[.75,1,1,.7]); pts=[c+di*l*v-up*v*v*l*.25 for v in np.linspace(0,1,5)]; d.line([tuple(x*e) for x in pts],fill=int(rg.uniform(120,250)*al),width=int(rg.choice([2,3,3])))
    capa(pel,col)
ejes=[]
cc={1:[.25,.15,.09],2:[.215,.13,.08],3:[.13,.082,.056]}[D]
for i,c in enumerate(ce): ceja(c,{1:11,2:9.5,3:14}[D],lin(cc),{1:900,2:700,3:1300}[D],{1:15,2:14,3:17}[D],{1:.85,2:.85,3:.95}[D],dy={1:-4,2:-7,3:4}[D],arco={1:3,2:8 if i==0 else 4,3:-2}[D],lev={1:-1,2:3,3:0}[D])
# pestañas de arriba: línea pegada al borde y pelitos cortos
def pest(E,fu,l):
    E=E[:16]; cx=E[:,0].mean(); o=E[E[:,1]<=np.interp(E[:,0],[E[:,0].min(),E[:,0].max()],[E[E[:,0].argmin(),1],E[E[:,0].argmax(),1]])+.5]; o=o[np.argsort(o[:,0])]
    def dib(d,e):
        c=ipx(o,np.linspace(0,1,40)); d.line([tuple(p*e) for p in c-[0,1.2]],fill=int(230*fu),width=int(3.2*e))
        for s in np.linspace(.03,.97,54): p=ipx(o,np.array([s]))[0]; dx=(p[0]-cx)/45; q=p+np.array([dx*l*.8,-l*(1-.3*abs(dx))])*rg.uniform(.6,1.1); d.line([tuple(p*e),tuple(((p+q)/2+[0,1.4])*e),tuple(q*e)],fill=int(190*fu),width=3)
    capa(dib,lin(np.array([.085,.055,.042])))
for E_ in d['Fe']: pest(E_,{1:.8,2:.75,3:.9}[D],{1:9,2:2.6,3:10}[D])
# ================= al atlas
at=np.asarray(g.img(0).convert('RGB').resize((n,n))).astype(float)/255; Tp=T[piel[T].all(1)]; XA,Ma,It=rasU(UV,Tp,np.c_[q0,Nn,Pf,P0,CER,normales(Pf+CER*(np.minimum(np.linalg.norm(Pf-[.0501,.204,-.134],axis=1),np.linalg.norm(Pf-[-.0501,.204,-.134],axis=1))<.05)[:,None],T,w_)],n); q=XA[Ma].astype(float); px,py=q[:,0],q[:,1]; hw=np.interp(py,*hw_y); cxx=np.interp(py,[200,452,668,800,826],[513,513,513,514,515]); pxs=cxx+np.clip(px-cxx,-hw+10,hw-10); pys=np.clip(py,212,812)
def toma(I,px,py):
    ix,iy=(px*2).clip(0,W2-2),(py*2).clip(0,W2-2); i0,j0=iy.astype(int),ix.astype(int); u,v=(ix-j0)[:,None],(iy-i0)[:,None]; return (I[i0,j0]*(1-u)+I[i0,j0+1]*u)*(1-v)+(I[i0+1,j0]*(1-u)+I[i0+1,j0+1]*u)*v
c=toma(co2,pxs,pys)
# lo que queda detrás del borde del párpado: rosado, no el ojo de la foto
for E_ in d['Fe']:
    E_=E_[:16]; im=Image.new('L',(2048,2048),0); ImageDraw.Draw(im).polygon([tuple(p*2) for p in E_[np.argsort(np.arctan2(E_[:,1]-E_[:,1].mean(),E_[:,0]-E_[:,0].mean()))]],fill=255); w=toma((gblur(np.asarray(im)/255.,1.6))[...,None],pxs,pys); c=c*(1-w)+lin(np.array([.70,.47,.42]))*{1:1,2:.95,3:.8}[D]*w
lisa=g2(gb3(co*den[...,None],26)/(gblur(den*1.,26)[...,None]+1e-4)); fue=ss(-34,6,np.abs(px-cxx)-hw)[:,None]; pq=cxx+np.clip(px-cxx,-hw+44,hw-44); r5=gblur(np.random.default_rng(7).normal(size=(n,n)),1.5); r5/=r5.std(); c=c*(1-fue)+toma(lisa,pq,pys)*.97*(1+.03*r5[Ma])[:,None]*fue
# párpado de arriba pintado sobre la malla cerrada: piel hasta el borde, línea de pestañas en el canto y rosado por dentro
lc=np.linalg.norm(q[:,11:14],axis=1)*(q[:,12]<0)*(py<520); nc=q[:,16]/np.linalg.norm(q[:,14:17],axis=1); mp=ss(.0006,.0022,lc)[:,None]; base_=sk*TO*np.array([.97,.90,.88])*(1+.02*r5[Ma])[:,None]*(1-.10*ss(.004,.012,lc))[:,None]
tin=(ss(-.62,-.42,nc)*ss(.0028,.0050,lc))[:,None]; den2=ss(.10,.35,nc)[:,None]; cp=base_*(1-tin)+lin(np.array([.13,.085,.07]))*tin; cp=cp*(1-den2)+lin(np.array([.66,.43,.39]))*den2; c=c*(1-mp)+cp*mp
bajo=ss(.35,.85,-q[:,3]/np.linalg.norm(q[:,2:5],axis=1))*ss(765,800,py); c*=(1-.22*bajo)[:,None]
den_=(np.abs(P0[:,0])<.034)&(np.abs(P0[:,1]-1.285)<.022)&(P0[:,2]>np.interp(np.abs(P0[:,0]),[0,.034],[-.2235,-.205])+.006)   # por dentro de la boca
nx=np.c_[450-q[:,8]*K,500-(q[:,9]-1.33)*K]; di=(np.abs(q[:,8])<.032)&(np.abs(nx[:,1]-672)<46)&(q[:,10]>np.minimum.reduce([zn(nx+[0,o_]) for o_ in(-14,0,14)])+.0070); c[di]=lin(np.array([.36,.13,.12]))
z_=np.zeros((n,n,3),np.float32); z_[Ma]=slin(np.clip(c,0,1)); z_=dilata(z_,Ma,6); M2=Ma.copy()
for _ in range(6): M2|=np.roll(M2,1,0)|np.roll(M2,-1,0)|np.roll(M2,1,1)|np.roll(M2,-1,1)
at[M2]=z_[M2]; at[int(.853*n):,int(.69*n):]=(.20,.065,.06); Image.fromarray((at*255).clip(0,255).astype(np.uint8)).save(f'atlas{D}.png')
# relieve fino
h=LU(co2); h=gblur(h,1)-gblur(h,6); iy,ix=(pys*2).clip(0,W2-1).astype(int),(pxs*2).clip(0,W2-1).astype(int); hh=np.zeros((n,n)); hh[Ma]=(h/np.maximum(LU(co2),.05))[iy,ix]*.00016*np.interp(q2[iy,ix],[.3,.9],[0,1])+((.000006*p1+.000004*p2-.00005*poro)[iy,ix])*(1-fue[:,0]); gy,gx=np.gradient(hh); nm=np.stack([-gx/.00017,gy/.00017,np.ones((n,n))],-1); nm[~Ma]=(0,0,1); nm/=np.linalg.norm(nm,axis=2,keepdims=True); Image.fromarray(((nm*.5+.5)*255).astype(np.uint8)).save(f'normal{D}.png')
# rugosidad: frente, nariz y labios con más brillo que los cachetes
rz=np.full((n,n),.66); ru=.66-.13*np.exp(-(((px-512)/120)**2+((py-300)/70)**2))-.15*np.exp(-(((px-510)/26)**2+((py-540)/60)**2))+.03*p2[iy,ix]+.05*poro[iy,ix]; lab_=np.exp(-(((px-514)/100)**4+((py-677)/20)**4)); ru=ru*(1-lab_)+.40*lab_; rz[Ma]=ru; rz=dilata(rz.astype(np.float32),Ma,6); rz[int(.853*n):,int(.69*n):]=.30
at=np.asarray(Image.open(f'atlas{D}.png')).astype(float)/255
for u0,c_ in ((.75,[.66,.235,.215]),(.80,[.74,.33,.32]),(.85,[.50,.165,.15]),(.90,[.95,.90,.80]),(.95,[1,1,1])): at[int(.87*n):int(.99*n),int((u0-.022)*n):int((u0+.022)*n)]=slin(np.array(c_))
rz[int(.87*n):int(.99*n),int(.93*n):]=.62; rz[int(.87*n):int(.99*n),int(.72*n):int(.775*n)]=.97; rz[int(.87*n):int(.99*n),int(.825*n):int(.875*n)]=.42
Image.fromarray((at*255).clip(0,255).astype(np.uint8)).save('atlas5.png'); Image.fromarray((rz*255).clip(0,255).astype(np.uint8)).save('rug5.png')
# ================= pelo: tarjetas con mechones pintados
HP,HN,HU,HC,HT,HS,HG=[],[],[],[],[],[],[]; of=0; GR=0; COL=lin({1:[.50,.325,.20],2:[.445,.285,.17],3:[.33,.215,.14]}[D])
def tarjeta(pts,w,out,col,var=None,cur=.18):
    global of
    p=np.array(pts,float); m_=len(p); tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; out=np.broadcast_to(np.array(out,float),p.shape); sd=np.cross(tg,out); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; nn=np.cross(sd,tg); nn*=np.sign((nn*out).sum(1,keepdims=True)+1e-9); w=np.broadcast_to(w,m_)[:,None]; var=rg.integers(0,6) if var is None else var; s=np.linspace(0,1,m_); u0,u1=var/8+.004,(var+1)/8-.004
    if rg.random()<.5: u0,u1=u1,u0
    for j,(a_,b_) in enumerate(((-.5,0),(0,1),(.5,0))): HP.append(p+sd*w*a_+nn*w*cur*b_); HN.append(nn*.8+sd*a_*.9+out*.25); HU.append(np.c_[np.full(m_,u0+(u1-u0)*(a_+.5)),s]); HS.append(s); HG.append(np.full(m_,GR)); HC.append(col*np.interp(s,[0,.25,1],[.50,.92,1.12])[:,None])
    i=np.arange(m_-1)
    for j in(0,1): HT.append(np.r_[np.c_[i,i+1,i+m_],np.c_[i+1,i+m_+1,i+m_]]+of+j*m_)
    of+=3*m_
pf=Pf[piel&(Pf[:,2]<-.02)]
def piso(x,y):
    dd_=((pf[:,:2]-[x,y])**2).sum(1); i=np.argsort(dd_)[:8]; w=1/(dd_[i]+1e-6); return (pf[i,2]*w).sum()/w.sum()
BR=lambda x:.318-.055*np.abs(x/.112)**2.4     # borde del casco
if D in(1,2):
    capas={1:[(36,.060,.022,.0015),(36,.056,.017,.0040),(34,.050,.011,.0065)],2:[(30,.064,.019,.0015),(34,.060,.014,.0055),(36,.054,.009,.0105)]}[D]
    for ci,(nk,la,an,alt) in enumerate(capas):
        for k_ in range(nk):
            x=((k_+.5+rg.uniform(-.35,.35))/nk*2-1)*.112; ab=abs(x)/.112; l=la*rg.uniform(.66,1.18)*(1+.30*ab**3); ba=rg.uniform(.9,1.1)
            if D==1: pe=(.030*(1-.55*ab)+.005*rg.normal()); oy=0
            else: pe=(.020 if x>-.02 else -.018)*(1-.3*ab)+.007*rg.normal(); oy=rg.uniform(0,6)
            pts=[]
            for s in np.linspace(0,1,10):
                X_=x+pe*s**1.5; Y_=BR(x)+.004-l*(s if D==1 else s*(1-.10*s)); 
                if D==2: X_+=.0042*np.sin(s*5+oy)*s
                X_=np.clip(X_,-.109,.109); Z_=piso(X_,min(Y_,.300))-alt*np.sin(np.pi*min(1,.18+s*.82))-.0012-({1:.0006,2:.0045}[D]*s*s*(ci*.8+.2)); pts.append((X_,Y_,Z_))
            sx=np.clip(x/.16,-.8,.8); tarjeta(pts,an*np.interp(np.linspace(0,1,10),[0,.5,1],[1,1,.72])*ba,(sx,.10,-np.sqrt(1-sx*sx)),COL*rg.uniform(.80,1.18)*(1-.10*(2-ci)))
else:
    for k_ in range(40):      # capa de abajo, para que no se vea la piel entre los crespos
        x=((k_+.5)/40*2-1)*.111; sx=np.clip(x/.16,-.8,.8); l=rg.uniform(.020,.032)*(1+.3*(abs(x)/.112)**2); tarjeta([(x,BR(x)+.006-l*s,piso(np.clip(x,-.108,.108),min(BR(x)+.006-l*s,.300))-.0014) for s in np.linspace(0,1,6)],.020,(sx,.1,-np.sqrt(1-sx*sx)),COL*.62)
    for k_ in range(210):     # crespos: cintas enroscadas
        x=rg.uniform(-1,1)*.110; ab=abs(x)/.112; l=rg.uniform(.022,.044)*(1+.3*ab**2); R_=rg.uniform(.0040,.0066); vu=rg.uniform(1.6,2.5); f0=rg.uniform(0,6.3); sg=rg.choice([-1,1]); al=rg.uniform(.002,.011); pts=[]; sx=np.clip(x/.16,-.8,.8); ou=np.array([sx,.10,-np.sqrt(1-sx*sx)]); la_=np.array([ou[2],0,-ou[0]]); m_=26; outs=[]
        for s in np.linspace(0,1,m_): X_=x+.006*np.sin(f0)*s; Y_=BR(x)+.006-l*s; r_=R_*np.interp(s,[0,.15,1],[.5,1,.75]); an=f0+sg*vu*6.28*s; rad=ou*np.cos(an)+la_*np.sin(an); pts.append(np.array([X_,Y_,piso(np.clip(X_,-.108,.108),min(Y_,.300))-al-R_*.8])+rad*r_); outs.append(rad*.8+ou*.5)
        tarjeta(pts,.0062*np.interp(np.linspace(0,1,m_),[0,.8,1],[1,1,.5]),np.array(outs),COL*rg.uniform(.72,1.25),var=rg.integers(0,3),cur=.12)
GR=1   # patillas y nuca
for sd_ in(-1,1):
    for k_ in range(22):
        z0=rg.uniform(-.090,-.030); l={1:.046,2:.066,3:.048}[D]*rg.uniform(.75,1.1); oy=rg.uniform(0,6); on=.004 if D>1 else .001; pts=[(sd_*(.1145-.004*s+on*np.sin(s*6+oy)*s),.180-l*s,z0+.008*s+on*np.cos(s*6+oy)*s) for s in np.linspace(0,1,9)]; tarjeta(pts,.016,(sd_,0,-.25),COL*rg.uniform(.6,1.0))
for k_ in range(64):
    a_=rg.uniform(-1.2,1.2); l={1:.060,2:.090,3:.070}[D]*rg.uniform(.75,1.1); oy=rg.uniform(0,6); on=.005 if D>1 else .001; r0=rg.uniform(.098,.108); tarjeta([((r0-.010*s)*np.sin(a_)+on*np.sin(s*6+oy)*s,.158-l*s,.015+(r0+.006*s)*np.cos(a_)) for s in np.linspace(0,1,8)],.022,(np.sin(a_),0,np.cos(a_)),COL*rg.uniform(.55,1.0))

HN=np.concatenate(HN); HN/=np.linalg.norm(HN,axis=1,keepdims=True)
np.savez('trabajo.npz',CER=CER,ce0=ejes[0],ce1=ejes[1],Pf=Pf,q0=q0,P0=P0,UV=UV,T=T,isl=isl,piel=piel,w=w_,HP=np.concatenate(HP),HN=HN,HU=np.concatenate(HU),HC=np.concatenate(HC),HT=np.concatenate(HT),HS=np.concatenate(HS),HG=np.concatenate(HG),Fe=d['Fe'],mx=mx,my=my)
