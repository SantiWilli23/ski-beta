# arma models/tomas_v4(.l).wasm: une la malla de la cara, el pelo y el cuello, calcula los huesos y escribe el GLB
import os
VUELTA=os.environ.get('V','0')=='1'
import numpy as np, json, base64, sys, io, struct
from PIL import Image, ImageFilter
D='trabajo/'; L=sys.argv[1]; OUT=sys.argv[2]; SC=.92
meta=json.load(open(D+L+'_meta.json')); K=meta['K']
def f(n,k,t='<f4'): return np.fromfile(D+L+'_'+n+'.bin',t).reshape(-1,k)
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1)); G=lambda x,c,a:np.exp(-((x-c)/a)**2)
P=f('cara_position',3)*SC; N=f('cara_normal',3); UV=f('cara_uv',2); Zn=f('cara_zn',3)[:,2]; KU=f('cara_ku',2); T=f('cara_T',3,'<u4'); n=len(P); C=np.ones((n,3))
M={k:f('cara_m_'+k,3)*SC for k in meta['morph']}
# dientes: cada fila en su franja
te=Zn==2; up=KU[:,1]>5; v=KU[:,1]-10*up; UV=UV.copy(); UV[te,0]=.775+np.clip(KU[te,0],-.055,.055)/.055*.057; UV[te,1]=np.where(up,.768,.883)[te]+np.clip(v[te],-.05,1.05)*.096+.002
# ---- pelo, forro y cuello (del casco) a la malla de la cara
hP=f('casco_position',3)*SC; hN=f('casco_normal',3); hU=f('casco_uv',2); hC=f('casco_color',3); hZ=f('casco_zn',3)[:,0]; hK=f('casco_ku',2); hT=f('casco_T',3,'<u4')
fr=hZ==18; tt_=np.abs(hK[fr,0]*2-1)*1.4; kk=ss(.22,.62,tt_)*(1-np.clip(hK[fr,1],0,1)); hP[fr,1]-=.066*kk; hP[fr,0]*=1-.070*kk; hP[fr,2]*=1-.085*kk   # el forro baja por las sienes: tapa el hueco entre el casco y la frente
eq=hZ<1
def saca(m):
    re=np.full(len(hP),-1); re[m]=np.arange(m.sum()); t=hT[m[hT[:,0]]]; return re[t]
Tq=saca(eq); casco=dict(P=hP[eq],N=hN[eq],UV=hU[eq],C=hC[eq],T=Tq)
lat=(hZ==19)&(np.abs(hP[:,0])>.120)&(hP[:,2]<-.05); hP[lat,0]*=.94
ex=~eq; eT=saca(ex); eZ=hZ[ex]; eK=hK[ex]; eU=np.zeros((ex.sum(),2)); eC=hC[ex].copy()
pe=eZ==19; eU[pe]=np.c_[.850+eK[pe,0]*.130,.889+np.clip(eK[pe,1],0,1)*.092]
fo=eZ==18; eU[fo]=(.875,.80); eC[fo]=(.55,.75,1)
cu=eZ==20; w=eK[cu,0]*5%1; eU[cu]=np.c_[.925+np.abs(w*2-1)*.055,.770+eK[cu,1]*.09]
m0=n; P=np.r_[P,hP[ex]]; N=np.r_[N,hN[ex]]; UV=np.r_[UV,eU]; C=np.r_[C,eC]; _f=fo[eT[:,0]]; T=np.r_[T,eT[~_f]+m0,(eT[_f][:,::-1] if VUELTA else eT[_f])+m0]; nt=len(P)   # el forro se ve por los dos lados
for k in M: M[k]=np.r_[M[k],np.zeros((ex.sum(),3))]
E=np.array(K['e'])*SC; er=K['er']*SC; xs=np.where(P[:,0]>=0,1,-1)
# ---- huesos
B={}; par={}
def hu(k,p,pa): B[k]=np.array(p,float); par[k]=pa
hu('cabeza',(0,0,0),None)
rng0=np.random.default_rng(9)
rot=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
# mandíbula: giro rígido que mejor sigue a los dientes de abajo cuando se abre la boca
i=np.where(te&~up)[0]; a=P[i][:,1:]; b=a+M['op'][i][:,1:]; ca,cb=a.mean(0),b.mean(0); H=(a-ca).T@(b-cb); an=np.arctan2(H[0,1]-H[1,0],H[0,0]+H[1,1]); R2=np.array([[np.cos(an),-np.sin(an)],[np.sin(an),np.cos(an)]]); t=cb-R2@ca; piv=np.linalg.solve(np.eye(2)-R2,t)
err=np.linalg.norm((a@R2.T+t)-b,axis=1).max(); print('mandibula giro',np.degrees(an),'centro',piv,'err mm',err*1e3)
hu('mandibula',(0,*piv),'cabeza')
def peso(J,d): return np.clip((J*d).sum(1)/np.maximum((J*J).sum(1),1e-10),0,1)
pc=np.array([0,*piv]); Jm=(P-pc)@rot(an).T+pc-P; dm=np.linalg.norm(M['op'],axis=1); wj=peso(Jm,M['op'])*(dm>1e-5); wj[te&up if len(te)==nt else np.r_[te&up,np.zeros(nt-n,bool)]]=0
W={k:np.zeros(nt) for k in ['cabeza','mandibula','labioS','labioI','comisuraR','comisuraL','cejaR','cejaL','entreR','entreL','parpadoR','parpadoL','ojeraR','ojeraL','cacheteR','cacheteL','fleco','nuca']}
P0=np.array(K['m'])*SC; mw=K['mw']*SC; res={}
op=M['op']-wj[:,None]*Jm
# párpados: giran alrededor del centro del ojo; el de abajo sube un poco
ang={}
for s,sd in (('R',1),('L',-1)):
    e=E*[sd,1,1]; d=M['bl'+s]; r=P-e; l=np.linalg.norm(d,axis=1); q=r+d; a0=np.arctan2(r[:,1],-r[:,2]); a1=np.arctan2(q[:,1],-q[:,2]); da=a1-a0; fr=(l>2e-4)&(r[:,2]<er*.2)&(np.linalg.norm(r,axis=1)<er*1.5)
    ab=np.degrees(np.percentile(da[fr&(da<0)],2)); su=np.degrees(np.percentile(da[fr&(da>0)],98)) if (fr&(da>0)).any() else 0; ang[s]=(ab,su)
    for nm,g,m in (('parpado',ab,da<0),('ojera',su,da>0)):
        J=r@rot(np.radians(g)).T-r; wt=peso(J,d)*(l>1e-5)*m*ss(er*1.9,er*1.3,np.linalg.norm(r,axis=1))*ss(er*.86,er*.50,r[:,1]); W[nm+s]=wt; hu(nm+s,e,'cabeza'); d=d-wt[:,None]*J
    d=d*ss(er*.86,er*.50,r[:,1])[:,None]; res['bl'+s]=d   # las cejas no se mueven al cerrar el ojo
print('parpados grados',ang)
# cejas: suben; afuera y adentro por separado
dy=np.percentile(M['bu'][:,1][M['bu'][:,1]>1e-4],97); up_=np.array([0,dy,0]); wb=np.clip(M['bu'][:,1]/dy,0,1); inn=ss(.052*SC,.026*SC,np.abs(P[:,0]))
for s,sd in (('R',1),('L',-1)):
    m=np.clip(.5+sd*P[:,0]/.010,0,1); W['ceja'+s]=wb*(1-inn)*m; W['entre'+s]=wb*inn*m; hu('ceja'+s,(sd*.066*SC,E[1]+.036*SC,-.165*SC),'cabeza'); hu('entre'+s,(sd*.026*SC,E[1]+.036*SC,-.185*SC),'cabeza')
bu=M['bu']-wb[:,None]*up_
# mandíbula repartida con el labio de abajo; labio de arriba, comisuras y cachetes salen de la parte fija
sk=np.r_[(Zn==1)|(Zn==0),np.zeros(nt-n,bool)]; ad=ss(-.10*SC,-.15*SC,P[:,2])*sk
li=G(P[:,0],0,.026*SC)*G(P[:,1],P0[1]-.008*SC,.0095*SC)*ad; W['labioI']=wj*li; W['mandibula']=wj*(1-li)
lib=1-wj-sum(W[k] for k in W if k[:4] in('parp','ojer','ceja','entr')); lib=np.clip(lib,0,1); print('suma max',(1-lib).max())
ls=G(P[:,0],0,.024*SC)*G(P[:,1],P0[1]+.009*SC,.0095*SC)*ad; W['labioS']=lib*ls; lib=lib*(1-ls)
for s,sd in (('R',1),('L',-1)):
    c=G(P[:,0],sd*mw,.013*SC)*G(P[:,1],K['mc']*SC,.013*SC)*ad; W['comisura'+s]=lib*c; lib=lib*(1-c)
for s,sd in (('R',1),('L',-1)):
    c=G(P[:,0],sd*.066*SC,.026*SC)*G(P[:,1],.158*SC,.026*SC)*ss(-.06*SC,-.12*SC,P[:,2])*sk; W['cachete'+s]=lib*c*.9; lib=lib*(1-c*.9)
hu('labioS',(0,P0[1]+.008*SC,P0[2]),'cabeza'); hu('labioI',(0,P0[1]-.008*SC,P0[2]),'mandibula')
for s,sd in (('R',1),('L',-1)): hu('comisura'+s,(sd*mw,K['mc']*SC,P0[2]+.012),'cabeza'); hu('cachete'+s,(sd*.066*SC,.158*SC,-.150*SC),'cabeza')
# pelo: la raíz queda fija y la punta se mueve
z=np.zeros(nt,bool); z[m0:][pe]=True; kv=np.zeros(nt); kv[m0:][pe]=np.clip(eK[pe,1],0,1)**1.4; fz=P[:,2]<-.09; W['fleco']=kv*(z&fz); W['nuca']=kv*(z&~fz); lib=lib*(1-kv*z)
yf=P[z&fz][:,1].max(); hu('fleco',(0,yf,-.17),'cabeza'); hu('nuca',(0,P[z&~fz][:,1].max(),.10),'cabeza'); W['cabeza']=lib
nom=list(W); A=np.stack([W[k] for k in nom],1); idx=np.argsort(-A,1)[:,:4]; val=np.take_along_axis(A,idx,1); print('perdido al dejar 4 huesos',(A.sum(1)-val.sum(1)).max()); val/=val.sum(1,keepdims=True); idx[val<.004]=0; val[val<.004]=0; val/=val.sum(1,keepdims=True)
v8=np.floor(val*255+.5); v8[:,0]+=255-v8.sum(1)
# ---- gestos: lo que los huesos no cubren queda como forma
MF={}
for k in ['op','sm','sad','pk','gr','sk','bd','bw','blR','blL','sq','wi','to']: MF[k]={'op':op}.get(k,res.get(k,M[k]))
print('resto mm:',{k:round(np.linalg.norm(d,axis=1).max()*1e3,2) for k,d in {'op':op,'bu':bu,**res}.items()}, 'antes', {k:round(np.linalg.norm(M[k],axis=1).max()*1e3,1) for k in ('op','bu','blR')})
# el párpado cerrado nunca se mete en el ojo
for s,sd in (('R',1),('L',-1)):
    e=E*[sd,1,1]; r=P-e; q=P.copy()
    for nm,g in (('parpado',ang[s][0]),('ojera',ang[s][1])): q=q+W[nm+s][:,None]*(r@rot(np.radians(g)).T-r)
    q=q+MF['bl'+s]; v_=q-e; l=np.linalg.norm(v_,axis=1); m=(W['parpado'+s]>.15)&(v_[:,2]<-er*.15)&(l<er*1.105)&(l>er*.6); MF['bl'+s]=MF['bl'+s].copy(); MF['bl'+s][m]+=v_[m]*((er*1.105/l[m])-1)[:,None]; res['bl'+s]=MF['bl'+s]; print('empujados',s,m.sum())
# pestañas nuevas: siguen el borde real del párpado de arriba (rayos desde el centro del ojo) y heredan sus huesos y formas
vieja=np.r_[np.abs(UV[:n,0]-.875)+np.abs(UV[:n,1]-.815)<.004,np.zeros(nt-n,bool)]&(np.abs(P[:,1]-E[1])<.03); print('pestañas viejas',vieja.sum())
piel=np.r_[Zn==1,np.zeros(nt-n,bool)]; T=T[~vieja[T[:,0]]]
nP=[];nU=[];nT=[];nI=[];nV=[];nM={k:[] for k in MF}; base=nt
def nuevo(p,fu,uv=(.875,.80)):
    a,w3=fu; nP.append(p); nU.append(uv); ww={}
    for i,b in zip(a,w3):
        for j,x in zip(idx[i],v8[i]): ww[j]=ww.get(j,0)+x*b
    o=sorted(ww.items(),key=lambda t:-t[1])[:4]; o+=[(0,0)]*(4-len(o)); nI.append([j for j,_ in o]); nV.append([x for _,x in o])
    for k in MF: nM[k].append(sum(MF[k][i]*b for i,b in zip(a,w3)))
    return base+len(nP)-1
for s,sd in (('R',1),('L',-1)):
    e=E*[sd,1,1]; tt=T[piel[T[:,0]]]; c=P[tt].mean(1)-e; tt=tt[(np.linalg.norm(c,axis=1)<er*1.6)&(c[:,2]<er*.4)]; A0,A1,A2=P[tt[:,0]]-e,P[tt[:,1]]-e,P[tt[:,2]]-e; E1,E2=A1-A0,A2-A0
    def rayo(be,al):
        d=np.array([sd*np.sin(be)*np.cos(al),np.sin(al),-np.cos(be)*np.cos(al)]); h_=np.cross(d,E2); det=(E1*h_).sum(1); f_=1/np.where(np.abs(det)<1e-14,1e9,det); u=-(A0*h_).sum(1)*f_; q_=np.cross(-A0,E1); v=(q_@d)*f_; t_=(E2*q_).sum(1)*f_; ok=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t_>er*.8)&(t_<er*1.5)
        if not ok.any(): return None
        i=np.where(ok)[0][np.argmax(t_[ok])]; return d*t_[i],(tt[i],(1-u[i]-v[i],u[i],v[i]))
    bs=np.linspace(K['Ab']['b0']-.05,K['Ab']['b1']+.03,61); al_=[]
    for be in bs:
        a=next((q for q in (-.12,-.2,-.05,-.28,0) if rayo(be,q) is None),None)
        if a is None: al_.append(np.nan); continue
        while a<.6 and rayo(be,a) is None: a+=.01
        al_.append(a)
    al_=np.array(al_); g=~np.isnan(al_); bs=bs[g]; al_=al_[g]; z=np.polyfit(bs,al_,5); al_=np.where(True,np.polyval(z,bs),al_); print('borde',s,round(bs[0],2),round(bs[-1],2),al_.min().round(2),al_.max().round(2))
    b0,b1=bs[0],bs[-1]; NL=15
    def borde(x,sub=.012):
        be=b0+(b1-b0)*x
        for k in range(14):
            h_=rayo(be,np.polyval(z,be)+sub+k*.008)
            if h_: return h_
    pr=None
    for i in range(41):   # línea fina pegada al borde
        x=i/40; r1=borde(x,.004); r2=borde(x,.030+.035*np.sin(np.pi*min(1,x*1.15)))
        if not r1 or not r2: pr=None; continue
        k=[nuevo(e+r1[0]*1.018,r1[1]),nuevo(e+r2[0]*1.018,r1[1])]
        if pr: nT.extend([(pr[0],pr[1],k[0]),(pr[1],k[1],k[0]),(pr[0],k[0],pr[1]),(pr[1],k[0],k[1])])
        pr=k
    for i in range(NL):   # pelos: curvos, más largos hacia afuera
        x=.06+.93*i/(NL-1); r1=borde(x)
        if not r1: continue
        d=r1[0]/np.linalg.norm(r1[0]); la=er*(.05+.10*np.sin(np.pi*min(1,.18+x*.72)))*(1+.25*(rng0.random()-.5))*.9; ab_=np.array([sd*(.55*x-.18)+.18*(rng0.random()-.5),0,0]); p0=e+r1[0]*1.01; m1=p0+(d*.85+ab_*.6+np.array([0,.10,0]))*la*.55; m2=p0+(d*1.0+ab_*1.4+np.array([0,.62,0]))*la; w_=np.cross(d,[0,1,0]); w_/=np.linalg.norm(w_); g_=er*.040
        k=[nuevo(q,r1[1]) for q in (p0-w_*g_,p0+w_*g_,m1-w_*g_*.8,m1+w_*g_*.8,m2)]
        for a,b,c_ in ((0,1,2),(1,3,2),(2,3,4)): nT.extend([(k[a],k[b],k[c_]),(k[a],k[c_],k[b])])
m_=len(nP); P=np.r_[P,nP]; N=np.r_[N,np.tile([0,.5,-.86],(m_,1))]; UV=np.r_[UV,nU]; C=np.r_[C,np.full((m_,3),.55)]; T=np.r_[T,np.array(nT,T.dtype)]; v8=np.r_[v8,np.floor(np.array(nV)+.5)]; idx=np.r_[idx,nI]
for k in MF: MF[k]=np.r_[MF[k],nM[k]]
nt=len(P)
if 0: pass
# ---- texturas
S=2048; rng=np.random.default_rng(4)
def abre(n): im=np.asarray(Image.open(D+'u_'+n+'.png').convert('RGBA')).astype(float); return im[...,:3],im[...,3]/255
def dil(c,a,it=24):
    a=(a>.6).astype(float); c=c*a[...,None]
    for _ in range(it):
        sa=np.zeros_like(a); sc=np.zeros_like(c)
        for dx,dy in((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)): ra=np.roll(a,(dx,dy),(0,1)); sa+=ra; sc+=np.roll(c,(dx,dy),(0,1))*ra[...,None]
        m=(a==0)&(sa>0); c[m]=sc[m]/sa[m][:,None]; a[m]=1
    return c,a
def ruido(w,h,cx,cy):
    g=rng.random((cy+2,cx+2)); return np.asarray(Image.fromarray((g*255).astype('u1')).resize((w,h),Image.BICUBIC)).astype(float)/255
if L=='u':
    col,ac=abre('col'); bg=np.array([199,137,107.]); col,a2=dil(col,ac); col[a2==0]=bg
    # cejas: sin motas claras entre los pelos
    r=(slice(270,350),slice(600,1420)); z_=col[r]; im=Image.fromarray(z_.clip(0,255).astype('u1')); mi=np.asarray(im.filter(ImageFilter.MedianFilter(9))).astype(float); lu=z_.mean(2); lm=mi.mean(2); k=((lu-lm)>14)&(lm<105); z_[k]=mi[k]; col[r]=z_; print('motas',k.sum())
    oj,ao=abre('ojo'); oj,ao=dil(oj,ao,12); m=ao>0; m[:,490:]=False; m[:1550]=False; col[m]=oj[m]
    rug,ar=abre('rug'); rug,ar=dil(rug,ar); rug=rug[...,0]; rug[ar==0]=150; nor,an_=abre('nor'); nor,an_=dil(nor,an_); nor[an_==0]=(128,128,255)
    y,x=np.mgrid[0:S,0:S]; u=(x+.5)/S; vv=(y+.5)/S
    srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)*255
    for ar_,v0 in ((1,.768),(0,.883)):
        m=(u>.7155)&(u<.8345)&(vv>v0-.003)&(vv<v0+.103); X=np.abs((u[m]-.775)/.057*.055); V=(vv[m]-.002-v0)/.096; e1=.0122 if ar_ else .0092; e2=e1+(.0098 if ar_ else .0094); ed=np.array([0,e1,e2,e2+.0105,e2+.0225,e2+.0365,9]); j=np.searchsorted(ed,X,'right')-1; t=(X-ed[j])/(ed[j+1]-ed[j]); bo=np.minimum(t,1-t); b=V if ar_ else 1-V; hue=ss(.07,.01,bo); redo=b-.11*np.abs(t*2-1)**4
        d=np.array([1,.94,.83])*(.86+.14*ss(0,.3,bo))[:,None]; d=d*(1-.55*hue[:,None])+np.array([.2,.07,.05])*.55*hue[:,None]; en=ss(.74,.82,b+.10*np.abs(t*2-1)**2)[:,None]; d=d*(1-en)+np.array([.52,.17,.15])*en; d*=(1-.65*ss(.018,.045,X))[:,None]; d[(redo<.02)&(b<.4)]=(.05,.008,.008); col[m]=srgb(d); rug[m]=60; nor[m]=(128,128,255)
    m=(u>.84)&(u<.91)&(vv>.76)&(vv<.87); rug[m]=236
    # hebras del pelo y polar del cuello
    m=(u>.842)&(u<.988)&(vv>.881)&(vv<.988); ys,xs_=np.where(m); h,w=ys.max()-ys.min()+1,xs_.max()-xs_.min()+1; q=.62+.42*ruido(w,h,38,3)+.22*ruido(w,h,95,4); col[m]=srgb(np.clip(np.repeat((q*1.02).reshape(-1,1),3,1),0,1)); rug[m]=150; nor[m]=(128,128,255)
    m=(u>.918)&(u<.988)&(vv>.762)&(vv<.868); ys,xs_=np.where(m); h,w=ys.max()-ys.min()+1,xs_.max()-xs_.min()+1; q=.62+.5*ruido(w,h,30,40)*ruido(w,h,60,80)**.5; col[m]=srgb(np.clip(np.repeat(q.reshape(-1,1),3,1),0,1)); rug[m]=242
    np.savez('trabajo/tex.npz',col=col.clip(0,255).astype('u1'),rug=rug.clip(0,255).astype('u1'),nor=nor.clip(0,255).astype('u1'))
t=np.load('trabajo/tex.npz')
def web(a,s,q): b=io.BytesIO(); Image.fromarray(a).resize((s,s),Image.LANCZOS).save(b,'WEBP',quality=q,method=6); return b.getvalue()
if L=='u':
    r=t['rug']; mr=np.stack([np.zeros_like(r),r,np.zeros_like(r)],-1); im=[web(t['col'],2048,90),web(t['nor'],2048,86),web(mr,512,80)]
else: im=[web(t['col'],1024,86)]
print('texturas KB',[len(b)//1024 for b in im])
# ---- GLB
BIN=bytearray(); bv=[]; ac=[]
def view(b,tg=None):
    while len(BIN)%4: BIN.append(0)
    d=dict(buffer=0,byteOffset=len(BIN),byteLength=len(b)); BIN.extend(b)
    if tg: d['target']=tg
    bv.append(d); return len(bv)-1
def acc(a,ty,ct,norm=False,mm=False,tg=34962):
    st=a.shape[1] if a.ndim>1 else 1; k={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[ty]
    d=dict(componentType=ct,count=len(a),type=ty)
    if a.ndim>1 and st>k: b=view(a.tobytes(),tg); bv[b]['byteStride']=st*a.itemsize
    else: b=view(a.tobytes(),tg)
    d['bufferView']=b
    if norm:d['normalized']=True
    if mm:d['min']=a[:,:k].min(0).tolist();d['max']=a[:,:k].max(0).tolist()
    ac.append(d); return len(ac)-1
q16=lambda a:np.round(np.clip(a,-1,1)*32767).astype('<i2'); q8=lambda a:np.round(np.clip(a,-1,1)*127).astype('i1'); pad=lambda a:np.c_[a,np.zeros(len(a),a.dtype)]
def malla(P,N,UV,C,T,skin=None,morph=None):
    at=dict(POSITION=acc(pad(q16(P)),'VEC3',5122,True,True),NORMAL=acc(pad(q8(N)),'VEC3',5120,True),TEXCOORD_0=acc(np.round(np.clip(UV,0,1)*65535).astype('<u2'),'VEC2',5123,True),COLOR_0=acc(np.c_[np.clip(C,0,1)*255+.5,np.full(len(P),255)].astype('u1'),'VEC4',5121,True))
    if skin: at['JOINTS_0']=acc(skin[0].astype('u1'),'VEC4',5121); at['WEIGHTS_0']=acc(skin[1].astype('u1'),'VEC4',5121,True)
    pr=dict(attributes=at,indices=acc(T.astype('<u2' if len(P)<65536 else '<u4').ravel(),'SCALAR',5123 if len(P)<65536 else 5125,tg=34963),material=0); me=dict(primitives=[pr])
    if morph:
        pr['targets']=[]
        for k,d in morph.items():
            i=np.where(np.linalg.norm(d,axis=1)>5e-5)[0]; q=q16(d[i]); pr['targets'].append(dict(POSITION=len(ac))); ac.append(dict(componentType=5122,normalized=True,count=len(P),type='VEC3',min=np.minimum(q.min(0),0).tolist(),max=np.maximum(q.max(0),0).tolist(),sparse=dict(count=len(i),indices=dict(bufferView=view(i.astype('<u2').tobytes()),componentType=5123),values=dict(bufferView=view(q.tobytes())))))
        me['extras']=dict(targetNames=list(morph)); me['weights']=[0]*len(morph)
    return me
op_,on_,ou_=f('ojo_position',3)*SC*K['eo'],f('ojo_normal',3),f('ojo_uv',2)
ms=[malla(P,N,UV,C,T,(idx,v8),MF),malla(casco['P'],casco['N'],casco['UV'],casco['C'],casco['T']),malla(op_,on_,ou_,np.ones((len(op_),3)),f('ojo_T',3,'<u4'))]
nd=[dict(name='cara4',mesh=0,skin=0),dict(name='casco4',mesh=1),dict(name='ojo4',mesh=2)]
id_={k:3+i for i,k in enumerate(nom)}
for k in nom: nd.append(dict(name='c_'+k,translation=[float(x) for x in (B[k]-(B[par[k]] if par[k] else 0))]))
for k in nom:
    if par[k]: nd[id_[par[k]]].setdefault('children',[]).append(id_[k])
ib=np.stack([np.r_[np.eye(4)[:3].T.ravel().reshape(4,3)[:0].ravel()] if 0 else np.block([[np.eye(3),-B[k][:,None]],[np.zeros((1,3)),1]]).T.ravel() for k in nom]).astype('<f4')
ex=dict(ang=[round(float(np.radians(x)),4) for x in (np.degrees(an),ang['R'][0],ang['R'][1])],ceja=float(dy),ojo=[float(x) for x in E],er=float(er))
J=dict(asset=dict(version='2.0',generator='ski-beta personajes6'),scene=0,scenes=[dict(nodes=[0,1,2,3],extras=ex)],nodes=nd,meshes=ms,skins=[dict(joints=[id_[k] for k in nom],inverseBindMatrices=acc(ib,'MAT4',5126,tg=None))])
im=[dict(mimeType='image/webp',bufferView=view(b)) for b in im]
mt=dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=1 if L=='u' else .6),name='cara4')
if L=='u': mt['normalTexture']=dict(index=1); mt['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(index=2)
J.update(images=im,textures=[dict(source=i,sampler=0) for i in range(len(im))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],materials=[mt],accessors=ac,bufferViews=bv,extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'])
while len(BIN)%4: BIN.append(0)
J['buffers']=[dict(byteLength=len(BIN))]; js=json.dumps(J,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(BIN))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(BIN),0x004E4942)+bytes(BIN)); print(OUT,(28+len(js)+len(BIN))//1024,'KB vert',nt,'tri',len(T),'casco',len(Tq),ex)
