import sys, json, struct
from base import *
C={
 # 1: flaco y filudo   2: curtido, nariz quebrada, barba corta colorina   3: joven y frío
 '1':dict(baja=.0034,arco=.0036,cach=-.0016,hun=.0052,piel=(139,97,73),kl=1.15,kc=.60,arru=.75,bolsa=.55,labio=(128,76,66),pelo=(84,34,16),ceja=(46,26,16),cejaK=1.25,cejaA=-.0004,cejaF=(-.0112,.0150),ojera=.30,pecas=170,barba=.16,
   jaw=.15,chin=.16,chinz=-.006,pom=.0040,nw=.24,nl=.0005,nb=-.0030,nz=-.0022,desv=0,eye=1.0,tilt=.15,lips=.74,largo=1.0,ancho=.925,mor=dict(concentrado=.18,parpadeo=-.13),cic='a'),
 '2':dict(baja=.0044,arco=.0052,cach=.0006,hun=.0026,piel=(124,83,61),kl=1.25,kc=.72,arru=1.15,bolsa=1.15,labio=(118,68,58),pelo=(92,42,20),ceja=(50,28,17),cejaK=1.38,cejaA=.0002,cejaF=(-.0098,.0110),ojera=.35,pecas=120,barba=.80,
   jaw=.03,chin=-.02,chinz=-.003,pom=.0028,nw=-.10,nl=-.0022,nb=.0026,nz=-.0016,desv=.0062,eye=.94,tilt=-.02,lips=.80,largo=.985,ancho=.965,mor=dict(concentrado=.12,parpadeo=-.11),cic='b'),
 '3':dict(baja=.0020,arco=.0014,cach=.0016,hun=.0012,piel=(152,110,85),kl=.95,kc=.50,arru=.22,bolsa=.25,labio=(140,84,74),pelo=(104,42,18),ceja=(58,31,18),cejaK=1.45,cejaA=.0010,cejaF=(-.0068,.0070),ojera=.12,pecas=520,barba=0,
   jaw=.07,chin=.07,chinz=-.003,pom=.0010,nw=.17,nl=.0032,nb=-.0012,nz=.0030,desv=0,eye=1.08,tilt=.09,lips=1.02,largo=.955,ancho=.955,mor=dict(concentrado=.04,parpadeo=-.15),cic='c'),
}
C['4']=dict(C['3'],cic='n')   # el 3 sin cicatrices, para los recuerdos
C.update({
 '5':dict(baja=0,arco=-.0010,cach=.0010,hun=.0004,piel=(176,122,94),kl=.70,kc=.45,arru=.04,bolsa=.05,labio=(176,88,84),pelo=(26,19,16),ceja=(34,24,18),cejaK=.95,cejaA=.0012,cejaF=(-.0030,.0060),ojera=.05,pecas=0,barba=0,
   jaw=.17,chin=.17,chinz=.001,pom=.0030,nw=.26,nl=.0026,nb=.0018,nz=.0020,desv=0,eye=1.08,tilt=.08,lips=1.16,largo=.93,ancho=.925,mor=dict(sonrisa=.10,parpadeo=-.1),cic='n'),
 '6':dict(baja=0,arco=-.0010,cach=.0030,hun=0,piel=(208,160,136),kl=.62,kc=.55,arru=.03,bolsa=.05,labio=(190,104,100),pelo=(150,104,58),ceja=(120,84,52),cejaK=.85,cejaA=.0012,cejaF=(-.0030,.0060),ojera=.05,pecas=520,barba=0,
   jaw=.11,chin=.13,chinz=.002,pom=.0016,nw=.30,nl=.0050,nb=.0030,nz=.0036,desv=0,eye=1.08,tilt=.05,lips=1.05,largo=.90,ancho=.94,mor=dict(sonrisa=.32,parpadeo=-.1),cic='n'),
 '7':dict(baja=.001,arco=.003,cach=.0075,hun=-.0020,piel=(196,134,108),kl=1.0,kc=.95,arru=.8,bolsa=.9,labio=(150,84,74),pelo=(92,48,24),ceja=(84,46,24),cejaK=1.3,cejaA=0,cejaF=(-.0050,.0040),ojera=.2,pecas=60,barba=1.0,
   jaw=-.07,chin=-.06,chinz=-.003,pom=.0010,nw=-.22,nl=-.0010,nb=.0005,nz=.0000,desv=0,eye=.95,tilt=0,lips=.95,largo=1.0,ancho=1.045,mor=dict(sonrisa=.15,parpadeo=-.1),cic='n'),
 '8':dict(baja=0,arco=.0008,cach=0,hun=.0016,piel=(122,80,58),kl=.85,kc=.45,arru=.08,bolsa=.1,labio=(132,76,68),pelo=(18,14,13),ceja=(24,17,14),cejaK=1.1,cejaA=.0006,cejaF=(-.0050,.0050),ojera=.1,pecas=0,barba=0,
   jaw=.10,chin=.10,chinz=-.001,pom=.0024,nw=-.12,nl=.0010,nb=.0010,nz=.0006,desv=0,eye=1.04,tilt=.05,lips=1.20,largo=.985,ancho=.925,mor=dict(parpadeo=-.1),cic='n')})
ID=sys.argv[1]; K=C[ID]; rng=np.random.default_rng(11+(1 if ID=='4' else int(ID))); EX,EY,BY,MY=.032,1.368,1.3942,1.2835
G=lambda x,y,cx,cy,sx,sy:np.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
franja=(UV[:,1]>=.8535); OJO=franja&(UV[:,0]>.127)&(UV[:,0]<.275)
def forma(P,ojo=None):
    P=P.copy(); x,y,z=P.T; s=np.sign(x); Q=P.copy()
    # ojos: tamaño e inclinación, rígidos cerca del centro
    for sd in (1,-1):
        dx,dy=x-sd*EX,y-EY; r=np.hypot(dx/.026,dy/.017); w=1-ss(.85,1.9,r); 
        if ojo is not None: w=np.where(ojo&(x*sd>0),1,w)
        e=K['eye']; a=K['tilt']*sd; c,sn=np.cos(a),np.sin(a); nx=(dx*c-dy*sn)*e; ny=(dx*sn+dy*c)*e; Q[:,0]+=w*(nx-dx); Q[:,1]+=w*(ny-dy)
    x,y,z=Q.T; fr=1-ss(-.15,-.09,z)
    b=ss(1.345,1.255,y); Q[:,0]*=1-K['jaw']*b*(1-ss(1.235,1.215,y)*.3)
    Q[:,0]*=1-K['chin']*ss(1.268,1.238,y)*fr; Q[:,2]+=K['chinz']*G(x,y,0,1.243,.022,.016)*fr
    Q[:,0]+=s*K['pom']*np.exp(-((abs(x)-.062)/.022)**2-((y-1.338)/.018)**2)*fr; Q[:,0]+=s*K['cach']*np.exp(-((abs(x)-.052)/.018)**2-((y-1.292)/.016)**2)*fr
    n=G(x,y,0,1.318,.017,.016)*fr; Q[:,0]*=1-K['nw']*n; Q[:,2]-=K['nb']*G(x,y,0,1.345,.009,.022)*fr; Q[:,1]+=K['nl']*G(x,y,0,1.316,.015,.014)*fr; Q[:,2]+=.0035*n
    l=np.exp(-(x/.034)**6-((y-MY)/.017)**4)*fr; Q[:,1]+=(y-MY)*(K['lips']-1)*l
    Q[:,1]=np.where(Q[:,1]<EY,EY+(Q[:,1]-EY)*K['largo'],Q[:,1]); Q[:,0]*=1+(K['ancho']-1)*ss(1.22,1.27,Q[:,1])
    Q[:,0]*=1-.10*ss(1.235,1.20,Q[:,1])
    x,y,z=Q.T; sk_=np.ones(len(Q)) if ojo is None else (~ojo).astype(float)
    h=np.exp(-((abs(x)-.046)/.016)**2-((y-1.305)/.020)**2)*fr*sk_; Q[:,2]+=K['hun']*h; Q[:,0]-=np.sign(x)*K['hun']*.55*h          # mejilla hundida
    x,y,z=Q.T; q=np.exp(-(x/.013)**2-((y-1.322)/.018)**2)*fr*sk_; Q[:,2]+=K['nz']*q; Q[:,0]+=K['desv']*np.exp(-(x/.014)**2-((y-1.336)/.013)**2)*fr*sk_-K['desv']*.45*np.exp(-(x/.016)**2-((y-1.314)/.010)**2)*fr*sk_
    return Q
P=P0.copy()
arr=ss(1.318,1.34,P0[:,1])[:,None]; [P.__iadd__(MO[k]*v*(arr if k!='sonrisa' else 1)) for k,v in K['mor'].items()]
z_=P0[:,2]; ce=np.exp(-((P0[:,1]-1.386)/.010)**2)*(1-ss(.045,.062,abs(P0[:,0])))*(1-ss(-.17,-.14,z_))*~franja; P[:,2]-=K.get('arco',.0028)*ce; P[:,1]-=K.get('baja',.0022)*ce
if 0: P+=MO['sonrisa']*(ss(-.004,.03,P0[:,0])*.22)[:,None]   # media sonrisa de un solo lado
DU=K.get("dura",{"5":0,"6":0,"7":.5,"8":.35}.get(ID,1))
if 1:   # boca dura: comisuras abajo y un lado del labio apenas levantado
    fb_=(1-ss(-.17,-.14,z_))*~franja; P[:,1]-=.0034*DU*ss(.012,.026,abs(P0[:,0]))*np.exp(-((P0[:,1]-MY)/.011)**2)*(1-ss(.034,.050,abs(P0[:,0])))*fb_; P[:,1]+=.0016*np.exp(-((P0[:,0]-.016)/.009)**2-((P0[:,1]-MY-.007)/.006)**2)*fb_
dy=P[:,1]-MY; wl=np.exp(-(P[:,0]/.030)**6)*(1-ss(-.20,-.185,P[:,2]))*(1-ss(.004,.011,abs(dy)))*~franja; P[:,1]=MY+dy-np.sign(dy)*np.minimum(abs(dy),.0017)*wl
Pn=P.copy(); P=forma(P,OJO); N=normales(P); DIE=franja&(UV[:,0]>.277)&(UV[:,0]<.86); TJ=TI[~DIE[TI].any(1)]
# ---- piel: la foto del clásico sin su barba ni sus cejas, pasada al tono de Zorro
n=lambda s,k:(lambda a:a/a.std()*k)(fblur(rng.normal(size=(TX,TX)).astype(np.float32),s))
col=None; B3=lambda a,s:np.dstack([fblur(a[...,q],s) for q in range(3)])
def mul(c,k):
    global col; col*=1-np.clip(k,0,1)[...,None]*(1-np.array(c,np.float32))
LIN=lambda c:(np.array(c,np.float32)/255)**2.2
def mix(c,k):
    global col; k=np.clip(k,0,1)[...,None]; c=LIN(c) if np.ndim(c)==1 else c; col=col*(1-k)+c*k
fr=ss(-.10,-.16,Z); gs=lambda cx,cy,sx,sy:G(X,Y,cx,cy,sx,sy)+G(X,Y,-cx,cy,sx,sy)
O=(OR/255)**2.2; lum=OR.mean(2); vv=(np.arange(TX)+.5)[:,None]/TX*np.ones((1,TX)); uu=vv.T; arriba_=vv<.853
bm=np.clip(fblur((R[...,6]>.02).astype(np.float32),14)*3.2,0,1); bm=np.maximum(bm,np.clip(fblur(((lum<128)&(Y<1.337)&(np.hypot(X/.016,(Y-1.3165)/.010)>1)).astype(np.float32),9)*5,0,1))*arriba_*(1-np.exp(-((uu-.5)/.040)**6-((vv-.497)/.020)**6))
ce_=(np.exp(-((abs(uu-.5)-.115)/.10)**6))*ss(.255,.272,vv)*ss(.350,.312,vv); loc=fblur(lum,26)
cm=np.clip(fblur((ss(22,2,lum-118)>.3).astype(np.float32),8)*5,0,1)*ce_
oj_=np.exp(-((abs(uu-.5)-.113)/.055)**4-((vv-.358)/.030)**4)
LB=(np.abs(uu-.5)<.085)&(vv>.565)&(vv<.70)
buen=(~LB&(bm<.02)&(cm<.02)&arriba_&(oj_<.2)&(lum>96)&(Z<-.08)&COV).astype(np.float32)
num=np.median(O[buen>0],axis=0)*np.ones_like(O)*2e-5; den=np.full((TX,TX),2e-5,np.float32)
for r_,w_ in ((9,1),(26,.04),(80,.0015),(200,.00003)): g_=fblur(buen,r_); num+=B3(O*buen[...,None],r_)*w_; den+=g_*w_
lisa=num/(den[...,None]+1e-9); MED=np.median(O[buen>0],axis=0)
ta=np.clip(bm+cm+fblur(LB.astype(np.float32),9),0,1)[...,None]; base=O*(1-ta)+lisa*ta
gr=B3(base,70)                                      # lo muy grande: manchas rojas de la foto y su luz, se aplacan
det=base/(B3(base,16)+1e-4); med_=B3(base,16)/(gr+1e-4)
# arrugas y bolsas según la edad
ar_=np.where(Y>1.372,K['arru'],1.0)*(1-oj_)+oj_*np.maximum(K['bolsa'],.55); bo=np.exp(-((abs(uu-.5)-.113)/.075)**4-((vv-.415)/.045)**4); ar_=ar_*(1-bo)+K['bolsa']*bo; na_=np.exp(-((abs(uu-.5)-.10)/.05)**4-((vv-.52)/.07)**4); ar_=ar_*(1-na_)+na_*(.35+.65*K['arru'])
ex_=np.exp(-((abs(uu-.5)-.195)/.035)**4-((vv-.345)/.045)**4); ar_=ar_*(1-.75*ex_); ar_=fblur(ar_.astype(np.float32),8)[...,None]
rel=det*med_; rl=rel.mean(2,keepdims=True)+1e-5; rel=(rel/rl)**.55*np.where(rl>1,1+.55*(rl-1),rl); rel=np.maximum(rel,.05)**np.clip(ar_,.05,1.3); g2=gr/MED; gl=g2.mean(2,keepdims=True); rel=rel*(gl**(.55*K['kl']))*((g2/gl)**K['kc'])
TO=LIN(K['piel']); col=(TO*np.clip(rel,0,2.2)).astype(np.float32)
# volumen que la barba tapaba: bajo el labio, surco del mentón, sombra de la mandíbula
mul((.62,.50,.46),.55*G(X,Y,0,MY-.0140,.015,.0040)*fr); mul((.72,.60,.56),.35*ss(1.262,1.236,Y)*ss(-.20,-.15,Z)); mul((1.18,1.12,1.10),.5*G(X,Y,0,1.2485,.014,.008)*fr); mul((.78,.66,.62),.30*(gs(.0045,1.3035,.0022,.006)*-1+G(X,Y,0,1.3035,.0028,.006))*fr)
mul((1.0,.74,.70),.62*gs(.044,1.330,.020,.016)*fr*(.6+.4*K['kl'])); mul((1.0,.72,.68),.65*G(X,Y,0,1.317,.012,.010)*fr)
# grano, poros y manchas: más parejo en la zona rellenada
po=n(1.5,1); col*=(1+n(30,.030)+n(9,.016)+n(2.6,.020)+.028*po-.10*ss(1.5,2.6,n(2.0,1))*ss(.020,.05,abs(X)+.03)*(Y<1.36))[...,None]; col[...,1:]*=(1+n(13,.018))[...,None]
mul((.74,.62,.66),K['ojera']*(gs(EX,EY-.0145,.019,.0065)+.6*gs(.021,EY-.010,.008,.007))*fr)
if K['pecas']:
    w=(gs(.034,1.340,.026,.014)+.9*G(X,Y,0,1.345,.02,.012)+.5*G(X,Y,0,1.42,.05,.016)+.06)*fr*(np.hypot((abs(X)-EX)/.022,(Y-EY)/.011)>1)*(Y>1.30)*COV; p=(w/w.sum()).ravel(); im=Image.new('L',(TX,TX)); dr=ImageDraw.Draw(im)
    for q in rng.choice(p.size,K['pecas'],p=p):
        yy,xx=divmod(int(q),TX); a=rng.uniform(1.0,3.2); dr.ellipse([xx-a,yy-a*.9,xx+a,yy+a*.9],fill=int(rng.uniform(40,150)))
    mul((.62,.44,.36),np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)),np.float32)/255)
# labios: los de la foto, al tono
box=(np.exp(-((uu-.5)/.072)**8-((vv-.628)/.042)**8)).astype(np.float32); o=OR; lab=box*ss(1.42,1.62,fblur(o[...,0]/(o[...,1]+1),1.5)); lab=np.clip(fblur(box*ss(.0105,.0080,abs(Y-MY))*ss(.0275,.0235,abs(X)),2),0,1); osc=ss(64,30,o.sum(2)/3)*np.exp(-((uu-.5)/.066)**10-((vv-.6285)/.0175)**10)
lf=O.mean(2); lf=np.clip((lf/(np.median(lf[lab>.7])+1e-4))**.5,.80,1.25)[...,None]; mix(LIN(K['labio'])*lf*(1+.05*np.sin(X*4200+n(9,1.2)))[...,None],lab*.85); mix((34,13,14),osc)
lg=np.zeros((TX,TX),np.float32)
for sd in (1,-1): lg+=np.exp(-(((X-sd*.0155)/.0022)**2+((Y-EY+.0012)/.0022)**2))
mix((160,92,82),lg*.5*fr)
# barba corta: pelos sueltos en el atlas
def pelos(m,nn,l0,l1,c0,c1,al,an0=90,da=16,wd=(1,1,2)):
    """dibuja nn pelos donde m>0, a doble resolución; devuelve cobertura y mezcla de color"""
    S_=2; im=Image.new('L',(TX*S_,TX*S_)); tm=Image.new('L',(TX*S_,TX*S_)); d1,d2=ImageDraw.Draw(im),ImageDraw.Draw(tm); p=(m/m.sum()).ravel(); cu=np.cumsum(p); idx=np.searchsorted(cu,rng.random(nn)*cu[-1])
    for q in idx:
        yy,xx=divmod(int(q),TX); a=np.radians(an0+rng.normal(0,da)+(xx-TX/2)/TX*-70); l=rng.uniform(l0,l1); k=rng.normal(0,.12); p1=(xx+l*.5*np.cos(a),yy+l*.5*np.sin(a)); p2=(xx+l*np.cos(a+k),yy+l*np.sin(a+k)); L_=[(xx*S_,yy*S_),(p1[0]*S_,p1[1]*S_),(p2[0]*S_,p2[1]*S_)]; w_=int(rng.choice(wd)); d1.line(L_,fill=int(rng.uniform(110,255)),width=w_); d2.line(L_,fill=int(rng.uniform(0,255)),width=w_+1)
    f=lambda i:np.asarray(i.resize((TX,TX),Image.BOX),np.float32)/255
    a,t=f(im),f(tm); mix(LIN(c0)*(1-t[...,None])+LIN(c1)*t[...,None],np.clip(a*al,0,1))
if K['barba']:
    bz=np.clip(R[...,6]*1.15-.12,0,1)*arriba_*ss(1.40,1.37,Y)*ss(-.085,-.11,Z)*(1-lab)*(1-ss(.0095,.006,abs(Y-MY))*(abs(X)<.024)); bz*=np.clip(1+n(22,.28),.2,1.5); bz=np.maximum(bz,0)*ss(1.235,1.262,Y); mul((.50,.38,.31),bz*.85*K['barba'])
    pelos(bz,int(60000*K['barba']**1.6),10,24,(44,20,11),(150,74,36),1.0)
# cejas: pelo por pelo, finos, de varios tonos
SC=14000;W_,H_=int(.144*SC),int(.078*SC);px=lambda x,y:((x+.072)*SC,(1.430-y)*SC)
def samp(im):
    a=np.asarray(im,np.float32)/255; u=np.clip((X+.072)*SC,0,W_-1.01); v=np.clip((1.430-Y)*SC,0,H_-1.01); i,j=u.astype(int),v.astype(int); fu,fv=u-i,v-j; dentro=(np.abs(X)<.071)&(Y>1.355)&(Y<1.429)
    return ((a[j,i]*(1-fu)+a[j,i+1]*fu)*(1-fv)+(a[j+1,i]*(1-fu)+a[j+1,i+1]*fu)*fv)*dentro
br=Image.new('L',(W_,H_)); tn=Image.new('L',(W_,H_)); sh=Image.new('L',(W_,H_)); bd,td,sd_=[ImageDraw.Draw(i) for i in (br,tn,sh)]; ck=K['cejaK']; ca,cb=K['cejaF']
yc=lambda t:BY+ca+cb*t+K['cejaA']*np.sin(np.clip(t,0,1)*2.6)-.0125*max(0,t-.62)**1.15*2.0
for g in (-1,1):
    th=lambda t:.0042*ck*(1-.62*t**1.6)*(.50+.50*min(1,t/.16)); xs=np.linspace(0,1,40); pt=[(g*(.0120+.0415*t),yc(t),th(t)) for t in xs]
    sd_.polygon([px(x,y+h*.8) for x,y,h in pt]+[px(x,y-h*.8) for x,y,h in pt[::-1]],fill=255)
    for _ in range(int(760*ck)):
        t=rng.beta(1.02,1.2); a=np.clip(rng.normal(0,.66),-1.9,1.9); x,y=g*(.0120+.0415*t),yc(t)+a*th(t); an=np.radians(80-64*min(1,t*1.55)-a*20+rng.normal(0,9)); ln=rng.uniform(.0035,.0075)*(1-.3*t)
        if any(abs((x-cx_)-(y-cy_)*.25)<w_ for cx_,cy_,w_ in {'a':[(.0400,1.392,.0016)],'b':[(-.0300,1.392,.0021),(.0440,1.390,.0013)],'c':[(.0385,1.391,.0013)],'n':[]}[K['cic']]) and rng.random()<.93: continue
        L_=[px(x+g*ln*s*np.cos(an-s*.5),y+ln*s*np.sin(an-s*.5)) for s in np.linspace(0,1,6)]; bd.line(L_[:4],fill=int(rng.uniform(120,255)),width=int(rng.choice([2,3,3,4]))); bd.line(L_[3:],fill=int(rng.uniform(110,210)),width=2); td.line(L_,fill=int(rng.uniform(0,255)),width=3)
f2=ss(-.14,-.17,Z); cj=LIN(K['ceja']); mul((.50,.36,.30),samp(sh.filter(ImageFilter.GaussianBlur(34)))*f2*.52); t_=samp(tn.filter(ImageFilter.GaussianBlur(.8)))[...,None]; mix(cj*(.35+1.9*t_*np.array([1.15,.95,.8],np.float32)),samp(br.filter(ImageFilter.GaussianBlur(.9)))*f2*.96)
# cicatrices: borde irregular, piel lisa y más pálida, orilla hinchada con luz arriba y sombra abajo
def tajo(pts,w=1.,cl=.95,bor=.55,cos=0):
    global col
    p=np.array(pts,float); q=np.concatenate([np.linspace(p[k],p[k+1],30,endpoint=False) for k in range(len(p)-1)]+[p[-1:]]); ker=np.ones(21)/21; q=np.stack([np.convolve(np.pad(q[:,i],10,'edge'),ker,'valid') for i in (0,1)],1); m_=len(q); s_=np.linspace(0,1,m_); jz=np.convolve(rng.normal(size=m_+8),np.ones(9)/9,'valid'); q[:,0]+=.00045*jz; q[:,1]+=.00035*jz[::-1]; gro=np.convolve(rng.normal(size=m_+12),np.ones(13)/13,'valid'); gro=np.clip(1+gro/gro.std()*.34,.4,1.9)
    x0,x1,y0_,y1=q[:,0].min()-.010,q[:,0].max()+.010,q[:,1].min()-.010,q[:,1].max()+.010; m=(X>x0)&(X<x1)&(Y>y0_)&(Y<y1)&(Z<-.09)&COV; xx,yy=X[m],Y[m]
    def per(dx,dy):
        D=np.hypot(xx[:,None]-dx-q[None,:,0],yy[:,None]-dy-q[None,:,1]); a=D.argmin(1); return D.min(1)/(.00078*w*gro[a]*(.25+.75*np.sin(np.pi*np.clip(s_[a],.03,.97))**.55)),a
    d_,a=per(0,0); up,_=per(0,.0006*w); dn,_=per(0,-.0006*w); f=lambda v:ss(1.35,.45,v); k1=f(d_); rim=ss(3.2,1.2,d_)-k1; c=col[m]; lu=c.mean(1,keepdims=True)
    c*=1-(np.clip(rim,0,1)*bor)[:,None]*(1-np.array([.86,.62,.58],np.float32)); c*=1+.17*(f(dn)-f(up))[:,None]                                   # relieve
    cl=cl*np.clip(.62+.5*np.interp(a,np.arange(m_),jz/(jz.std()+1e-9))*.5,.25,1); pal=(TO*np.array([1.72,1.66,1.66],np.float32))*(1+.05*rng.normal(size=(len(c),1))); c=c*(1-(k1*cl)[:,None])+pal*(k1*cl)[:,None]; col[m]=c
    if cos:                                                                                                                                    # marcas de los puntos
        for s in np.linspace(.12,.88,cos):
            i=int(s*(m_-1)); t=q[min(i+2,m_-1)]-q[max(i-2,0)]; t/=np.linalg.norm(t); nn_=np.array([-t[1],t[0]]); a_=.0030*w*rng.uniform(.8,1.2); tajo2(q[i]-nn_*a_,q[i]+nn_*a_,w*.30)
def tajo2(a,b,w):
    q=np.linspace(a,b,14); m=(abs(X-q[:,0].mean())<.006)&(abs(Y-q[:,1].mean())<.006)&(Z<-.09)&COV; D=np.hypot(X[m][:,None]-q[None,:,0],Y[m][:,None]-q[None,:,1]).min(1); k=ss(1.4,.4,D/(.00085*w))[:,None]; c=col[m]; col[m]=c*(1-.5*k)+TO*1.45*.5*k
if K['cic']=='a':
    tajo([(.0440,1.414),(.0410,1.400),(.0398,1.383)],1.25); tajo([(.0385,1.3560),(.0370,1.342),(.0392,1.322),(.0365,1.304)],1.5)
    tajo([(-.060,1.334),(-.050,1.319),(-.036,1.308)],1.35,cos=5); tajo([(-.0575,1.320),(-.0490,1.310),(-.0420,1.305)],.8)
    tajo([(-.0125,1.303),(-.0150,1.290),(-.0135,1.277),(-.0160,1.267)],1.05); tajo([(.018,1.262),(.009,1.254),(.003,1.251)],.9)
if K['cic']=='b':
    tajo([(.0300,1.362),(.0165,1.3500),(.004,1.3430),(-.012,1.3400),(-.0300,1.3330),(-.046,1.3250)],1.75,cos=7)      # cruza toda la cara por la nariz
    tajo([(-.0330,1.425),(-.0305,1.408),(-.0290,1.392),(-.0300,1.383)],1.5); tajo([(.0440,1.404),(.0435,1.390),(.0475,1.378)],1.0)
    tajo([(.0150,1.306),(.0165,1.294),(.0145,1.280),(.0170,1.262)],1.35); tajo([(.061,1.330),(.056,1.312),(.047,1.296)],1.3); tajo([(-.020,1.430),(-.006,1.424),(.010,1.427)],.9)
if K['cic']=='c':
    tajo([(.0405,1.405),(.0385,1.392),(.0380,1.381)],1.0); tajo([(-.052,1.327),(-.041,1.317),(-.031,1.313)],.95)
if K['mor'].get('parpadeo',0)>=0: re_=np.hypot((abs(X)-EX)/.0165,(Y-EY-.0005)/.0078); mul((.34,.26,.24),.65*np.exp(-((re_-1.0)/.13)**2)*ss(EY-.003,EY+.003,Y)*fr)
mul((.66,.52,.48),.40*K['arru']*(np.exp(-((abs(X)-.0080)/.0018)**2-((Y-1.391)/.009)**2))*fr)
# cuero cabelludo
hl=1.4405+.10*np.clip(np.abs(X)-.055,0,1)*-1.2+n(3,.0012); cu=np.maximum(ss(hl-.003,hl+.005,Y),np.maximum(ss(-.108,-.092,Z+n(3,.002))*ss(1.30,1.33,Y+n(3,.003)),ss(-.142,-.128,Z+n(3,.003))*ss(1.352,1.362,Y+n(3,.003)))*(1-ss(.078,.084,np.abs(X))*(Y<1.385))); mix(np.array(K['pelo'])*.62+np.array(K['piel'])*.10,cu*(.9+n(1.2,.05)))
col=np.clip(col,0,1)**(1/2.2)
# franja de abajo: dientes, boca y muestras lisas quedan como estaban; ojo nuevo
y0=int(TX*.8535); ab=OR[y0:]/255; u=(np.arange(TX)+.5)/TX; keep=(u>.277)&(u<.497)|(u>.754); col[y0:,keep]=ab[:,keep]
nn=289; X0,Y0=266,1750+1; yy,xx=np.mgrid[0:nn,0:nn]; xx=(xx+.5)/nn*2-1; yy=1-(yy+.5)/nn*2; rr=np.hypot(xx,yy); an=np.arctan2(yy,xx); ir=np.array((120,80,40),np.float32)/255; e=np.ones((nn,nn,3),np.float32)*np.array([.86,.835,.82])*.80; e*=(1-.24*ss(.55,1,rr))[...,None]; e[...,1:]*=(1-.10*ss(.5,.95,rr))[...,None]
fb=rng.normal(size=200); fb=np.interp((an+np.pi)/2/np.pi*200,np.arange(200),np.convolve(np.r_[fb,fb[:4]],[.2,.2,.2,.2,.2],'same')[:200]); RI,RP=.47,.17
ic=ir*(1.10+.45*fb)[...,None]*(1+.6*ss(RI*.95,RP*1.1,rr))[...,None]; ic*=(1-.75*ss(RI*.80,RI,rr))[...,None]; ic*=(1-.35*ss(-.05,.45,yy))[...,None]
k=ss(RI+.025,RI-.02,rr)[...,None]; e=e*(1-k)+np.clip(ic,0,1)*k; k=ss(RP+.02,RP-.02,rr)[...,None]; e=e*(1-k)+.012*k; k=ss(.055,.03,np.hypot(xx+.13,yy-.15))[...,None]; e=e*(1-k)+.95*k
a=(u>.127)&(u<.277); col[y0:,a]=np.array([.62,.58,.57]); col[Y0:Y0+nn,X0:X0+nn]=e
Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).save(f'p{ID}.png')
pelT=franja&(UV[:,0]>=.861)
VK=VC.copy(); VK[pelT]=np.array([.02,.015,.012])
if 1:   # pestañas cortas y tupidas: línea oscura en vez de puntitos
    ip=np.where(pelT)[0]; io=np.where(~pelT&(np.hypot((abs(P[:,0])-EX)/.024,(P[:,1]-EY)/.016)<1)&(P[:,2]<-.14))[0]
    q_=ip[:len(ip)//5*5].reshape(-1,5); b0_=P0[q_[:,:2]].mean(1); dd_=((b0_[:,None]-P0[io][None])**2).sum(-1); NJ=io[np.argsort(dd_,1)[:,:3]]   # cada pestaña nace donde quedó el borde de su párpado
    P[q_]=(b0_+(P-P0)[NJ].mean(1))[:,None]+(P0[q_]-b0_[:,None])*.42+np.array([0,0,.0004])
    JV=[]
    for i in ip: d=P[io]-P[i]; j=io[(d*d).sum(1).argmin()]; JV.append(j); pass
np.savez(f'c{ID}.npz',P=P,N=N,UV=UV,I=TJ,C=VK)
if 1:
    LV=os.environ.get('LV','u'); BOC=franja&(UV[:,0]>.754)&(UV[:,0]<.861); sm=lambda a,b,x:ss(a,b,x)
    x,y,z=P0.T; ax=abs(x); piel=~franja; su,so,ri,cn,pa=[MO[k] for k in ('susto','sonrisa','risa','concentrado','parpadeo')]; Zr=np.zeros_like(P0); M={}
    DIE=franja&(UV[:,0]>.277)&(UV[:,0]<.5); arriba=DIE&(abs(su[:,1])<1e-4); abajo=DIE&~arriba
    bajo=(1-ss(1.297,1.316,y))[:,None]; op=su*bajo*.80; op[arriba]=0; M['op']=op
    lado=lambda s_:ss(-.006,.006,x*s_)[:,None]; boca_=(1-ss(1.322,1.345,y))[:,None]; nd=(~DIE&~OJO)[:,None]
    M['sm']=so*boca_*1.05*nd; M['sk']=so*boca_*lado(1)*1.15*nd
    fr3=np.where(z<-.165,1.,0.)*nd[:,0]; g=np.exp(-(x/.036)**2-((y-1.283)/.024)**2)*fr3
    pk=Zr.copy(); pk[:,0]=-x*.42*g; pk[:,1]=(y-1.287)*.22*g; pk[:,2]=-.009*g; M['pk']=pk
    sad=Zr.copy(); q=np.exp(-((ax-.026)/.012)**2-((y-1.284)/.016)**2)*fr3; sad[:,1]=-.0058*q; sad[:,0]=np.sign(x)*.0010*q; M['sad']=sad
    gr=ri*boca_*.55*nd; M['gr']=gr
    b=ss(1.381,1.392,y)*(1-ss(1.415,1.445,y))*(z<-.12)*piel; den=1-ss(.012,.045,ax)
    M['bu']=np.stack([0*x,.0085*b,0*x],1); M['bd']=np.stack([-np.sign(x)*.0022*den*b,(-.0062*den+.0026*(1-den))*b,-.002*den*b],1); M['bw']=np.stack([0*x,(.0095*den-.0035*(1-den))*b,0*x],1)
    cerca=np.exp(-((ax-.0354)/.026)**4-((y-1.368)/.020)**4)[:,None]*(~OJO)[:,None]
    PEL=franja&(UV[:,0]>=.861); 
    for n_,s_ in (('R',1),('L',-1)): M['bl'+n_]=pa*(ss(-.004,.004,x*s_)[:,None])*(~OJO)[:,None]
    M['wi']=su*cerca*(y>1.36)[:,None]*.6; M['sq']=ri*cerca*(y<1.372)[:,None]*.8
    M['to']=op*.35
    base_=forma(Pn,OJO); MF={}
    for k,d in M.items(): MF[k]=(forma(Pn+d,OJO)-base_).astype(np.float32)
    for k in MF: MF[k][q_]=MF[k][NJ].mean(1)[:,None]
    # ojo: esfera que calza con la del modelo, ya con el tamaño y el giro nuevos
    e=P[OJO&(P0[:,0]>0)]; A=np.c_[2*e,np.ones(len(e))]; c=np.linalg.lstsq(A,(e*e).sum(1),rcond=None)[0]; r=float(np.sqrt(c[3]+(c[:3]**2).sum())); print('ojo',c[:3],r)
    np.savez(f'cz{ID}_{LV}.npz',P=P,N=N,UV=UV,I=TI,C=VK,DIE=DIE,arriba=arriba,BOC=BOC,OJO=OJO,PEL=PEL,P0=P0,ojo=np.r_[c[:3],r],su=su,**{'m_'+k:v for k,v in MF.items()}); print('juego',LV,{k:round(float(np.linalg.norm(v,axis=1).max()*1000),1) for k,v in MF.items()})
print('listo',ID)
