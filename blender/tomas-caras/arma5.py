"""python3 arma5.py u|l salida.wasm   arma la cara 1B: dientes, encías, lengua, huesos, gestos y pelo. Va después de cara5.py"""
import sys,io,json,subprocess; from gl import *; from com import comp,solda,normales; exec(open('glb.py').read())
LV,OUT=sys.argv[1:3]; U_=LV=='u'; z=np.load('trabajo.npz'); S=.00045; CX,CYP,EY=512.,452.,.205
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); W3=lambda px,py,zz:np.stack([(CX-np.asarray(px,float))*S,EY+(CYP-np.asarray(py,float))*S,np.broadcast_to(zz,np.shape(px))],-1)
P,q0,P0,UV,T,isl,piel=[z[k] for k in('Pf','q0','P0','UV','T','isl','piel')]; w_=z['w']; n0=len(P)
chic=np.array([(isl==i).sum()<60 for i in range(isl.max()+1)]); K=3600; nv=np.c_[450-P0[:,0]*K,500-(P0[:,1]-1.33)*K]
B_,M_,_=raster(np.c_[nv[:,0],nv[:,1]],P0[:,2],T[piel[T].all(1)],P0,900,1000); zn=lambda q:B_[q[:,1].round().astype(int).clip(0,999),q[:,0].round().astype(int).clip(0,899),2]
bocaz=piel&(np.abs(P0[:,0])<.034)&(np.abs(nv[:,1]-672)<48); prof=P0[:,2]-np.minimum.reduce([zn(nv+[0,o_]) for o_ in(-14,0,14)]); hondo=bocaz&(prof>.0062)
fuera=chic[isl]|np.isin(isl,[29,119,60,61,91])|hondo; ore=(np.abs(P[:,0])>.128)|(P[:,2]>.055); T=T[~fuera[T].any(1)&~ore[T].all(1)]; N=normales(P,T,w_)
abajo=(nv[:,1]>672)|(bocaz&(P0[:,1]<1.33+(500-672)/K))
C=np.ones((n0,3)); X,Y=q0.T; g=lambda c,r,p=2:np.exp(-(np.abs((X-c[0])/r[0])**p+np.abs((Y-c[1])/r[1])**p)); fr=ss(-.035,-.095,P[:,2])*piel
seam=np.interp(X,[402,452,512,575,628],[663,670,677,671,662]); MC=(402,663),(628,662)
# ================= huesos
B={}; par={}
def hu(k,p,pa='cabeza'): B[k]=np.array(p,float); par[k]=pa
nom=['cabeza','mandibula','labioS','labioI','comisuraR','comisuraL','cejaR','cejaL','entreR','entreL','parpadoR','parpadoL','ojeraR','ojeraL','cacheteR','cacheteL','fleco','nuca']
E=np.array([z['mx'],0,0]); R=.0232
# centro del ojo: el globo queda justo detrás del borde de los párpados
pr=[]
for E_,sg in zip(z['Fe'],(1,-1)):
    for p in E_[:16]: k=np.flatnonzero(piel&(P0[:,2]<-.15)); k=k[np.argmin(((q0[k]-p)**2).sum(1))]; pr.append(P[k]*[sg,1,1])
pr=np.array(pr); E[0]=(pr[:,0].min()+pr[:,0].max())/2*.985; E[1]=z['my']-.0002; dd=((pr[:,:2]-E[:2])**2).sum(1); E[2]=np.percentile(pr[:,2]+np.sqrt(np.maximum(R*R-dd,1e-8)),62)+.0007; print('ojo',E.round(4))
AJ=-.31; PJ=np.array([0,.128,-.030])
hu('cabeza',(0,0,0),None); hu('mandibula',PJ); hu('labioS',W3(514,660,-.178)); hu('labioI',W3(514,694,-.176),'mandibula')
for s,sg in(('R',1),('L',-1)):
    hu('comisura'+s,W3(514-sg*113,663,-.160)); hu('ceja'+s,W3(512-sg*150,392,-.150)); hu('entre'+s,W3(512-sg*72,385,-.165)); hu('parpado'+s,E*[sg,1,1]); hu('ojera'+s,E*[sg,1,1]); hu('cachete'+s,W3(512-sg*165,590,-.140))
hu('fleco',(0,.322,-.150)); hu('nuca',(0,.170,.100))
rot=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
W={k:np.zeros(n0) for k in nom}
# mandíbula: bajo la boca todo; hacia la oreja se va abriendo de a poco
dx=np.abs(X-514); L=np.interp(dx,[0,113,250,330],[672,663,575,520]); wo=ss(-46,92,Y-L); uu=np.clip(dx/113,0,1); wi=np.where(abajo&(Y>640),1-.70*uu**2.6,.30*uu**5*ss(575,640,Y)); t=ss(104,132,dx); wj=wi*(1-t)+wo*t; wj=np.where(bocaz&(dx<113)&(Y>630)&(Y<715),wi*(1-t)+wo*t,wj); wj*=ss(.045,-.050,P[:,2]); wj*=1-.75*ss(.040,-.010,P[:,1]); wj*=piel
# párpados
AU=0; AO=.075; ang={}; par_w={}
for s,sg,E_ in(('R',1,z['Fe'][0]),('L',-1,z['Fe'][1])):
    e=E*[sg,1,1]; C_=E_[:16]; o=C_[np.argsort(C_[:,0])]; x0,x1=o[0,0],o[-1,0]; lin_=np.interp(C_[:,0],[x0,x1],[o[0,1],o[-1,1]]); up=C_[C_[:,1]<=lin_+.5]; lo=C_[C_[:,1]>=lin_-.5]; up=up[np.argsort(up[:,0])]; lo=lo[np.argsort(lo[:,0])]; xs=np.linspace(x0,x1,41); fu=np.interp(xs,up[:,0],up[:,1]); fl=np.interp(xs,lo[:,0],lo[:,1])
    cand=np.flatnonzero(piel&(P0[:,2]<-.15)&(np.hypot(X-(x0+x1)/2,Y-o[:,1].mean())<90))
    def borde(px,py): k=cand[np.argsort(((q0[cand]-[px,py])**2).sum(1))[:4]]; k=k[np.argmin(P[k,2])]; r=P[k]-e; return np.arctan2(r[1],-r[2])
    au=np.array([borde(a,b) for a,b in zip(xs,fu)]); al=np.array([borde(a,b) for a,b in zip(xs,fl)]); k5=np.ones(7)/7; sua=lambda v:np.convolve(np.pad(v,3,'edge'),k5,'valid'); au,al=sua(au),sua(al); ab=np.clip(au-al,0,None); ang[s]=ab.max(); ce=np.clip((X-x0)/(x1-x0),0,1); Ab=np.interp(X,xs,ab)*ss(x0-10,x0+4,X)*ss(x1+10,x1-4,X); yu=np.interp(X,xs,fu); yl=np.interp(X,xs,fl); par_w[s]=(Ab,yu,yl,(fu+fl).mean()/2,x0,x1)
AU=max(ang.values())-AO*.9; print('cierre grados',np.degrees(AU),ang)
for s,sg in(('R',1),('L',-1)):
    Ab,yu,yl,ym,x0,x1=par_w[s]; cer=fr*((X>x0-12)&(X<x1+12)); mid=(yu+yl)/2; arr=Y<mid; wl=np.where(~arr,ss(26,4,Y-yl),0)*np.minimum(Ab/Ab.max(),1)**.6; wu=np.where(arr,ss(21,2.5,yu-Y),0)*np.clip((Ab-AO*np.minimum(Ab/Ab.max(),1)**.6)/AU,0,1); W['parpado'+s]=wu*cer; W['ojera'+s]=wl*cer
# el cierre de verdad sale del parpadeo que ya tenía la malla: lo que es giro va al hueso y el resto queda como forma
lj_=np.minimum(np.linalg.norm(P-E,axis=1),np.linalg.norm(P-E*[-1,1,1],axis=1))/R; CER=z['CER']*(piel*ss(2.3,1.7,lj_))[:,None]; giros={}
for s,sg in(('R',1),('L',-1)):
    e=E*[sg,1,1]; d_=CER*((sg*P[:,0]>0)*1.)[:,None]; r=P-e; l=np.linalg.norm(d_,axis=1); q=r+d_; a0=np.arctan2(r[:,1],-r[:,2]); da=np.arctan2(q[:,1],-q[:,2])-a0; fr_=(l>2e-4)&(r[:,2]<0)&(np.linalg.norm(r,axis=1)<R*1.35); giros[s]=(np.percentile(da[fr_&(da<0)],1.5),np.percentile(da[fr_&(da>0)],97) if (fr_&(da>0)).sum()>5 else .04)
AU=-min(giros['R'][0],giros['L'][0]); AO=max(.05,min(.14,(giros['R'][1]+giros['L'][1])/2)); print('cierre de Nico, grados',np.degrees(AU).round(1),np.degrees(AO).round(1),giros); RES={}
for s,sg in(('R',1),('L',-1)):
    e=E*[sg,1,1]; d_=CER*((sg*P[:,0]>0)*1.)[:,None]; r=P-e; l=np.linalg.norm(d_,axis=1); q=r+d_; da=np.arctan2(q[:,1],-q[:,2])-np.arctan2(r[:,1],-r[:,2])
    for nm,g_,m in(('parpado',-AU,da<0),('ojera',AO,da>0)):
        Jg=r @ rot(g_).T-r; w=np.clip((Jg*d_).sum(1)/np.maximum((Jg*Jg).sum(1),1e-10),0,1)*(l>4e-5)*m*(r[:,2]<0); W[nm+s]=w; d_=d_-w[:,None]*Jg
    RES[s]=d_
res=1-sum(W[k] for k in W if k[:3] in('par','oje')); W['mandibula']=wj*res; lab=np.exp(-((X-514)/52)**4)*fr
li=W['mandibula']*lab*np.exp(-((Y-690)/17)**2)*abajo; W['labioI']=li; W['mandibula']-=li; lib=1-sum(W.values())
def toma(k,w): global lib; W[k]=lib*np.clip(w,0,1); lib=lib-W[k]
toma('labioS',lab*np.exp(-((Y-662)/17)**2)*~abajo)
# la ceja entera se mueve pareja: el peso sigue su curva y no una franja horizontal
yc=np.zeros(n0)
for e_ in(z['ce0'],z['ce1']): o=np.argsort(e_[:,0]); k=(X<512) if e_[:,0].mean()<512 else (X>=512); yc[k]=np.interp(X[k],e_[o,0],e_[o,1])
cej_=ss(yc+30,yc+13,Y)*ss(yc-72,yc-30,Y)*ss(272,226,np.abs(X-512))
for s,sg,mc in(('R',1,MC[0]),('L',-1,MC[1])): toma('comisura'+s,g(mc,(28,26))*fr)
for s,sg in(('R',1),('L',-1)):
    toma('cachete'+s,.9*g((512-sg*165,588),(62,50))*fr); m=np.clip(.5+sg*(512-X)/24,0,1); inn=ss(118,58,np.abs(512-X)); wb=cej_*fr*m; toma('ceja'+s,wb*(1-inn)); W['entre'+s]=np.zeros(n0); toma('entre'+s,wb*inn/np.maximum(1-wb*(1-inn),.05))
W['cabeza']=np.clip(lib,0,1); print('suma',np.round(sum(W.values()).min(),3),np.round(sum(W.values()).max(),3))
# ================= gestos (px de la foto hacia la derecha y abajo; z en metros)
def M0(): return np.zeros((n0,3))
def mv(M,w,dx=0,dy=0,dz=0): M+=np.c_[-np.broadcast_to(dx,n0)*S,-np.broadcast_to(dy,n0)*S,np.broadcast_to(dz,n0)]*(w*fr)[:,None]; return M
u_=(X-514)/113; enb=np.exp(-np.abs(u_/1.05)**6); MF={}
labs=lambda a=20:np.exp(-((Y-seam)/a)**2)*enb
# abrir: las comisuras entran un poco, los cachetes se estiran y el labio de abajo se redondea
m=M0()
for sg,mc in((-1,MC[0]),(1,MC[1])): mv(m,g(mc,(44,46)),dx=-sg*15,dy=6); mv(m,g((512+sg*165,620),(60,70)),dx=-sg*5,dz=.0022)
mv(m,labs(18)*~abajo*np.clip(1-u_**2,0,1),dy=-4.5); MF['op']=m
# sonrisa: comisuras afuera y arriba, cachetes llenos, pliegue suave y el ojo se achina
m=M0()
for sg,mc in((-1,MC[0]),(1,MC[1])): mv(m,g(mc,(46,34)),dx=sg*17,dy=-15,dz=.0030); mv(m,g((512+sg*158,600),(58,42)),dy=-9,dz=-.0060); mv(m,g((512+sg*142,655),(20,34)),dx=sg*3,dz=.0016); mv(m,g((512+sg*122,496),(52,13)),dy=-3.2)
mv(m,labs(22)*np.exp(-(u_/.62)**2)*abajo,dy=3.0,dz=.0014); mv(m,labs(24)*~abajo*np.clip(1-np.abs(u_)**3,0,1),dy=-4.5,dz=.0006); MF['sm']=m
# pena: comisuras abajo, el labio de abajo sube y sale, mentón apretado
m=M0()
for sg,mc in((-1,MC[0]),(1,MC[1])): mv(m,g(mc,(44,34)),dx=-sg*6,dy=15); mv(m,g((512+sg*150,700),(36,40)),dy=4,dz=-.0014)
mv(m,labs(22)*np.exp(-(u_/.55)**2),dy=-4.5,dz=-.0022); mv(m,g((512,742),(52,26)),dy=-5,dz=-.0022); MF['sad']=m
# beso
k=np.exp(-((Y-seam)/40)**2)*np.exp(-np.abs((X-514)/150)**4); MF['pk']=mv(mv(M0(),k,dx=-(X-514)*.40,dz=-.0085*np.exp(-((X-514)/70)**2)),labs(20)*np.exp(-(u_/.6)**2)*np.where(abajo,1,-1),dy=3.5)
# dientes: los labios se separan
ar=np.clip(1-np.abs(u_)**2.6,0,1)**.7; m=mv(mv(M0(),~abajo*ss(-60,-4,Y-seam)*ar,dy=-11,dz=-.0006),abajo*ss(70,6,Y-seam)*ar,dy=14,dz=-.0006)
for sg,mc in((-1,MC[0]),(1,MC[1])): mv(m,g(mc,(44,30)),dx=sg*11,dy=1)
MF['gr']=m
# sonrisa ladeada
m=M0(); mv(m,g(MC[0],(50,36)),dx=-16,dy=-17,dz=.0028); mv(m,g((354,598),(58,42)),dy=-10,dz=-.0058); mv(m,g((390,496),(50,13)),dy=-4); mv(m,g(MC[1],(40,28)),dx=-3,dy=2); MF['sk']=m
# ceño y cejas de preocupado
m=M0(); m2=M0()
dc=np.abs(X-512); mv(m,cej_,dx=-np.sign(X-512)*np.interp(dc,[0,20,70,130,240],[0,5,8,3,0]),dy=np.interp(dc,[0,40,75,130,190,240],[7,11,11,4,-1,0]),dz=-.0012); mv(m2,cej_,dx=-np.sign(X-512)*np.interp(dc,[0,20,70,130,240],[0,2,4,1,0]),dy=np.interp(dc,[0,40,75,130,190,240],[-9,-13,-12,-4,3,2]))
mv(m,g((512,402),(15,26)),dz=.0016); MF['bd'],MF['bw']=m,m2
# ojos achinados y muy abiertos
m=M0(); m2=M0()
for s,sg in(('R',1),('L',-1)):
    Ab,yu,yl,ym,x0,x1=par_w[s]; f_=np.minimum(Ab/Ab.max(),1)**.6; mv(m,(Y>(yu+yl)/2)*ss(44,4,Y-yl)*f_,dy=-7); mv(m,(Y<=(yu+yl)/2)*ss(22,2,yu-Y)*f_,dy=3); mv(m2,(Y<=(yu+yl)/2)*ss(24,2,yu-Y)*f_,dy=-5.5); mv(m2,(Y>(yu+yl)/2)*ss(24,2,Y-yl)*f_,dy=2)
MF['sq'],MF['wi']=m,m2
MF['to']=mv(M0(),abajo*labs(26),dy=9,dz=-.0015)
for s in 'RL': MF['bl'+s]=M0()
# en reposo la boca queda bien cerrada: los labios se montan un poco
cie=np.exp(-((Y-seam)/15)**2)*np.exp(-np.abs((X-514)/124)**8); P=mv(P.copy(),cie*abajo,dy=-2.8); P=mv(P,cie*~abajo,dy=1.3)
# los párpados nunca entran al ojo: ni quietos, ni cerrados, ni achinados
def afuera(Q,e,w,c): r=Q-e; l=np.linalg.norm(r,axis=1); k=(w>.02)&(r[:,2]<0)&(l<R+c)&(l>R*.55); Q=Q.copy(); Q[k]=e+r[k]*((R+c)/l[k])[:,None]; return Q
for s,sg in(('R',1),('L',-1)):
    e=E*[sg,1,1]; wt=W['parpado'+s]+W['ojera'+s]; P=afuera(P,e,wt,.0007)
    for k in('sq','wi','sm','sk'): MF[k]=MF[k]+(afuera(P+MF[k],e,wt,.0007)-(P+MF[k]))
    r=P-e; gir=W['ojera'+s][:,None]*(r @ rot(AO*1.5).T-r); alr=(np.linalg.norm(r,axis=1)<R*1.5)&(Y>(par_w[s][1]+par_w[s][2])/2)
    for k in('sm','sk'): Q=P+MF[k]+gir; MF[k]=MF[k]+(afuera(Q,e,np.maximum(wt,alr*1.),.0012)-Q)
    r=P-e; cer=P+W['parpado'+s][:,None]*(r @ rot(-AU).T-r)+W['ojera'+s][:,None]*(r @ rot(AO).T-r); c0=cer; MF['bl'+s]=afuera(cer+RES[s],e,wt+(np.linalg.norm(RES[s],axis=1)>1e-4),.0009)-c0; print('empuje párpado mm',np.linalg.norm(MF['bl'+s],axis=1).max()*1e3)
N=normales(P,T,w_)
# piel de niño: la malla original trae un grano fino de adulto; se alisa la luz (las normales), menos en ojos, nariz y labios
ng=int(w_.max())+1 if w_.ndim==1 else 0; Ew=np.unique(np.sort(np.concatenate([w_[T[:,[0,1]]],w_[T[:,[1,2]]],w_[T[:,[2,0]]]]),1),axis=0); Ng=np.zeros((ng,3)); Ng[w_]=N; fino=np.clip(g((390,452),(62,34),4)+g((634,447),(62,34),4)+g((514,672),(120,24),4)+g((510,580),(44,26),4),0,1)*fr; Kg=np.zeros(ng); Kg[w_]=1-fino; gr_=np.bincount(Ew.ravel(),minlength=ng)
def alisa(V,n_):
    for _ in range(n_): A=np.zeros_like(V); np.add.at(A,Ew[:,0],V[Ew[:,1]]); np.add.at(A,Ew[:,1],V[Ew[:,0]]); V=V+(A/np.maximum(gr_,1)[:,None]-V)*(.75*Kg)[:,None]
    return V
N2=alisa(Ng,6)[w_]; N2/=np.linalg.norm(N2,axis=1,keepdims=True)+1e-9; print('grano alisado, grados',np.degrees(np.arccos(np.clip((N*N2).sum(1),-1,1)))[piel].mean().round(2)); N=np.where(piel[:,None],N2,N)
# ================= boca por dentro: saco, encías, dientes y lengua
zl=P[piel&(np.abs(X-513)<9)&(np.abs(Y-669)<10)&~hondo][:,2].min(); print('labio',zl); ex=dict(P=[],N=[],UV=[],C=[],T=[],J=[],W=[],M=[]); oe=0; PAT=dict(osc=(.75,.93),len=(.80,.93),enc=(.85,.93),die=(.90,.93),bla=(.95,.93)); ib={k:i for i,k in enumerate(nom)}
def pieza(p,t,pat,c,hueso,hacia=None,mor=None,nn=None):
    global oe
    sh=p.shape[:-1]; q=p.reshape(-1,3); 
    if nn is None:
        tx,ty=np.gradient(p,axis=1),np.gradient(p,axis=0); nn=np.cross(ty,tx); nn=nn/(np.linalg.norm(nn,axis=-1,keepdims=True)+1e-12)
    nn=nn.reshape(-1,3); h_,w__=sh; i=(np.arange(h_-1)[:,None]*w__+np.arange(w__-1)[None]).ravel(); t_=np.r_[np.c_[i,i+1,i+w__],np.c_[i+1,i+w__+1,i+w__]]
    d=np.broadcast_to(np.array([0,0,-1.]) if hacia is None else hacia,(len(q),3)); k=np.sign((nn*d).sum(1)); nn=nn*np.where(k==0,1,k)[:,None]; fn=np.cross(q[t_[:,1]]-q[t_[:,0]],q[t_[:,2]]-q[t_[:,0]]); m=(fn*nn[t_[:,0]]).sum(1)<0; t_[m]=t_[m][:,::-1]
    ex['P'].append(q); ex['N'].append(nn); ex['UV'].append(np.tile(PAT[pat],(len(q),1))); ex['C'].append(np.broadcast_to(np.asarray(c,float).reshape(-1,1) if np.ndim(c) else c,(len(q),1))*np.ones(3)); ex['T'].append(t_+oe); W_=np.zeros((len(q),18)); 
    if isinstance(hueso,str): W_[:,ib[hueso]]=1
    else: W_=hueso.reshape(-1,18)
    ex['W'].append(W_); ex['M'].append({k:np.broadcast_to(v,(len(q),3)) for k,v in (mor or {}).items()}); oe+=len(q)
pk_=np.flatnonzero(piel&~hondo&(prof<.004)&(P[:,2]<-.09)&(np.abs(X-514)<190)&(Y>560)&(Y<830)); cara_=P[pk_]
def atras(p,mg):
    q=p.reshape(-1,3).copy(); d2=((q[:,None,:2]-cara_[None,:,:2])**2).sum(2); k=np.argsort(d2,1)[:,:5]; zz=cara_[k,2].max(1)+mg; q[:,2]=np.maximum(q[:,2],zz); return q.reshape(p.shape)
nd=11 if U_ else 6
def arco(x): return .0120*(np.abs(x)/62)**2.1
def fila(anchos,y0,largos,zf,hueso,arriba,esc):
    rg=np.random.default_rng(6+arriba)
    for s_ in(-1,1):
        x=.35
        for i,(an,la) in enumerate(zip(anchos,largos)):
            a_=np.linspace(-1,1,nd); b_=np.linspace(0,1,nd+2); A_,B2=np.meshgrid(a_,b_); cx_=x+an/2; x+=an+.05; an2=an*(1-.16*(1-B2)**1.5)*(1-.10*ss(.72,1,B2)*1.)     # angosto en la encía, esquinas redondas
            pun=(np.abs(A_)**3.2)*(.10+.05*(i==0)); y_=y0+(1 if arriba else -1)*(B2*la*(1-pun*ss(.55,1,B2))+rg.normal()*.35); xx=514+s_*cx_+A_*an2/2+rg.normal()*.15
            bom=(1-np.abs(A_)**2.6)*.0021*esc*(.55+.45*np.sin(np.pi*np.clip(B2*.85+.1,0,1))); z_=zl+zf+arco(514-514+s_*cx_+A_*an2/2)-bom+.0012*ss(.75,1,B2)+rg.normal()*.00012
            c=(.72-.10*(1-ss(0,.30,B2))-.05*ss(.8,1,np.abs(A_)))*(1-.58*ss(18,66,cx_)); p_=np.stack([(CX-xx)*S,EY+(CYP-y_)*S,z_],-1); pieza(p_+[0,0,max(0,(atras(p_,.0035)-p_)[...,2].max())],0,'die',c.ravel(),hueso)
    xs=np.linspace(-78,78,29 if U_ else 15); v=np.linspace(0,1,7 if U_ else 4); A_,B2=np.meshgrid(xs,v); on=1.6*np.cos(A_*2*np.pi/(17.5 if arriba else 13)); y_=y0+(1 if arriba else -1)*(-26+30*B2+on*ss(.6,1,B2)); z_=zl+zf+arco(A_)+.0010-.0022*np.sin(np.pi*np.clip(B2,0,1)*.9); pieza(atras(np.stack([(CX-514-A_)*S,EY+(CYP-y_)*S,z_],-1),.0050),0,'enc',(.62*(1-.55*ss(20,72,np.abs(A_)))).ravel(),hueso)
fila([18,15,15.5,14.5,14.5],650,[34,31,31.5,27,24],.0072,'cabeza',1,1.0)
fila([11.5,12.5,14,14,14],714,[27,27,27,24,22],.0100,'mandibula',0,.8)
# saco oscuro: mitad de arriba quieta, la de abajo baja con la mandíbula
nu,nv_=(25,17) if U_ else (15,11); a_=np.linspace(-np.pi/2,np.pi/2,nu); b_=np.linspace(-np.pi/2,np.pi/2,nv_); A_,B2=np.meshgrid(a_,b_); p=np.stack([-.0455*np.sin(A_)*np.cos(B2)**.5,EY+(CYP-676)*S+.0200*np.sin(B2),zl+.0125+.0035*(np.sin(A_))**2+.066*np.cos(A_)*np.cos(B2)],-1); p=atras(p,.0060); wm=ss(.25,-.25,np.sin(B2)); Wm=np.zeros(A_.shape+(18,)); Wm[...,ib['mandibula']]=wm; Wm[...,ib['cabeza']]=1-wm; pieza(p,0,'osc',(.52-.42*ss(.10,.90,np.cos(A_)*np.cos(B2))).ravel(),Wm,hacia=(np.array([0,EY+(CYP-676)*S,zl+.03])-p).reshape(-1,3))
# lengua
nu,nv_=(13,15) if U_ else (9,9); A_,V=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv_)); an=.0225*np.sqrt(np.clip(1-(1-np.clip(V*1.02,0,1))**2.6,0,1)); an=an*(1-.10*V); sur=.0016*np.exp(-(A_/.16)**2); ylen=EY+(CYP-700)*S+.0015+.0075*np.sin(np.pi*np.clip(V*.9+.05,0,1))-.0050*np.abs(A_)**2.4-sur; p=np.stack([A_*an,ylen,zl+.0150+.046*V],-1); pv=1-V; pieza(p,0,'len',(.58-.22*V).ravel(),'mandibula',hacia=np.array([0,1,-.5]),mor={'to':np.stack([0*V,-.0035*pv**1.5-.010*pv**4,-.0300*pv**1.2],-1).reshape(-1,3),'op':np.zeros((V.size,3))})
# fondo del ojo: tapa lo que queda entre el globo y los párpados en las puntas
for sg in(1,-1):
    A_,V=np.meshgrid(np.linspace(0,2*np.pi,17),np.linspace(.55,1,3)); pieza(np.stack([sg*E[0]+R*1.28*V*np.cos(A_),E[1]+R*.80*V*np.sin(A_),E[2]-R*.16+.006*(1-V)],-1),0,'len',(.62*np.ones(A_.size)),'cabeza')
# ================= forro del casco, correa y aro del cuello: los de la cara anterior
g4=G('/home/claude/ski-beta/models/tomas_v4'+('' if U_ else 'l')+'.wasm'); m4=g4.malla('cara4'); i4,_=comp(m4['POSITION'],m4['T']); tx=np.asarray(g4.img(0).convert('RGB')).astype(float)/255; lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4); aro=None
for k in np.unique(i4):
    q=i4==k; 
    if q.sum()<12: continue
    u,v=m4['TEXCOORD_0'][q].mean(0); c=m4['COLOR_0'][q].mean(0); fo=abs(u-.875)<.02 and abs(v-.80)<.012 and c[2]>.9 and c[0]<.7; he=abs(u-.875)<.02 and abs(v-.815)<.02 and c.min()>.9 and m4['POSITION'][q][:,1].max()<.13; co=abs(u-.666)<.05 and abs(v-.878)<.05; ar_=.918<u<.988 and .762<v<.868
    if not(fo or he or co or ar_): continue
    re=-np.ones(len(q),int); re[q]=np.arange(q.sum()); t4=re[m4['T'][q[m4['T'][:,0]]]]; uu=m4['TEXCOORD_0'][q]; cc=lin(tx[(uu[:,1]*tx.shape[0]).astype(int).clip(0,tx.shape[0]-1),(uu[:,0]*tx.shape[1]).astype(int).clip(0,tx.shape[1]-1)])*m4['COLOR_0'][q][:,:3]; p4,n4=m4['POSITION'][q],m4['NORMAL'][q]; print('pieza vieja',k,q.sum(),'forro' if fo else 'hebilla' if he else 'correa' if co else 'aro',cc.mean(0).round(3))
    if ar_: aro=(p4,n4,np.tile(PAT['bla'],(len(p4),1)),cc,t4); continue
    ww=np.zeros((len(p4),18)); J4,W4=m4['JOINTS_0'][q].astype(int),m4['WEIGHTS_0'][q]; n4n=[g4.j['nodes'][i]['name'][2:] for i in g4.j['skins'][0]['joints']]
    for c_ in range(4): np.add.at(ww,(np.arange(len(p4)),np.array([ib[x] for x in n4n])[J4[:,c_]]),W4[:,c_])
    if not fo: ww[:]=0; ww[:,ib['cabeza']]=.55; ww[:,ib['mandibula']]=.45
    ex['P'].append(p4); ex['N'].append(n4); ex['UV'].append(np.tile(PAT['bla'],(len(p4),1))); ex['C'].append(cc.clip(0,.7)); ex['T'].append(t4+oe); ex['W'].append(ww); ex['M'].append({}); oe+=len(p4)
# ================= todo junto
WA=np.stack([W[k] for k in nom],1); uso=np.unique(T); re=-np.ones(n0,int); re[uso]=np.arange(len(uso)); cat=lambda a,k:np.r_[a[uso],np.concatenate(ex[k])]; Pt,Nt,UVt,Ct,Wt=cat(P,'P'),cat(N,'N'),cat(UV,'UV'),cat(C,'C'),cat(WA,'W'); Tt=np.r_[re[T],np.concatenate(ex['T'])+len(uso)]; Mt={}
for k in ['op','sm','sad','pk','gr','sk','bd','bw','blR','blL','sq','wi','to']: Mt[k]=np.r_[MF[k][uso],np.concatenate([e.get(k,np.zeros((len(p),3))) for e,p in zip(ex['M'],ex['P'])])]
def cuatro(Wt): idx=np.argsort(-Wt,1)[:,:4]; v=np.take_along_axis(Wt,idx,1); v=v/v.sum(1,keepdims=True); idx[v<.004]=0; v[v<.004]=0; v/=v.sum(1,keepdims=True); v8=np.floor(v*255+.5); v8[:,0]+=255-v8.sum(1); return idx,v8
if not U_:   # malla de Baja: mismos puntos, menos caras
    np.concatenate([Tt.astype('<u4').ravel()]).tofile('s_T.bin'); Pt.astype('<f4').tofile('s_P.bin'); dt=np.zeros(len(Pt),'u1'); nc=len(uso); det=(fr[uso]>.5)&((g((390,452),(85,60),4)+g((634,447),(85,60),4)+g((514,677),(150,48),4))[uso]>.35); np.concatenate([det.astype('u1'),np.ones(len(Pt)-nc,'u1')]).tofile('s_K.bin'); subprocess.run(['node','simpl.mjs',str(len(re[T])),'.42'],check=True); Tt=np.fromfile('s_O.bin','<u4').astype(int).reshape(-1,3); us=np.unique(Tt); r2=-np.ones(len(Pt),int); r2[us]=np.arange(len(us)); Tt=r2[Tt]; Pt,Nt,UVt,Ct,Wt=[a[us] for a in(Pt,Nt,UVt,Ct,Wt)]; Mt={k:v[us] for k,v in Mt.items()}
skin=cuatro(Wt)
HW=np.zeros((len(z['HP']),18)); hk=np.clip(z['HS'],0,1)**1.5; HW[:,ib['fleco']]=hk*(z['HG']==0); HW[:,ib['nuca']]=hk*(z['HG']==1)*(z['HP'][:,2]>-.02); HW[:,0]=1-HW.sum(1); hs=cuatro(HW)
def esfera(a,b):
    th=np.linspace(0,np.pi*.72,a); ph=np.linspace(0,2*np.pi,b); A,F_=np.meshgrid(ph,th); p=np.stack([np.sin(F_)*np.cos(A),np.sin(F_)*np.sin(A),-np.cos(F_)],-1).reshape(-1,3); i=(np.arange(a-1)[:,None]*b+np.arange(b-1)[None]).ravel(); t=np.r_[np.c_[i,i+b,i+1],np.c_[i+1,i+b,i+b+1]]; fn=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]); m=(fn*p[t].mean(1)).sum(1)<0; t[m]=t[m][:,::-1]; return p*R,p,t
op_,on_,ot=esfera(18,33) if U_ else esfera(12,21); c4=g4.malla('casco4')
web=lambda f,s,q,mode='RGB':(lambda b:(Image.open(f).convert(mode).resize((s,s),Image.LANCZOS).save(b,'WEBP',quality=q,method=6,exact=True),b.getvalue())[1])(io.BytesIO())
ru=np.asarray(Image.open('rug5.png')); Image.fromarray(np.stack([ru*0,ru,ru*0],-1)).save('mr5.png')
im=[web('atlas5.png',2048 if U_ else 1024,90),web('pelo.png',1024 if U_ else 512,88,'RGBA'),web('normal2.png',2048 if U_ else 1024,86)]+([web('mr5.png',1024,80)] if U_ else [])
# el casco lleva su textura aparte de siempre (la pone el juego)
ms=[malla(Pt,Nt,UVt,Ct,Tt,skin,Mt),malla(c4['POSITION'],c4['NORMAL'],c4['TEXCOORD_0'],c4['COLOR_0'][:,:3],c4['T']),malla(op_,on_,op_[:,:2]/R*.5+.5,np.ones((len(op_),3)),ot),malla(z['HP'],z['HN'],z['HU'],np.clip(z['HC'],0,1),z['HT'],hs)]; ms[3]['primitives'][0]['material']=1
nodes=[dict(name='cara4',mesh=0,skin=0),dict(name='casco4',mesh=1),dict(name='ojo4',mesh=2),dict(name='pelo4',mesh=3,skin=0)]
if aro: ms.append(malla(*aro[:4],aro[4])); nodes.append(dict(name='aro4',mesh=4))
b0=len(nodes); id_={k:b0+i for i,k in enumerate(nom)}
for k in nom: nodes.append(dict(name='c_'+k,translation=[float(x) for x in (B[k]-(B[par[k]] if par[k] else 0))]))
for k in nom:
    if par[k]: nodes[id_[par[k]]].setdefault('children',[]).append(id_[k])
ib_=np.stack([np.block([[np.eye(3),-B[k][:,None]],[np.zeros((1,3)),1]]).T.ravel() for k in nom]).astype('<f4')
exr=dict(ang=[AJ,round(float(-AU),4),AO],ceja=.0085,ojo=[float(x) for x in E],er=R,v5=1,iris=[.062,.072,.026],labio=[float((CYP-677)*S),.052])
J=dict(asset=dict(version='2.0',generator='ski-beta tomas-caras'),scene=0,scenes=[dict(nodes=list(range(b0))+[id_['cabeza']],extras=exr)],nodes=nodes,meshes=ms,skins=[dict(joints=[id_[k] for k in nom],inverseBindMatrices=acc(ib_,'MAT4',5126,tg=None))])
im=[dict(mimeType='image/webp',bufferView=view(b)) for b in im]; mt=dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=1 if U_ else .6),normalTexture=dict(index=2),name='cara4')
if U_: mt['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(index=3)
J.update(images=im,textures=[dict(source=i,sampler=0) for i in range(len(im))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],materials=[mt,dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=1),metallicFactor=0,roughnessFactor=.5),alphaMode='MASK',alphaCutoff=.24,doubleSided=True,name='pelo4')],accessors=ac,bufferViews=bv,extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'])
while len(BIN)%4: BIN.append(0)
J['buffers']=[dict(byteLength=len(BIN))]; js=json.dumps(J,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(BIN))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(BIN),0x004E4942)+bytes(BIN)); print(OUT,(28+len(js)+len(BIN))//1024,'KB puntos',len(Pt),'caras',len(Tt),'pelo',len(z['HT']))
