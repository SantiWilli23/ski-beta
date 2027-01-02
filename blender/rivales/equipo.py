"""esquís y bastón de un rival (unidades del juego). python equipo.py <id> <lv>"""
import sys,json,numpy as np
ID,LV=sys.argv[1:3]; O=f'sal/{ID}_{LV}'; M=json.load(open(O+'/meta.json')); U=LV=='u'; A=[np.array(c) for c in M['esq']]; srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); TI={k:i for i,k in enumerate(M['tipos'])}
def sale(nom,P,C,t,T,w=None):
    P=np.asarray(P,float); _,w=np.unique(np.c_[np.round(P,5),t],axis=0,return_inverse=True); w=w.ravel(); f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); N=np.zeros((len(P),3)); [np.add.at(N,T[:,k],f) for k in range(3)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    for k,a in dict(POSITION=P,NORMAL=N,COLOR_0=np.c_[np.clip(srgb(C),0,1)*255,t],_AORI=P).items(): np.asarray(a,'<f4').tofile(f'{O}/{nom}_{k}.bin')
    np.asarray(T,'<u4').tofile(f'{O}/{nom}_T.bin'); print(ID,LV,nom,len(T),P.min(0).round(2),P.max(0).round(2))
PP,CC,TT,FF=[],[],[],[]; nv=0
def pon(P,C,t,T):
    global nv
    PP.append(P); CC.append(np.broadcast_to(C,(len(P),3))); TT.append(np.full(len(P),t)); FF.append(np.asarray(T)+nv); nv+=len(P)
def caja(x0,x1,y0,y1,z0,z1,c,t,ch=.004,ry=0.):   # caja con bordes matados
    a=np.array([(x0+ch,y1),(x1-ch,y1),(x1,y1-ch),(x1,y0),(x0,y0),(x0,y1-ch)]); n=len(a); V=[]; T=[]
    zz=[(z0,-ch),(z0+ch,0),(z1-ch,0),(z1,-ch)]; cx,cy=(x0+x1)/2,y0
    R=[np.c_[cx+(a[:,0]-cx)*(1+d/(x1-x0)*2),np.where(a[:,1]>y0+1e-6,a[:,1]+d,a[:,1]),np.full(n,z)] for z,d in zz]
    for i in range(3):
        for k in range(n): k2=(k+1)%n; p=np.array([R[i][k],R[i][k2],R[i+1][k2],R[i+1][k]]); b=len(V)*4; V.append(p); T+=[(b,b+2,b+1),(b,b+3,b+2)]
    for r,s in((R[0],0),(R[3],1)):
        b=len(V)*4; V.append(r[[0,1,2,3]]); T+=[(b,b+1,b+2),(b,b+2,b+3)] if s==0 else [(b,b+2,b+1),(b,b+3,b+2)]; b=len(V)*4; V.append(r[[0,3,4,5]]); T+=[(b,b+1,b+2),(b,b+2,b+3)] if s==0 else [(b,b+2,b+1),(b,b+3,b+2)]
    P=np.concatenate(V); T=np.array(T); c0=P.mean(0); n_=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); s=(n_*(P[T].mean(1)-c0)).sum(1)<0; T[s]=T[s][:,::-1]; pon(P,c,t,T)
# ---- esquí: y=0 es la nieve; z negativo = punta. Centro de la bota en z=0 (la pieza se corre en el juego)
L,W0=M['el'],M['ea']; nz=90 if U else 40; twin=ID=='d'; gs_=ID=='a'
s=np.r_[np.linspace(0,.10,nz//5,endpoint=False),np.linspace(.10,.92,nz*3//5,endpoint=False),np.linspace(.92,1,nz//5)]; z=-L*.53+s*L   # 0 = punta
anc=W0/2*(1+(.42 if gs_ else .36)*(ss(.5,.12,s))+.26*ss(.55,.95,s)); pt=np.sqrt(np.clip(1-((.085-s)/.085).clip(0)**2,0,1)); co=np.sqrt(np.clip(1-((s-.965)/.035).clip(0)**2*(1 if twin else .55),0,1)); anc*=np.clip(pt,.04,1)*np.clip(co,.10,1)
alza=(.105 if twin else .085)*ss(.15,0,s)**1.25*((.15-s)/.15).clip(0)**.6+(.075*ss(.89,1,s)*((s-.89)/.11).clip(0)**.6 if twin else .010*ss(.95,1,s)); esp=.007+.011*np.exp(-((s-.55)/.24)**2)
F=[(-1,0,0),(-1,.0022,1),(-.97,.45,1),(-.86,1,1),(-.45,1,1),(0,1,1),(.45,1,1),(.86,1,1),(.97,.45,1),(1,.0022,1),(1,0,0)]   # sección: canto, pared, cara de arriba
def col(u,s):
    a,b,c=A; x=np.asarray(u); C=np.tile(a,(len(x),1)); e=.004; k=lambda q:np.clip(q,0,1)[:,None]
    mz=lambda C,d,q:C*(1-k(q))+d*k(q)
    if ID=='a': C=mz(C,b,(s<.30)&(s>.10)); C=mz(C,c,((s+.06*x)>.30)&((s+.06*x)<.325)); C=mz(C,b,(s>.86)&(s<.90))
    if ID=='b': C=mz(C,b,(np.sin((s*3.1+x*.12)*6.28)>.35)*1.); C=mz(C,c,(np.abs(s-.17-.05*x)<.022)|(np.abs(s-.88+.05*x)<.022))
    if ID=='c': C=mz(C,b,(s>.06)&(s<.28)&(np.abs(x)<.6)); C=mz(C,c,(s>.80)&(np.abs(x)<.35)&(s<.94)); C=mz(C,b,(s>.66)&(s<.69))
    if ID=='d': C=mz(C,b,((s*7+x*.35)%1>.62)*1.); C=mz(C,c,(np.abs(x)<.10)&(s>.12)&(s<.86))
    return C
P,C,T,t=[],[],[],[]; m=len(F)
# canto de acero, pared negra y cara: filas duplicadas para bordes firmes
SEC=[([(-1,0),(-1,.0026)],'Metal',.5),([(-1,.0026),(-.95,.8)],'Ski','pared'),([(-.95,.8),(-.84,1),(-.5,1),(0,1),(.5,1),(.84,1),(.95,.8)],'Ski','arriba'),([(.95,.8),(1,.0026)],'Ski','pared'),([(1,.0026),(1,0)],'Metal',.5),([(1,0),(0,0),(-1,0)],'Ski','base')]
for sec,tp,cc in SEC:
    k=len(sec); V=np.array([[(u*anc[i],alza[i]+(h if h<.01 else h*esp[i]),z[i]) for u,h in sec] for i in range(len(s))]).reshape(-1,3); uu=np.tile([u for u,_ in sec],len(s)); sv=np.repeat(s,k); Cc=col(uu,sv) if cc=='arriba' else np.tile({'pared':[.02,.02,.022],'base':A[1]*.35+.01}.get(cc,[.42]*3) if isinstance(cc,str) else [.42]*3,(len(V),1)); i,q=np.meshgrid(np.arange(len(s)-1),np.arange(k-1),indexing='ij'); i,q=i.ravel(),q.ravel(); pon(V,Cc,TI[tp],np.r_[np.c_[i*k+q,(i+1)*k+q,i*k+q+1],np.c_[i*k+q+1,(i+1)*k+q,(i+1)*k+q+1]])
# fijación: placa, puntera, talonera, freno
y0=.016; K=np.array([.018,.019,.022]); G=np.array([.05,.052,.056]); ac=A[2] if ID!='c' else A[1]; w=W0*.40
caja(-w,w,y0-.004,y0+.010,-.235,.175,K,TI['Ski']); caja(-w*1.05,w*1.05,y0+.010,y0+.030,-.262,-.172,G,TI['Ski']); caja(-w*.9,w*.9,y0+.030,y0+.052,-.258,-.205,ac,TI['Ski'],.010); caja(-w*.35,w*.35,y0+.052,y0+.060,-.250,-.215,K*2,TI['Metal'])
caja(-w*.95,w*.95,y0+.010,y0+.040,.098,.172,G,TI['Ski'],.006); caja(-w*.72,w*.72,y0+.040,y0+.098,.112,.158,ac,TI['Ski'],.012); caja(-w*.42,w*.42,y0+.060,y0+.072,.158,.205,K*2,TI['Ski'],.004)
for sx in(-1,1): caja(sx*(W0*.5+.004)-.0035,sx*(W0*.5+.004)+.0035,y0+.004,y0+.013,-.02,.16,[.35]*3,TI['Metal'],.001); caja(sx*(W0*.5+.006)-.007,sx*(W0*.5+.006)+.007,y0+.002,y0+.014,.15,.19,K,TI['Ski'],.002)
sale('ski',np.concatenate(PP),np.concatenate(CC),np.concatenate(TT),np.concatenate(FF))
# ---- bastón: origen en el puño, punta hacia abajo
PP,CC,TT,FF=[],[],[],[]; nv=0; LB=1.00*M['S']/1.392+.10; cb=np.array(M['baston']); sg=14 if U else 8
def gira(pr,c,t):
    th=np.linspace(0,2*np.pi,sg+1); k=len(th); pr=np.array(pr,float); V=np.array([[(r*np.cos(a),y,r*np.sin(a)) for a in th] for r,y in pr]).reshape(-1,3); i,q=np.meshgrid(np.arange(len(pr)-1),np.arange(k-1),indexing='ij'); i,q=i.ravel(),q.ravel(); C=np.tile(c,(len(V),1)) if np.ndim(c)==1 else np.repeat(c,k,0); pon(V,C,t,np.r_[np.c_[i*k+q,i*k+q+1,(i+1)*k+q],np.c_[i*k+q+1,(i+1)*k+q+1,(i+1)*k+q]])
N_=np.array([.014,.014,.016]); gira([(0,.088),(.014,.087),(.0195,.080),(.0195,.072),(.0155,.064),(.0165,.040),(.0145,.026),(.0165,.010),(.0145,-.008),(.0165,-.024),(.0150,-.052),(.0125,-.062),(.0092,-.066)],N_,TI['Strap'])
ys=np.r_[-.06,-.155,-.156,-.165,-.166,-.30,-.301,-.42,-.421,-.445,-.446,-LB+.10]; c=np.array([cb,cb,A[2],A[2],cb,cb,A[0],A[0],cb*.9,cb*.9,cb,cb]); gira([(np.interp(-y,[0,LB],[.0092,.0062]),y) for y in ys],c,TI['Pole'])
yb=-LB+.085; gira([(.0078,yb+.030),(.0085,yb+.006),(.018,yb+.003),(.040,yb-.004),(.0415,yb-.007),(.038,yb-.008),(.015,yb-.004),(.0072,yb-.010),(.0066,-LB+.03)],N_*1.5,TI['Ski']); gira([(.0066,-LB+.032),(.0052,-LB+.008),(.0015,-LB)],np.array([.45]*3),TI['Metal'])
# correa: cinta en lazo hacia la muñeca
n=16; a=np.linspace(0,2*np.pi,n); c0=np.c_[.006*np.sin(a),.030+.045*np.cos(a),.030-.030*np.cos(a)*0+.030*np.sin(a)]; V=np.concatenate([c0+[-.006,0,0],c0+[.006,0,0]]); i=np.arange(n-1); pon(V,N_*1.2,TI['Strap'],np.r_[np.c_[i,i+1,i+n],np.c_[i+1,i+n+1,i+n]]); pon(V.copy(),N_*1.2,TI['Strap'],np.r_[np.c_[i,i+n,i+1],np.c_[i+1,i+n,i+n+1]])
sale('pole',np.concatenate(PP),np.concatenate(CC),np.concatenate(TT),np.concatenate(FF)); M['LB']=float(LB); json.dump(M,open(O+'/meta.json','w'))
