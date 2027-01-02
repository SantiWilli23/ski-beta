"""Segunda ronda de caras de Tomás: 1=1A redondo, 2=1B travieso, 3=1C tranquilo. python3 caras2.py N"""
import sys; from base import *
D=int(sys.argv[1]); rg=np.random.default_rng(20+D); n=2048; W2=2048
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
corre((508,582),(52,46),dz=.0165); corre((508,520),(36,50),dz=.0115); corre((508,455),(44,42),dz=.0035); escala((510,578),(80,40),.94,.92)
for c in((345,600),(690,597)): corre(c,(70,62),dz=-.0055)
corre((512,800),(80,46),dz=-.0030); corre((512,300),(150,70),dz=-.0030)
if D==1:    # redondo
    ancho([440,540,620,700,780,830],[1.0,1.015,1.045,1.09,1.13,1.10]); corre((512,815),(190,75),dy=-20); escala((510,568),(78,58),.88,.86); corre((510,575),(70,56),dy=-8,dz=.0015); ojos(1.17,1.15,3,1); boca(5,sx=.97)
    for c in((338,612),(697,609)): corre(c,(66,58),dz=-.0060)
elif D==2:  # alargado y pillo
    ancho([380,460,560,640,720,800,830],[1.0,.985,.945,.90,.84,.76,.74]); corre((512,820),(170,90),dy=-3,dz=.0075); escala((510,565),(74,60),.84,.95); corre((510,592),(50,32),dy=-13,dz=-.0035); corre((508,530),(30,36),dz=.0030); ojos(1.05,1.02,-1,0,6); boca(3,sx=1.02)
    for c in((345,600),(690,597)): corre(c,(58,50),dz=.0035)
else:       # ancho y tranquilo
    ancho([380,460,560,640,720,790,830],[1.02,1.03,1.05,1.08,1.11,1.14,1.12]); corre((512,820),(200,60),dy=-6); escala((510,575),(84,56),1.24,1.0); corre((510,578),(40,36),dz=-.0010); corre((508,500),(26,46),dz=.0020); ojos(1.08,.92,4,2,-3); boca(0,izq=9,der=1,sx=1.06); escala((512,676),(150,34),1,1.14)
def mueve(Pa):  # aplica la misma deformación a otras posiciones (gestos, puntos de los párpados)
    return Pa
PV=np.c_[(CX-X)*S,EY+(CYP-Y)*S,P[:,2]+Zc]
DI=[]
if D==2:    # sonrisa abierta: los labios se separan y asoman los dientes de arriba
    xr=(q0[:,0]-515)/96; ab=np.clip(1-np.abs(xr)**2.4,0,1)**.8; ys=np.interp(q0[:,0],[400,452,512,575,630],[663,670,677,671,661]); pro=P0[:,2]-(-.2235+.018*(P0[:,0]/.034)**2); bajo_=np.where(P0[:,1]<1.33+(500-672)/3600,1.,0.)
    dyy=q0[:,1]-ys; up=(1-bajo_)*ss(-46,-4,dyy)*ab*5.5; dn=bajo_*np.where(dyy>10,ss(150,16,dyy),1)*ab*18; PV[:,1]+=piel*fr*(up-dn)*S; PV[:,2]+=piel*fr*bajo_*ss(150,10,dyy)*ab*.0030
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
fe=np.clip(np.maximum.reduce([e4((390,447),(76,37)),e4((634,443),(76,38)),e4((513,677),(124,25)),e4((510,589),(66,15))]),0,1)[...,None]; det=np.clip(co/np.maximum(gb3(co,8),.01),  .93,1.05); sua=np.median(co[den&(fe[...,0]<.05)],0)*(np.maximum(gb3(co*den[...,None],70)/(gblur(den*1.,70)[...,None]+1e-4),.01)/gl)**.35; lim=sua*det; lim=lim*(1-.10*np.exp(-(((xx-512)/34)**2+((yy-622)/22)**2))[...,None]); co=co*fe+lim*(1-fe)
sk=np.median(co[den&(fe[...,0]<.05)],0); nk=e4((510,586),(70,20))[...,None]; co=co*(1-nk)+nk*np.maximum(co,.0)**.62*sk**.38
# tono
piel_c=gl/LU(gl); TO={1:np.array([1.0,.955,.90]),2:np.array([.97,.90,.82]),3:np.array([.86,.745,.64])}[D]; co=co*TO
CH={1:.48,2:.13,3:.10}[D]; rub=np.clip(np.exp(-(((xx-330)/78)**2+((yy-590)/58)**2))+np.exp(-(((xx-706)/78)**2+((yy-587)/58)**2))+.55*np.exp(-(((xx-510)/40)**2+((yy-570)/28)**2)),0,1)[...,None]*(1-qu); co=co*(1-rub*CH*np.array([.05,.62,.60]))
def g2(x): return np.stack([np.asarray(Image.fromarray(x[...,c].astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)) for c in range(x.shape[2])],-1)
co2=g2(co).clip(0,1); q2=g2(qu)[...,0]; y2,x2=np.mgrid[0:W2,0:W2]/2.; rn=np.random.default_rng(1); nz=rn.normal(size=(W2,W2)); p1=gblur(nz,1.0); p1/=p1.std(); p2=gblur(nz[::-1],4); p2/=p2.std(); p3=gblur(rn.normal(size=(512,512)),5); p3/=p3.std(); p3=np.asarray(Image.fromarray(p3.astype(np.float32),'F').resize((W2,W2),Image.BICUBIC)); co2*=(1+(1-.7*q2)*(.018*p1+.014*p2))[...,None]; co2*=1+np.stack([p3*.012,-p3*.012,-p3*.012],-1)*(1-q2)[...,None]
def capa(dib,col,esc=4):
    global co2
    im=Image.new('L',(1024*esc,1024*esc),0); dib(ImageDraw.Draw(im),esc); m_=np.asarray(im.resize((W2,W2),Image.BOX)).astype(float)/255; co2=co2*(1-m_[...,None])+np.array(col)*m_[...,None]
# pecas naturales, pocas y de distinto tamaño
PE={1:150,2:46,3:0}[D]
for _ in range(PE):
    fx,fy=rg.normal(511,88),rg.normal(538,24); 
    if abs(fx-511)<30 and fy>570: continue
    r=rg.uniform(1.1,2.9); i0,i1,j0,j1=int(2*fy-14),int(2*fy+15),int(2*fx-14),int(2*fx+15); k2=np.exp(-(((x2[i0:i1,j0:j1]-fx)**2+(y2[i0:i1,j0:j1]-fy)**2)/r**2)**1.3)[...,None]*rg.uniform(.28,.66); co2[i0:i1,j0:j1]*=1-k2*np.array([.42,.62,.76])
# cejas: pelo a pelo, tupidas pero de niño
def ceja(eje,gro,col,nn_,lar,al,dy=0,arco=0,lev=0):
    eje=np.array(eje)[::-1].copy()   # de adentro hacia afuera
    tt=np.linspace(0,1,5); eje[:,1]+=dy-arco*np.sin(np.pi*tt)+lev*(1-tt)
    def som(d,e):
        for s in np.linspace(.0,1,140): p=ipx(eje,np.array([s]))[0]; r=gro*np.interp(s,[0,.15,.6,1],[.6,1,.8,.18])*.8; d.ellipse([(p[0]-r)*e,(p[1]-r)*e,(p[0]+r)*e,(p[1]+r)*e],fill=int(255*al*.62))
    im=Image.new('L',(2048,2048),0); som(ImageDraw.Draw(im),2); ms=gblur(np.asarray(im)/255.,5); global co2; co2=co2*(1-ms[...,None])+np.array(col)*1.25*ms[...,None]
    def pel(d,e):
        for _ in range(nn_):
            s=rg.random()**.9; p=ipx(eje,np.array([s]))[0]; tg=ipx(eje,np.array([min(s+.06,1)]))[0]-ipx(eje,np.array([max(s-.06,0)]))[0]; tg/=np.linalg.norm(tg)+1e-9; up=np.array([tg[1],-tg[0]]); up=up if up[1]<0 else -up; w=gro*np.interp(s,[0,.15,.6,1],[.62,1,.8,.18]); o=np.clip(rg.normal()*.45,-1,1); c=p+up*o*w; an=np.interp(s,[0,.2,.5,1],[1.35,.75,.30,.05])-o*.45; di=tg*np.cos(an)+up*np.sin(an); l=lar*rg.uniform(.65,1.2)*np.interp(s,[0,.2,.7,1],[.75,1,1,.7]); pts=[c+di*l*v-up*v*v*l*.25 for v in np.linspace(0,1,5)]; d.line([tuple(x*e) for x in pts],fill=int(rg.uniform(120,250)*al),width=int(rg.choice([2,3,3])))
    capa(pel,col)
cc={1:[.25,.15,.09],2:[.215,.13,.08],3:[.13,.082,.056]}[D]
for i,c in enumerate(ce): ceja(c,{1:11,2:9.5,3:14}[D],lin(cc),{1:900,2:700,3:1300}[D],{1:15,2:14,3:17}[D],{1:.85,2:.85,3:.95}[D],dy={1:-4,2:-7,3:4}[D],arco={1:3,2:8 if i==0 else 4,3:-2}[D],lev={1:-1,2:3,3:0}[D])
# pestañas de arriba: línea pegada al borde y pelitos cortos
def pest(E,fu,l):
    E=E[:16]; cx=E[:,0].mean(); o=E[E[:,1]<=np.interp(E[:,0],[E[:,0].min(),E[:,0].max()],[E[E[:,0].argmin(),1],E[E[:,0].argmax(),1]])+.5]; o=o[np.argsort(o[:,0])]
    def dib(d,e):
        c=ipx(o,np.linspace(0,1,40)); d.line([tuple(p*e) for p in c-[0,1.2]],fill=int(230*fu),width=int(3.2*e))
        for s in np.linspace(.03,.97,54): p=ipx(o,np.array([s]))[0]; dx=(p[0]-cx)/45; q=p+np.array([dx*l*.8,-l*(1-.3*abs(dx))])*rg.uniform(.6,1.1); d.line([tuple(p*e),tuple(((p+q)/2+[0,1.4])*e),tuple(q*e)],fill=int(190*fu),width=3)
    capa(dib,lin(np.array([.085,.055,.042])))
for E_ in d['Fe']: pest(E_,{1:.8,2:.75,3:.9}[D],{1:9,2:8,3:10}[D])
# ================= al atlas
at=np.asarray(g.img(0).convert('RGB').resize((n,n))).astype(float)/255; Tp=T[piel[T].all(1)]; XA,Ma,It=rasU(UV,Tp,np.c_[q0,Nn,Pf,P0],n); q=XA[Ma].astype(float); px,py=q[:,0],q[:,1]; hw=np.interp(py,*hw_y); cxx=np.interp(py,[200,452,668,800,826],[513,513,513,514,515]); pxs=cxx+np.clip(px-cxx,-hw+10,hw-10); pys=np.clip(py,212,812)
def toma(I,px,py):
    ix,iy=(px*2).clip(0,W2-2),(py*2).clip(0,W2-2); i0,j0=iy.astype(int),ix.astype(int); u,v=(ix-j0)[:,None],(iy-i0)[:,None]; return (I[i0,j0]*(1-u)+I[i0,j0+1]*u)*(1-v)+(I[i0+1,j0]*(1-u)+I[i0+1,j0+1]*u)*v
c=toma(co2,pxs,pys)
# lo que queda detrás del borde del párpado: rosado, no el ojo de la foto
for E_ in d['Fe']:
    E_=E_[:16]; im=Image.new('L',(2048,2048),0); ImageDraw.Draw(im).polygon([tuple(p*2) for p in E_[np.argsort(np.arctan2(E_[:,1]-E_[:,1].mean(),E_[:,0]-E_[:,0].mean()))]],fill=255); w=toma((gblur(np.asarray(im)/255.,1.6))[...,None],pxs,pys); c=c*(1-w)+lin(np.array([.70,.47,.42]))*{1:1,2:.95,3:.8}[D]*w
lisa=g2(gb3(co*den[...,None],26)/(gblur(den*1.,26)[...,None]+1e-4)); fue=ss(-34,6,np.abs(px-cxx)-hw)[:,None]; pq=cxx+np.clip(px-cxx,-hw+44,hw-44); r5=gblur(np.random.default_rng(7).normal(size=(n,n)),1.5); r5/=r5.std(); c=c*(1-fue)+toma(lisa,pq,pys)*.97*(1+.03*r5[Ma])[:,None]*fue
bajo=ss(.35,.85,-q[:,3]/np.linalg.norm(q[:,2:5],axis=1))*ss(765,800,py); c*=(1-.22*bajo)[:,None]
den_=(np.abs(P0[:,0])<.034)&(np.abs(P0[:,1]-1.285)<.022)&(P0[:,2]>np.interp(np.abs(P0[:,0]),[0,.034],[-.2235,-.205])+.006)   # por dentro de la boca
nx=np.c_[450-q[:,8]*K,500-(q[:,9]-1.33)*K]; di=(np.abs(q[:,8])<.032)&(np.abs(nx[:,1]-672)<46)&(q[:,10]>np.minimum.reduce([zn(nx+[0,o_]) for o_ in(-14,0,14)])+.0070); c[di]=lin(np.array([.36,.13,.12]))
z_=np.zeros((n,n,3),np.float32); z_[Ma]=slin(np.clip(c,0,1)); z_=dilata(z_,Ma,6); M2=Ma.copy()
for _ in range(6): M2|=np.roll(M2,1,0)|np.roll(M2,-1,0)|np.roll(M2,1,1)|np.roll(M2,-1,1)
at[M2]=z_[M2]; at[int(.853*n):,int(.69*n):]=(.20,.065,.06); Image.fromarray((at*255).clip(0,255).astype(np.uint8)).save(f'atlas{D}.png')
# relieve fino
h=LU(co2); h=gblur(h,1)-gblur(h,6); iy,ix=(pys*2).clip(0,W2-1).astype(int),(pxs*2).clip(0,W2-1).astype(int); hh=np.zeros((n,n)); hh[Ma]=(h/np.maximum(LU(co2),.05))[iy,ix]*.00016*np.interp(q2[iy,ix],[.3,.9],[0,1])+.000012*p1[iy,ix]; gy,gx=np.gradient(hh); nm=np.stack([-gx/.00017,gy/.00017,np.ones((n,n))],-1); nm[~Ma]=(0,0,1); nm/=np.linalg.norm(nm,axis=2,keepdims=True); Image.fromarray(((nm*.5+.5)*255).astype(np.uint8)).save(f'normal{D}.png')
# ================= ojos
no=512; y_,x_=np.mgrid[0:no,0:no]; dx,dy=(x_-no/2)/(no/2),(y_-no/2)/(no/2); r=np.hypot(dx,dy); th=np.arctan2(dy,dx); RI=.60; fib=sum(a_*np.sin(k_*th+rg.uniform(0,6)+.02*k_*np.sin(r*14+rg.uniform(0,6))) for k_,a_ in((17,.5),(41,.6),(83,.5),(131,.35)))
c1,c2={1:([.27,.125,.045],[.115,.05,.02]),2:([.27,.235,.085],[.085,.115,.055]),3:([.125,.055,.022],[.045,.021,.011])}[D]; t=ss(.35,.95,r/RI)[...,None]; iri=(np.array(c1)*(1-t)+np.array(c2)*t)*(1+.20*fib)[...,None]*(1-.78*ss(.82,1.,r/RI))[...,None]
bla=np.array([.60,.56,.535])*(1-.42*ss(.98,1.65,r/RI))[...,None]-np.array([0,.07,.07])*ss(1.15,1.6,r/RI)[...,None]; e=ss(RI+.02,RI-.02,r)[...,None]; o=bla*(1-e)+iri*e; pu=ss(.43*RI+.045,.43*RI-.03,r)[...,None]; o=(o*(1-pu)+.004*pu)*(1-.62*ss(-.04,-.46,dy))[...,None]; Image.fromarray((slin(np.clip(o,0,1))*255).astype(np.uint8)).save(f'ojo{D}.png')
OJ=[]
for i_,E_ in enumerate(d['Fe']):
    v=[]                                             # borde del párpado ya deformado: vértices de la piel más cerca del contorno
    for p in E_[:16]: k_=np.flatnonzero(piel&(P0[:,2]<-.15)); k_=k_[np.argsort(((q0[k_]-p)**2).sum(1))[:6]]; v.append(Pf[k_[np.argmin(Pf[k_,2])]])
    v=np.array(v); lo,hi_=v.min(0),v.max(0); c_=np.array([(lo[0]+hi_[0])/2,(lo[1]+hi_[1])/2]); c_[0]*=.985; c_[1]-=(.0010 if D!=3 else 0); R={1:.0250,2:.0232,3:.0228}[D]; dd_=((v[:,:2]-c_)**2).sum(1); zc=np.percentile(v[:,2]+np.sqrt(np.maximum(R*R-dd_,1e-8)),70)+.0006; OJ.append([c_[0],c_[1],zc,R])
m_=(OJ[0][1]+OJ[1][1])/2; zc=(OJ[0][2]+OJ[1][2])/2; xo=(abs(OJ[0][0])+abs(OJ[1][0]))/2; print('ojos',np.round(OJ,4))
# ================= partes que quedan
chic=np.array([((isl==i).sum()<60) for i in range(isl.max()+1)]); fuera=chic[isl]|np.isin(isl,[29,119])|(np.isin(isl,[60,61,91])); nv=np.c_[450-P0[:,0]*K,500-(P0[:,1]-1.33)*K]; hondo=piel&(np.abs(P0[:,0])<.032)&(np.abs(nv[:,1]-672)<46)&(P0[:,2]>np.minimum.reduce([zn(nv+[0,o_]) for o_ in(-14,0,14)])+.0045) if D==2 else np.zeros(len(P0),bool); fuera=fuera|hondo; ore=(np.abs(Pf[:,0])>.128)|(Pf[:,2]>.055); T1=T[~fuera[T].any(1)&~ore[T].all(1)]
DP,DN,DC,DT=[],[],[],[]; od=0
if D==2:
    bx=lambda px,py,z:np.array([(CX-px)*S,EY+(CYP-py)*S,z]); zl=Pf[piel&(np.abs(q0[:,0]-513)<8)&(np.abs(q0[:,1]-668)<10)][:,2].min(); print('labio',zl)
    def diente(x0,x1,y0,y1,pr):   # bloque redondeado: px de la foto
        global od
        a_=np.linspace(-1,1,13); b_=np.linspace(-1,1,13); A_,B_=np.meshgrid(a_,b_); rx=np.abs(A_)**5; ry=np.abs(B_)**5; es=1-.10*np.clip(B_,0,1)**4*np.abs(A_)**2; xx_=(x0+x1)/2+A_*(x1-x0)/2*(.90+.10*ss(-1,.4,B_))*np.where(B_>.6,1-.10*((B_-.6)/.4)**2,1); yy_=(y0+y1)/2+B_*(y1-y0)/2-np.where(B_>0,(np.abs(A_)**3)*1.8,0); cur=.0105*((xx_-514)/80)**2; zz=zl+.0078+cur+.0042*np.clip(rx+ry,0,1.4)-.0008*np.cos(A_*1.4)-pr; p=np.stack([(CX-xx_)*S,EY+(CYP-yy_)*S,zz],-1); tx,ty=np.gradient(p,axis=1),np.gradient(p,axis=0); nn=np.cross(ty,tx); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-12; nn*=np.where(nn[...,2:]>0,-1,1); DP.append(p.reshape(-1,3)); DN.append(nn.reshape(-1,3)); cl=np.array([1.7,1.58,1.38])*(1-.10*ss(-.2,-1,B_))[...,None]*(1-.25*ss(.84,1.,np.maximum(np.abs(A_),B_*0)))[...,None]*(1-.62*ss(.25,1.,np.abs((x0+x1)/2-514)/80)); DC.append((cl*np.ones((13,13,1))).reshape(-1,3)); i=np.arange(12)[:,None]*13+np.arange(12)[None]; i=i.ravel(); DT.append(np.r_[np.c_[i,i+1,i+13],np.c_[i+1,i+14,i+13]]+od); od+=169
    for s_ in(-1,1):
        for x0,x1,y1 in((1.1,19,692),(19.5,33,688.5),(33.5,48,688),(48.5,63,684),(63.5,77,679)): a_,b_=sorted((514+s_*x0,514+s_*x1)); diente(a_,b_,655,y1,0)
    # encía y fondo
    xs_=np.linspace(-66,66,23); p=np.array([[bx(514+x,y,zl+.0125+.0105*(x/62)**2+(0 if y<662 else .012)) for x in xs_] for y in(640,667)]); k_=23; DP.append(p.reshape(-1,3)); DN.append(np.tile([0,0,-1.],(46,1))); DC.append(np.tile([.26,.065,.06],(46,1))); i=np.arange(22); DT.append(np.r_[np.c_[i,i+1,i+23],np.c_[i+1,i+24,i+23]]+od); od+=46
    p=np.array([[bx(514+x,y,zl+.0205+.0105*(x/62)**2) for x in np.linspace(-84,84,23)] for y in(650,735)]); DP.append(p.reshape(-1,3)); DN.append(np.tile([0,0,-1.],(46,1))); DC.append(np.tile([.035,.010,.010],(46,1))); DT.append(np.r_[np.c_[i,i+1,i+23],np.c_[i+1,i+24,i+23]]+od); od+=46
    A_,B_=np.meshgrid(np.linspace(-1,1,15),np.linspace(-1,1,9)); p=np.stack([(CX-514-A_*40)*S,EY+(CYP-712-B_*14+6*(1-A_**2))*S,zl+.016+.012*A_**2+.012*B_**2],-1); DP.append(p.reshape(-1,3)); DN.append(np.tile([0,.5,-.86],(135,1))); DC.append(np.tile([.30,.085,.08],(135,1))); i=(np.arange(8)[:,None]*15+np.arange(14)[None]).ravel(); DT.append(np.r_[np.c_[i,i+1,i+15],np.c_[i+1,i+16,i+15]]+od); od+=135
# ================= pelo: tarjetas con mechones pintados
HP,HN,HU,HC,HT=[],[],[],[],[]; of=0; COL=lin({1:[.50,.325,.20],2:[.445,.285,.17],3:[.33,.215,.14]}[D])
def tarjeta(pts,w,out,col,var=None,cur=.18):
    global of
    p=np.array(pts,float); m_=len(p); tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; out=np.broadcast_to(np.array(out,float),p.shape); sd=np.cross(tg,out); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; nn=np.cross(sd,tg); nn*=np.sign((nn*out).sum(1,keepdims=True)+1e-9); w=np.broadcast_to(w,m_)[:,None]; var=rg.integers(0,6) if var is None else var; s=np.linspace(0,1,m_); u0,u1=var/8+.004,(var+1)/8-.004
    if rg.random()<.5: u0,u1=u1,u0
    for j,(a_,b_) in enumerate(((-.5,0),(0,1),(.5,0))): HP.append(p+sd*w*a_+nn*w*cur*b_); HN.append(nn*.8+sd*a_*.9+out*.25); HU.append(np.c_[np.full(m_,u0+(u1-u0)*(a_+.5)),s]); HC.append(col*np.interp(s,[0,.25,1],[.50,.92,1.12])[:,None])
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
# patillas y nuca
for sd_ in(-1,1):
    for k_ in range({1:16,2:22,3:22}[D]):
        z0=rg.uniform(-.090,-.030); l={1:.046,2:.066,3:.048}[D]*rg.uniform(.75,1.1); oy=rg.uniform(0,6); on=.004 if D>1 else .001; pts=[(sd_*(.1145-.004*s+on*np.sin(s*6+oy)*s),.180-l*s,z0+.008*s+on*np.cos(s*6+oy)*s) for s in np.linspace(0,1,9)]; tarjeta(pts,.016,(sd_,0,-.25),COL*rg.uniform(.6,1.0))
for k_ in range(64):
    a_=rg.uniform(-1.2,1.2); l={1:.060,2:.090,3:.070}[D]*rg.uniform(.75,1.1); oy=rg.uniform(0,6); on=.005 if D>1 else .001; r0=rg.uniform(.098,.108); tarjeta([((r0-.010*s)*np.sin(a_)+on*np.sin(s*6+oy)*s,.158-l*s,.015+(r0+.006*s)*np.cos(a_)) for s in np.linspace(0,1,8)],.022,(np.sin(a_),0,np.cos(a_)),COL*rg.uniform(.55,1.0))
uso=np.unique(T1); r=-np.ones(len(Pf),int); r[uso]=np.arange(len(uso)); HN=np.concatenate(HN); HN/=np.linalg.norm(HN,axis=1,keepdims=True); out=dict(OJ=np.array([[OJ[0][0],OJ[0][1],zc,OJ[0][3]],[OJ[1][0],OJ[1][1],zc,OJ[1][3]]]),P=Pf[uso],N=Nn[uso],UV=UV[uso],T=r[T1],HP=np.concatenate(HP),HN=HN,HU=np.concatenate(HU),HC=np.concatenate(HC),HT=np.concatenate(HT))
if D==2: out.update(DP=np.concatenate(DP),DN=np.concatenate(DN),DC=np.concatenate(DC),DT=np.concatenate(DT))
with open(f'cara{D}.json','w') as f_: json.dump({k:np.asarray(v).round(5).ravel().tolist() for k,v in out.items()},f_)
print('tris',len(T1),'pelo',len(out['HT']))
im=Image.new('RGB',(1600,800)); at_=Image.open(f'atlas{D}.png')
for i,a_ in enumerate((0,-.7)): v_,_,_=vista(Pf,Nn,UV,T1,at_,ang=a_,K=3000,W=800,H=800,cy=.185); im.paste(v_,(i*800,0))
im.save(f'vista{D}.jpg',quality=92)
