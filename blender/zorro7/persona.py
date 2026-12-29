import sys, json, struct
from base import *
C={
 '1':dict(baja=0.001,arco=0.0012,cach=0.003,piel=(226,178,152),rubor=.55,pecas=620,labio=(192,120,104),iris=(118,84,36),pelo=(112,44,20),pelo2=(214,104,44),ceja=(120,48,22),cejaK=1.25,cejaA=.0022,ojera=0.15,
   jaw=0.1,chin=0.12,chinz=-.003,pom=0.0015,nw=0.16,nl=0.001,nb=-0.0018,eye=1.15,tilt=.10,lips=0.88,largo=0.93,ancho=.985,mor=dict(concentrado=.22,parpadeo=.02),cic=1,estilo='atras'),
 '2':dict(baja=0.0014,arco=0.0016,cach=0.001,piel=(224,182,164),rubor=.35,pecas=0,labio=(188,126,116),iris=(104,118,130),pelo=(16,15,20),pelo2=(62,62,84),ceja=(22,20,24),cejaK=1.35,cejaA=.0002,ojera=0.55,
   jaw=0.085,chin=0.06,chinz=-.004,pom=0.002,nw=0.2,nl=0.0,nb=-0.0005,eye=1.1,tilt=.0,lips=0.8,largo=1.0,ancho=0.95,mor=dict(concentrado=.12,parpadeo=.10),cic=0,estilo='casco'),
 '3':dict(baja=0.0022,arco=0.0024,cach=0.0008,piel=(182,132,104),rubor=.35,pecas=0,labio=(150,94,80),iris=(74,98,80),pelo=(178,160,132),pelo2=(238,230,214),ceja=(84,62,46),cejaK=1.65,cejaA=0.0002,ojera=0.25,
   jaw=-0.01,chin=-0.07,chinz=-.001,pom=0.0045,nw=-0.12,nl=0.0025,nb=-0.001,eye=1.06,tilt=-0.05,lips=1.12,largo=0.965,ancho=1.02,mor=dict(concentrado=.15,parpadeo=.05),cic=0,estilo='largo'),
 '4':dict(baja=0.0036,arco=0.0038,cach=0.0030,piel=(156,103,75),rubor=.30,pecas=260,labio=(126,72,62),iris=(140,98,30),pelo=(112,44,20),pelo2=(214,104,44),ceja=(74,28,14),cejaK=1.05,cejaA=-.0006,ojera=0.40,
   jaw=0.135,chin=0.10,chinz=-.004,pom=0.0030,nw=0.20,nl=0.0,nb=-0.0026,eye=1.06,tilt=.12,lips=0.80,largo=.975,ancho=.94,mor=dict(concentrado=.34,parpadeo=.07),cic=1,estilo='casco'),
}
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
    Q[:,0]*=1-.10*ss(1.235,1.20,Q[:,1]); return Q
P=P0.copy()
arr=ss(1.318,1.34,P0[:,1])[:,None]; [P.__iadd__(MO[k]*v*(arr if k!='sonrisa' else 1)) for k,v in K['mor'].items()]
z_=P0[:,2]; ce=np.exp(-((P0[:,1]-1.386)/.010)**2)*(1-ss(.045,.062,abs(P0[:,0])))*(1-ss(-.17,-.14,z_))*~franja; P[:,2]-=K.get('arco',.0028)*ce; P[:,1]-=K.get('baja',.0022)*ce
if ID=='1': P+=MO['sonrisa']*(ss(-.004,.03,P0[:,0])*.22)[:,None]   # media sonrisa de un solo lado
if ID=='4':   # boca dura: comisuras abajo y un lado del labio apenas levantado
    fb_=(1-ss(-.17,-.14,z_))*~franja; P[:,1]-=.0034*ss(.012,.026,abs(P0[:,0]))*np.exp(-((P0[:,1]-MY)/.011)**2)*(1-ss(.034,.050,abs(P0[:,0])))*fb_; P[:,1]+=.0016*np.exp(-((P0[:,0]-.016)/.009)**2-((P0[:,1]-MY-.007)/.006)**2)*fb_
dy=P[:,1]-MY; wl=np.exp(-(P[:,0]/.030)**6)*(1-ss(-.20,-.185,P[:,2]))*(1-ss(.004,.011,abs(dy)))*~franja; P[:,1]=MY+dy-np.sign(dy)*np.minimum(abs(dy),.0017)*wl
Pn=P.copy(); P=forma(P,OJO); N=normales(P); DIE=franja&(UV[:,0]>.277)&(UV[:,0]<.86); TJ=TI[~DIE[TI].any(1)]
# ---- piel
n=lambda s,k:(lambda a:a/a.std()*k)(fblur(rng.normal(size=(TX,TX)).astype(np.float32),s))
sk=np.array(K['piel'],np.float32)/255; col=np.ones((TX,TX,3),np.float32)*sk
def mul(c,k): 
    global col; col*=1-k[...,None]*(1-np.array(c,np.float32))
def mix(c,k):
    global col; k=np.clip(k,0,1)[...,None]; col=col*(1-k)+np.array(c,np.float32)/255*k
fr=ss(-.10,-.16,Z); gs=lambda cx,cy,sx,sy:G(X,Y,cx,cy,sx,sy)+G(X,Y,-cx,cy,sx,sy); r=K['rubor']
mul((1,.72,.68),r*.75*gs(.042,1.328,.022,.017)*fr); mul((1,.72,.68),r*.7*G(X,Y,0,1.317,.013,.012)*fr); mul((1,.84,.80),r*.4*G(X,Y,0,1.246,.02,.012)*fr)
mul((.80,.68,.72),K['ojera']*(gs(EX,EY-.0145,.019,.0065)+.5*gs(.021,EY-.010,.008,.007))*fr); mul((.90,.78,.74),.6*gs(EX,EY+.011,.021,.007)*fr)
mul((.86,.72,.68),.30*G(X,Y,0,MY-.0125,.016,.0035)*fr); mul((.93,.86,.83),.5*ss(1.262,1.235,Y)*ss(-.20,-.15,Z))
col*=(1+n(26,.014)+n(7,.011)+n(1.3,.010))[...,None]
if K['pecas']:
    w=(gs(.034,1.340,.026,.014)+.9*G(X,Y,0,1.345,.02,.012)+.10)*fr*(Y<EY+.004)*(np.hypot((abs(X)-EX)/.022,(Y-EY)/.011)>1)*(Y>1.30)*COV; p=(w/w.sum()).ravel(); im=Image.new('L',(TX,TX)); dr=ImageDraw.Draw(im)
    for q in rng.choice(p.size,K['pecas'],p=p):
        yy,xx=divmod(int(q),TX); a=rng.uniform(1.3,3.3); dr.ellipse([xx-a,yy-a*.9,xx+a,yy+a*.9],fill=int(rng.uniform(70,190)))
    mix(np.array(K['piel'])*np.array([.70,.52,.42]),np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)),np.float32)/255*.85)
# labios y boca: se guardan del original (máscara por color dentro de la caja de la boca)
box=np.zeros((TX,TX),np.float32); box[1165:1420,890:1160]=1; o=OR; lab=box*ss(1.42,1.62,fblur(o[...,0]/(o[...,1]+1),1.5)); lab=np.clip(fblur(lab,2.2),0,1); lab*=(np.abs(X)<.031); 
osc=box*ss(70,34,o.sum(2)/3); lin=np.sin(X*4200+n(9,1.2))*.5+.5
mix(K['labio'],lab*.62); col*=(1-.07*lab*lin)[...,None]; mix((44,14,16),osc)
nar=np.zeros((TX,TX),np.float32); nar[1030:1090,930:1110]=1; mix((92,46,40),nar*ss(120,70,o.sum(2)/3)*.9)
lg=np.zeros((TX,TX),np.float32)
for sd in (1,-1): lg+=np.exp(-(((X-sd*.0155)/.0022)**2+((Y-EY+.0012)/.0022)**2))
mix((200,116,106),lg*.6*fr)
# cejas: pelos dibujados en proyección frontal
SC=9000;W_,H_=1300,700;px=lambda x,y:((x+.072)*SC,(1.430-y)*SC)
def samp(im):
    a=np.asarray(im,np.float32)/255; u=np.clip((X+.072)*SC,0,W_-1.01); v=np.clip((1.430-Y)*SC,0,H_-1.01); i,j=u.astype(int),v.astype(int); fu,fv=u-i,v-j; dentro=(np.abs(X)<.071)&(Y>1.355)&(Y<1.429)
    return ((a[j,i]*(1-fu)+a[j,i+1]*fu)*(1-fv)+(a[j+1,i]*(1-fu)+a[j+1,i+1]*fu)*fv)*dentro
br=Image.new('L',(W_,H_)); bd=ImageDraw.Draw(br); sh=Image.new('L',(W_,H_)); sd_=ImageDraw.Draw(sh); ck=K['cejaK']; ar=K['cejaA']
yc=(lambda t:BY-.0132+.0205*t-.0125*max(0,t-.62)**1.15*2.2) if ID=='4' else lambda t:BY-.0078+.0125*t*(1 if ar>.002 else .72)+ar*np.sin(np.clip(t,0,1)*2.6)-.0095*max(0,t-.62)**1.2*2.2
for g in (-1,1):
    th=lambda t:.0046*ck*(1-.72*t**1.7)*(.55+.45*min(1,t/.12)); xs=np.linspace(0,1,40); pt=[(g*(.0125+.041*t),yc(t),th(t)) for t in xs]
    sd_.polygon([px(x,y+h*.85) for x,y,h in pt]+[px(x,y-h*.85) for x,y,h in pt[::-1]],fill=255)
    for _ in range(int(620*ck)):
        t=rng.beta(1.05,1.15); a=rng.uniform(-1,1); x,y=g*(.0125+.041*t),yc(t)+a*th(t); an=np.radians(74-58*min(1,t*1.5)-a*22+rng.normal(0,7)); ln=rng.uniform(.0045,.0075)*(1-.3*t)
        if K['cic'] and g>0 and abs(t-(.60 if ID!='4' else .70))<.05: continue
        bd.line([px(x+g*ln*s*np.cos(an-s*.5),y+ln*s*np.sin(an-s*.5)) for s in np.linspace(0,1,6)],fill=int(rng.uniform(150,250)),width=int(rng.choice([3,4,5])))
f2=ss(-.14,-.17,Z); mix(np.array(K['ceja'])*.7+np.array(K['piel'])*.3,samp(sh.filter(ImageFilter.GaussianBlur(20 if ID=='4' else 13)))*f2*(.42 if ID=='4' else .55)); mix(np.array(K['ceja'])*.75,samp(br.filter(ImageFilter.GaussianBlur(1.0)))*f2*.95)
if K['cic'] and ID!='4':   # la cicatriz de siempre, ahora en la ceja y el pómulo
    im=Image.new('L',(TX,TX)); 
    t=np.clip((1.408-Y)/(1.408-1.322),0,1); xc=.0405-.006*t+.0012*np.sin(t*9); d=np.abs(X-xc); m=ss(1.322,1.328,Y)*ss(1.408,1.402,Y)*fr*(np.abs(Y-EY)>.0085); mix((240,196,180),ss(.0014,.0005,d)*m*.8); mul((.80,.60,.58),(ss(.0034,.0016,d)-ss(.0016,.0008,d))*m*.7)
if ID=='4':   # más cicatrices, y sombras duras
    def tajo(pts,w=1.,cl=.70,bor=.60):
        global col
        p=np.array(pts,float); q=np.concatenate([np.linspace(p[k],p[k+1],24,endpoint=False) for k in range(len(p)-1)]+[p[-1:]]); s_=np.linspace(0,1,len(q)); q[:,0]+=.00015*np.sin(s_*17+p[0,0]*900); q[:,1]+=.00012*np.sin(s_*13+p[0,1]*700)
        x0,x1,y0_,y1=q[:,0].min()-.008,q[:,0].max()+.008,q[:,1].min()-.008,q[:,1].max()+.008; m=(X>x0)&(X<x1)&(Y>y0_)&(Y<y1)&(Z<-.09)&COV; J=np.argwhere(m); D=np.hypot(X[m][:,None]-q[None,:,0],Y[m][:,None]-q[None,:,1]); a=D.argmin(1); d_=D.min(1); an=.62*w*(.35+.65*np.sin(np.pi*np.clip(s_[a],.04,.96))**.6)
        K1=np.zeros((TX,TX),np.float32); K2=K1.copy(); K1[m]=ss(1.25,.5,d_/(.00135*an)); K2[m]=ss(2.5,1.15,d_/(.00135*an))-K1[m]; mul((.70,.44,.42),np.clip(K2,0,1)*bor); mix((206,152,130),K1*cl)
    tajo([(.0465,1.412),(.0415,1.395),(.0395,1.379)],1.25); tajo([(.0385,1.3585),(.0365,1.342),(.0385,1.322),(.0360,1.308)],1.45)        # la de siempre, más larga
    tajo([(.0175,1.352),(.004,1.3445),(-.012,1.3405),(-.0235,1.3345)],1.15)                              # cruza la nariz
    tajo([(-.062,1.330),(-.050,1.316),(-.036,1.306)],1.35); tajo([(-.0585,1.319),(-.0500,1.309),(-.0430,1.304)],.85)   # dos en la mejilla
    tajo([(-.0135,1.302),(-.0155,1.290),(-.0140,1.277),(-.0165,1.268)],1.1)                              # parte el labio
    tajo([(.022,1.262),(.011,1.254),(.004,1.250)],1.0)                                                    # mentón
    re_=np.hypot((abs(X)-EX)/.0165,(Y-EY-.0005)/.0078); mul((.30,.22,.20),.85*np.exp(-((re_-1.0)/.16)**2)*ss(EY-.003,EY+.003,Y)*fr)
    mul((.74,.58,.54),.55*(np.exp(-((abs(X)-.0085)/.0022)**2-((Y-1.391)/.010)**2))*fr)                      # ceño
    mul((.80,.66,.60),.22*np.exp(-((abs(X)-(.030+.35*(1.322-Y)))/.0045)**2)*ss(1.286,1.296,Y)*ss(1.326,1.314,Y)*fr)   # surcos junto a la boca
    mul((.80,.68,.64),.30*np.exp(-((abs(X)-.056)/.016)**2-((Y-1.306)/.016)**2)*ss(-.08,-.13,Z))
# cuero cabelludo
if K['estilo']!='casco' or 1: 
    hl=1.4405+.10*np.clip(np.abs(X)-.055,0,1)*-1.2+n(3,.0012); cu=np.maximum(ss(hl-.003,hl+.005,Y),np.maximum(ss(-.108,-.092,Z+n(3,.002))*ss(1.30,1.33,Y+n(3,.003)),ss(-.142,-.128,Z+n(3,.003))*ss(1.352,1.362,Y+n(3,.003)))*(1-ss(.078,.084,np.abs(X))*(Y<1.385))); mix(np.array(K['pelo'])*.62+np.array(K['piel'])*.18,cu*(.9+n(1.2,.05)))
# franja de abajo: dientes, boca y muestras lisas quedan como estaban; ojo nuevo
y0=int(TX*.8535); ab=OR[y0:]/255; u=(np.arange(TX)+.5)/TX; keep=(u>.277)&(u<.497)|(u>.754); col[y0:,keep]=ab[:,keep]
nn=289; X0,Y0=266,1750+1; yy,xx=np.mgrid[0:nn,0:nn]; xx=(xx+.5)/nn*2-1; yy=1-(yy+.5)/nn*2; rr=np.hypot(xx,yy); an=np.arctan2(yy,xx); ir=np.array(K['iris'],np.float32)/255; e=np.ones((nn,nn,3),np.float32)*np.array([.86,.835,.82])*(.80 if ID=='4' else 1); e*=(1-.24*ss(.55,1,rr))[...,None]; e[...,1:]*=(1-.10*ss(.5,.95,rr))[...,None]
fb=rng.normal(size=200); fb=np.interp((an+np.pi)/2/np.pi*200,np.arange(200),np.convolve(np.r_[fb,fb[:4]],[.2,.2,.2,.2,.2],'same')[:200]); RI,RP=.47,.17
ic=ir*(1.10+.45*fb)[...,None]*(1+.6*ss(RI*.95,RP*1.1,rr))[...,None]; ic*=(1-.75*ss(RI*.80,RI,rr))[...,None]; ic*=(1-.35*ss(-.05,.45,yy))[...,None]
k=ss(RI+.025,RI-.02,rr)[...,None]; e=e*(1-k)+np.clip(ic,0,1)*k; k=ss(RP+.02,RP-.02,rr)[...,None]; e=e*(1-k)+.012*k; k=ss(.055,.03,np.hypot(xx+.13,yy-.15))[...,None]; e=e*(1-k)+.95*k
a=(u>.127)&(u<.277); col[y0:,a]=np.array([.62,.58,.57]); col[Y0:Y0+nn,X0:X0+nn]=e
Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).save(f'p{ID}.png')
pelT=franja&(UV[:,0]>=.861)
VK=VC.copy(); VK[pelT]=np.array([.02,.015,.012]) if ID!='3' else np.array([.06,.04,.03])
if ID=='4':   # pestañas cortas y tupidas: línea oscura en vez de puntitos
    ip=np.where(pelT)[0]; io=np.where(~pelT&(np.hypot((abs(P[:,0])-EX)/.024,(P[:,1]-EY)/.016)<1)&(P[:,2]<-.14))[0]
    JV=[]
    for i in ip: d=P[io]-P[i]; j=io[(d*d).sum(1).argmin()]; JV.append(j); P[i]=P[j]+(P[i]-P[j])*.34+np.array([0,0,-.0004])
np.savez(f'c{ID}.npz',P=P,N=N,UV=UV,I=TJ,C=VK)
if ID=='4':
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
    if (pelT).any():
        for i,j in zip(ip,JV): 
            for k in MF: MF[k][i]=MF[k][i]*.34+MF[k][j]*.66
    # ojo: esfera que calza con la del modelo, ya con el tamaño y el giro nuevos
    e=P[OJO&(P0[:,0]>0)]; A=np.c_[2*e,np.ones(len(e))]; c=np.linalg.lstsq(A,(e*e).sum(1),rcond=None)[0]; r=float(np.sqrt(c[3]+(c[:3]**2).sum())); print('ojo',c[:3],r)
    np.savez(f'cz_{LV}.npz',P=P,N=N,UV=UV,I=TI,C=VK,DIE=DIE,arriba=arriba,BOC=BOC,OJO=OJO,PEL=PEL,P0=P0,ojo=np.r_[c[:3],r],su=su,**{'m_'+k:v for k,v in MF.items()}); print('juego',LV,{k:round(float(np.linalg.norm(v,axis=1).max()*1000),1) for k,v in MF.items()})
print('listo',ID)
