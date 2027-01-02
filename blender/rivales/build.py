"""Rivales de carrera con el cuerpo del Clásico. python build.py u|l a|b|c|d  -> sal/<id>_<lv>/ (binarios y textura) para enc2.cjs
a Martina, b Isidora, c Pancho, d Benja. Coordenadas: reposo del Clásico (y arriba, espalda +z, x+ = su derecha en pantalla desde atrás)"""
import sys,os,json,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from com import comp; from ras import raster,dilata; from gl import G
LV,ID=sys.argv[1:3]; U=LV=='u'; SRC='in/'+('u' if U else 'b'); O=f'sal/{ID}_{LV}'; os.makedirs(O,exist_ok=True); rg=np.random.default_rng(ord(ID)*7)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda x,c,s:np.exp(-((x-c)/s)**2)
lin=lambda c:np.where(np.asarray(c,float)<=.04045,np.asarray(c,float)/12.92,((np.asarray(c,float)+.055)/1.055)**2.4); srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
H=lambda h:lin(np.array([h>>16&255,h>>8&255,h&255])/255)
# ---------------------------------------------------------------- cada rival
R=dict(
 a=dict(n='12',cara=5,esc=.90,hom=.89,cin=.86,cad=1.04,pecho=.96,panza=0,brazo=.86,pierna=.90,largo=0,holgura=0,capu=0,ch=H(0xC4141F),c2=H(0xF1EFEA),c3=H(0x17181C),pa=H(0x15161B),pl=H(0xF1EFEA),casco=H(0xC4141F),cas2=H(0xF4F2EE),guante=H(0x1B1C21),bota=H(0xB3131C),lente=H(0xC8452A),pelo=H(0x5E3722),esq=(H(0xC4141F),H(0xF4F2EE),H(0x17181C)),el=1.86,ea=.066,baston=H(0xD9D9DB)),
 b=dict(n='8',cara=6,esc=.875,hom=.90,cin=.93,cad=1.07,pecho=1.03,panza=.002,brazo=.98,pierna=.95,largo=.125,holgura=.010,capu=2,ch=H(0x0E9AA0),c2=H(0xEFE3CF),c3=H(0xE8604C),pa=H(0xB9A586),pl=H(0x8E7B5F),casco=H(0xEDE6DA),cas2=H(0xE8604C),guante=H(0xE8DCC6),bota=H(0xE9E6E0),lente=H(0x38B0B0),pelo=H(0xB98545),esq=(H(0x0E9AA0),H(0xEFE3CF),H(0xE8604C)),el=1.64,ea=.072,baston=H(0xEFE3CF)),
 c=dict(n='45',cara=7,esc=.935,hom=1.09,cin=1.20,cad=1.10,pecho=1.13,panza=.030,brazo=1.16,pierna=1.13,largo=.03,holgura=.004,capu=0,ch=H(0xE8AE10),c2=H(0x1E2024),c3=H(0x8B8F96),pa=H(0x3A3E45),pl=H(0xE8AE10),casco=H(0x202226),cas2=H(0xE8AE10),guante=H(0x6B4A2B),bota=H(0x4A4D52),lente=H(0xC88A20),pelo=H(0x7A3E1E),esq=(H(0x202226),H(0xE8AE10),H(0x8B8F96)),el=1.80,ea=.088,baston=H(0x2A2C30)),
 d=dict(n='23',cara=8,esc=.93,hom=.95,cin=.98,cad=.95,pecho=.96,panza=0,brazo=1.06,pierna=1.10,largo=.085,holgura=.013,capu=1,ch=H(0x8CC21E),c2=H(0x22242A),c3=H(0xF0F0EC),pa=H(0x5B4330),pl=H(0x3E2D20),casco=H(0x8CC21E),cas2=H(0x22242A),guante=H(0x22242A),bota=H(0x2A2C31),lente=H(0x7AC040),pelo=H(0x1A1412),esq=(H(0x22242A),H(0x8CC21E),H(0xF0F0EC)),el=1.72,ea=.084,baston=H(0x8CC21E)))[ID]
S=1.392*R['esc']
# ---------------------------------------------------------------- tipos (índice que lee el shader: materia, brillo, rugosidad, metal)
TY=['Shirt','Pants','PantSeam','Collar','Gloves','GloveSeam','Boots','BootSole','BootStrap','Helmet','Metal','GoggleFrame','GoggleLens','Strap','Zipper','Skin','Hair','Pack','Ski','Pole','Fur']; ti={k:i for i,k in enumerate(TY)}; ti.update(JacketSeam=0,PantCuff=1,HelmetRidge=9,Vent=13)
j=json.load(open(SRC+'/gltf.json')); BN=[j['nodes'][i]['name'] for i in j['skins'][0]['joints']]; TXI={6:'ch',3:'cu',1:'eq'}
A=dict(P=[],N=[],UV=[],C=[],A0=[],W=[],T=[]); nv=0; B17=17
def mete(P,N,UV,C,A0,W,T,tipo):
    global nv
    n=len(P); C=np.broadcast_to(C,(n,3)); A['P'].append(np.asarray(P,float)); A['N'].append(np.asarray(N,float)); A['UV'].append(UV); A['C'].append(np.c_[np.clip(srgb(C),0,1)*255,np.full(n,tipo)]); A['A0'].append(A0); A['W'].append(W); A['T'].append(np.asarray(T)+nv); nv+=n
# atlas: chaqueta 2048 a la izquierda; cara 1024 arriba a la derecha; abajo una pieza de sombras propias (equipo y pantalón 512) y muestras
AW,AH=3072,2048
def uvq(uv,q): x,y,w=dict(ch=(0,0,2048),ca=(2048,0,1024),eq=(2048,1024,512),cu=(2560,1024,512))[q]; return np.c_[(x+uv[:,0]*w)/AW,(y+uv[:,1]*w)/AH]
BLANCO=np.array([(2048+900)/AW,(1024+900)/AH]); PELO0=(2048,1536,512)   # muestra blanca y franja de pelo
# ---------------------------------------------------------------- huesos
J={'pv':(0,.819,0),'cin':(0,.924,-.019),'pec':(0,1.076,-.049),'cue':(0,1.188,-.081),'cab':(0,1.240,-.097)}
for s,x in (('R',1),('L',-1)): J.update({'cl'+s:(.027*x,1.126,-.063),'sh'+s:(.166*x,1.141,-.063),'el'+s:(.252*x,.971,-.019),'mu'+s:(.204*x,.860,-.223),'hp'+s:(.09*x,.796,0),'kn'+s:(.114*x,.503,-.184),'ft'+s:(.119*x,.140,-.029)})
NB=['pv','cin','pec','cue','cab']+[k+s for s in 'RL' for k in ('cl','sh','el','mu','hp','kn','ft')]+['tr1','tr2','tr3']; bi={k:i for i,k in enumerate(NB)}
def pesos(P0,W17):
    W=np.zeros((len(P0),len(NB))); y=P0[:,1]; w=lambda n:W17[:,BN.index(n)]
    W[:,bi['pv']]=w('Root')+w('Pelvis'); W[:,bi['cin']]=w('Spine'); ch=w('Chest'); hd=w('Head'); ax=np.abs(P0[:,0])
    k=ss(.055,.14,ax)*ss(1.04,1.11,y)*.65; 
    for s,sg in (('R',1),('L',-1)): W[:,bi['cl'+s]]=ch*k*(P0[:,0]*sg>0)
    ch=ch*(1-k); c=ss(1.13,1.20,y)*(1-ss(.07,.13,ax)); W[:,bi['cue']]+=ch*c*.8; W[:,bi['pec']]+=ch*(1-c*.8); c=1-ss(1.215,1.29,y); W[:,bi['cue']]+=hd*c; W[:,bi['cab']]+=hd*(1-c)
    for s,L in (('R','L'),('L','R')):
        for a,b in (('sh','UpperArm'),('el','Forearm'),('mu','Hand'),('hp','Thigh'),('kn','Shin'),('ft','Foot')): W[:,bi[a+s]]+=w(b+L)
    return W/np.maximum(W.sum(1,keepdims=True),1e-9)
# ---------------------------------------------------------------- forma del cuerpo
def eje(P,a,b):   # punto más cercano en el hueso a-b
    a,b=np.array(J[a]),np.array(J[b]); t=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),-.15,1.15); return a+t[:,None]*(b-a)
hx=lambda x,y:x*(R['hom']-1)*ss(.92,1.08,y)
def forma(P,W,ropa=None):
    Q=P.copy(); x,y,z=P.T; w=lambda *k:sum(W[:,bi[q]] for q in k)[:,None]; br=w('shR','shL','elR','elL','muR','muL'); pi=w('hpR','hpL','knR','knL','ftR','ftL'); man=w('muR','muL'); pie=w('ftR','ftL')
    for s in 'RL':
        for a,b,f,m in (('sh','el',R['brazo'],0),('el','mu',R['brazo'],man),('hp','kn',R['pierna'],0),('kn','ft',R['pierna'],0)):
            c=eje(P,a+s,b+s); k=W[:,[bi[a+s]]]; Q+=(P-c)*(f-1)*k
    fa=(1-br)[:,0]*(1-.85*pi[:,0]); tor=fa*ss(.74,.84,y)*(1-ss(1.15,1.2,y)); cz=-.03
    cint=gs(y,.955,.075); cade=gs(y,.825,.07); pech=gs(y,1.075,.07)
    Q[:,0]+=x*tor*((R['cin']-1)*cint+(R['cad']-1)*cade); Q[:,2]+=(z-cz)*tor*((R['cin']-1)*cint+(R['cad']-1)*cade*.8+(R['pecho']-1)*pech)
    Q[:,2]-=R['panza']*tor*gs(y,.935,.085)*ss(.0,-.10,z)*(1-ss(.05,.17,np.abs(x))*.6); Q[:,2]+=(z-cz)*pi[:,0]*0
    # cadera también en el muslo
    Q[:,0]+=x*pi[:,0]*(R['cad']-1)*ss(.60,.80,y)
    # hombros: corre el brazo entero
    sx=np.sign(x); corr=.166*(R['hom']-1); Q[:,0]+=sx*corr*br[:,0]+hx(x,y)*(1-br[:,0])*(1-ss(1.19,1.25,y))*(1-pi[:,0])
    if ropa is not None and R['largo']>0:   # bajo de la chaqueta más largo
        k=ss(.955,.80,y)*(1-br[:,0]); k[:]=np.where((np.abs(x)>.215)&(y<.98),0,k); Q[:,1]-=R['largo']*k; Q[:,0]+=Q[:,0]*.10*k*(R['largo']/.12); Q[:,2]+=(Q[:,2]-cz)*.10*k*(R['largo']/.12); return Q,k
    return Q,np.zeros(len(P))
# ---------------------------------------------------------------- piezas del clásico
SALTA={'Skin','Eye','Iris','SkiOrange'}; ropa={'Shirt','JacketSeam','Collar','Zipper'}; PZ={}
for m in j['meshes']:
    nm=m['name'][3:]; 
    if nm in SALTA: continue
    f=lambda k,n,t='<f4':np.fromfile(f'{SRC}/{m["name"]}_{k}.bin',t).reshape(-1,n).astype(float if t=='<f4' else int)
    P,N,UV,T=f('POSITION',3),f('NORMAL',3),f('TEXCOORD_0',2),f('T',3,'<u4'); W=np.zeros((len(P),17)); Jt,Wt=f('JOINTS_0',4).astype(int),f('WEIGHTS_0',4)
    for i in range(4): np.add.at(W,(np.arange(len(P)),Jt[:,i]),Wt[:,i])
    if os.path.exists(f'{SRC}/{m["name"]}__SALE.bin'):   # antiparras puestas: bajan desde el casco a los ojos
        sa=f('_SALE',1)[:,0]; h=P[:,[0,2]]-np.array([0,-.115]); h/=np.linalg.norm(h,axis=1,keepdims=True); P[:,[0,2]]-=h*np.maximum(sa,0)[:,None]; P+=np.array([0,-.098,.004])*(1-ss(-.15,-.02,P[:,2]))[:,None]
    PZ[nm]=dict(P=P,N=N,UV=UV,T=T,W=pesos(P,W))
# la correa queda entre el marco bajado y la nuca
VP=PZ['Pants']['P']
# ---------------------------------------------------------------- pintura de la chaqueta (en el atlas, por posición)
FN=ImageFont.truetype([x for x in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(x)][0],400)
def numero(t):
    im=Image.new('L',(1000,520)); d=ImageDraw.Draw(im); b=d.textbbox((0,0),t,font=FN); d.text((500-(b[0]+b[2])/2,260-(b[1]+b[3])/2),t,font=FN,fill=255); return np.asarray(im).astype(float)/255
NUM=numero(R['n'])
def muestra(im,u,v): h,w=im.shape; i=np.clip((v*h).astype(int),0,h-1); k=np.clip((u*w).astype(int),0,w-1); return im[i,k]*((u>0)&(u<1)&(v>0)&(v<1))
mz=lambda c,d,k:c*(1-np.clip(k,0,1)[:,None])+np.asarray(d)*np.clip(k,0,1)[:,None]
def chaq(P,br,esCollar,an):   # P reposo; br peso de brazo; an = ángulo alrededor del brazo; devuelve color lineal
    x,y,z=P.T; ax=np.abs(x); br=br*(ax>.135); c=np.tile(R['ch'],(len(P),1)); e=.0012; ban=lambda v,a,b:ss(a-e,a+e,v)*(1-ss(b-e,b+e,v)); la=np.sqrt((ax-.166)**2+(y-1.141)**2+(z+.063)**2)*(br>.5); atr=ss(-.02,.0,z)
    if ID=='a':
        v=y-.55*ax; c=mz(c,R['c3'],ss(1.045-e,1.045+e,v)*(br<.5)); c=mz(c,R['c2'],ban(v,1.018,1.045)*(br<.5)); c=mz(c,R['c3'],ban(v,1.010,1.0135)*(br<.5))
        c=mz(c,R['c3'],(br>.5)*(1-ss(.055-e,.055+e,la))); c=mz(c,R['c2'],(br>.5)*ban(la,.055,.072)); c=mz(c,R['c2'],(br>.5)*ban(z,-.118,-.106)*(y<.95)); c=mz(c,R['c3'],(br<.5)*ss(.118,.121,ax)*(y<1.02)*ss(.0,.0,y)*(1-ss(.95,1.03,y)))
        u,w=(x+.062)/.124,(.988-y)/.066; c=mz(c,R['c2'],muestra(NUM,u,w)*atr*(br<.5)); c=mz(c,R['c2'],muestra(NUM,(-x-.030)/.060,(1.000-y)/.032)*(1-atr)*(br<.5)*(x<0))
    if ID=='b':
        v=y-.10*ax; c=mz(c,R['c2'],ss(1.100-e,1.100+e,v)*(br<.5)); c=mz(c,R['c3'],ban(v,1.090,1.100)*(br<.5)); c=mz(c,R['c2'],(br>.5)*(1-ss(.045-e,.045+e,la))); c=mz(c,R['c3'],(br>.5)*ban(la,.045,.056))
        c=mz(c,R['ch']*.45,(br<.5)*ban(y,.934,.948)); u,w=(x+.050)/.100,(1.072-y)/.052; c=mz(c,R['c2'],muestra(NUM,u,w)*atr*(br<.5))
    if ID=='c':
        c=mz(c,R['c2'],ss(.122-e,.122+e,ax+.10*(y-1.0))*(br<.5)*(y<1.10)); c=mz(c,R['c2'],ss(1.128-e,1.128+e,y-.12*ax)*(br<.5)); c=mz(c,R['c2'],(br>.5)*ban(la,.125,.215)); c=mz(c,R['c3'],(br<.5)*ban(y-.12*ax,1.121,1.128)); c=mz(c,R['c3'],(br>.5)*ban(la,.118,.125))
        c=mz(c,R['c3'],(br<.5)*ban(y,.868,.876)); c=mz(c,R['c2'],(1-ss(.868-e,.868+e,y))*(br<.5)); c=mz(c,R['c2'],muestra(NUM,(-x-.028)/.068,(1.078-y)/.036)*(1-atr)*(br<.5)*(x<0))
    if ID=='d':
        v=y+.38*x; c=mz(c,R['c2'],(1-ss(.975-e,.975+e,v))*(br<.5)); c=mz(c,R['c3'],ban(v,.975,.983)*(br<.5)); sR=x>0; c=mz(c,R['c2'],(br>.5)*sR*ss(.10-e,.10+e,la)); c=mz(c,R['c3'],(br>.5)*sR*ban(la,.094,.10)); c=mz(c,R['c2'],(br>.5)*(~sR)*ban(la,.155,.235))
        u,w=(x+.060)/.120,(1.085-y)/.064; c=mz(c,R['c2'],muestra(NUM,u,w)*atr*(br<.5))
    return c
col=np.ones((AH,AW,3)); DET=np.asarray(Image.open(SRC+'/img6.webp').convert('L').resize((2048,2048))).astype(float)/255; DET=np.clip((DET/.96),0,1.03)**1.35
up,tt,at,of=[],[],[],0
for nm in ('Shirt','JacketSeam','Collar'):
    q=PZ[nm]; w=q['W'][:,[bi[k+s] for s in 'RL' for k in ('sh','el','mu')]].sum(1); up.append(q['UV']); tt.append(q['T']+of); at.append(np.c_[q['P'],w,np.full(len(w),nm=='Collar')]); of+=len(w)
n=2048 if U else 1024; X,M,_=raster(np.concatenate(up),np.concatenate(tt),np.concatenate(at),n); q=X[M]; 
im=np.zeros((n,n,3),np.float32); c=chaq(q[:,:3].astype(float),q[:,3],q[:,4]>.5,None); 
cu=(q[:,4]>.5)&(q[:,1]>1.1); c[cu]=R['c2'] if ID in 'bd' else c[cu]*.0+(R['c3'] if ID=='a' else R['c2']); ba=(q[:,4]>.5)&(q[:,1]<1.1); c[ba]=R['c3'] if ID=='a' else R['ch']*.55 if ID=='b' else R['c2']
im[M]=srgb(c); im=dilata(im,M,5 if U else 3); im=np.asarray(Image.fromarray((im*255).clip(0,255).astype(np.uint8)).resize((2048,2048),Image.BICUBIC)).astype(float)/255; col[:2048,:2048]=srgb(lin(im)*(DET[...,None]))
# cara, equipo y pantalón (solo su sombra)
col[:1024,2048:]=np.asarray(Image.open(f'z8/p{R["cara"]}.png').convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(float)/255
for k,i,x in (('eq',1,2048),('cu',3,2560)): a=np.asarray(Image.open(f'{SRC}/img{i}.webp').convert('L').resize((512,512),Image.LANCZOS)).astype(float)/255; col[1024:1536,x:x+512]=np.clip(a/.97,0,1)[...,None]
# franja de pelo: hebras a lo largo (v), con tonos; se multiplica por el color del vértice
yy,xx=np.mgrid[0:512,0:512]; f=rg.normal(size=512); f=np.convolve(np.r_[f,f[:6]],np.ones(3)/3,'same')[:512]; g=np.interp((np.arange(512)+.0),np.linspace(0,512,40),rg.normal(size=40)); onda=(xx+6*np.sin(yy/90.+rg.uniform(0,6))).astype(int)%512; h=.72+.20*(f/f.std())[onda]+.10*g[onda]; col[1536:2048,2048:2560]=np.clip(h,.18,1.25)[...,None]**.9/1.25
pelouv=lambda u,v:np.c_[(2048+8+np.clip(u,0,1)*496)/AW,(1536+8+np.clip(v,0,1)*496)/AH]
Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).save(O+'/map.png')
# ---------------------------------------------------------------- arma las piezas
LARGO={}
for nm,q in PZ.items():
    P0,N,UV,T,W=q['P'],q['N'],q['UV'],q['T'],q['W']; x,y,z=P0.T; br=W[:,[bi[k+s] for s in 'RL' for k in ('sh','el','mu')]].sum(1); C=np.ones((len(P0),3)); t=ti[nm]; uv=uvq(UV,{'Shirt':'ch','JacketSeam':'ch','Collar':'ch'}.get(nm,'cu' if nm in('Pants','PantSeam','PantCuff','Strap','Zipper') else 'eq'))
    if nm=='GoggleLens': uv=np.tile(BLANCO,(len(P0),1)); C=C*R['lente']
    e=.0015; ban=lambda v,a,b:ss(a-e,a+e,v)*(1-ss(b-e,b+e,v))
    if nm in('Pants','PantCuff'):
        C=C*R['pa']; lado=ss(.72,.9,np.abs(N[:,0]))*(np.sign(N[:,0])==np.sign(x)); 
        if ID=='a': C=mz(C,R['pl'],lado*(y>.34)*gs(z-np.interp(y,[.30,.503,.796],[-.10,-.15,.0]),0,.022)**4)
        if ID=='d': C=mz(C,R['pl'],ss(.60,.61,y+.1*np.sin(z*30))*0+lado*(y<.62)*(y>.44)*(np.abs(z+.06)<.055))
        if ID=='c': C=mz(C,R['c2'],(y<.47))
    if nm=='PantSeam': C=C*(R['pl'] if ID!='b' else R['pl']*.7)
    if nm=='Gloves': C=C*R['guante']
    if nm=='GloveSeam': C=C*R['guante']*.3
    if nm=='Boots': C=C*R['bota']*1.0
    if nm in('BootSole','BootStrap','GoggleFrame'): C=C*(R['cas2'] if nm=='GoggleFrame' and ID in'ab' else H(0x1A1B1E))
    if nm=='Strap': C=C*H(0x1A1B1E); C=mz(C,R['c3'] if ID=='b' else R['ch'],(y>1.36)*(np.abs(y-1.43)<.05)*(z>-.16))
    if nm=='Metal': C=C*.42
    if nm=='Vent': C=C*.012
    if nm=='Zipper': C=C*(.7 if ID!='c' else .1)
    if nm in('Helmet','HelmetRidge'):
        C=C*R['casco']; ax=np.abs(x)
        if ID=='a': C=mz(C,R['cas2'],(ax<.022)*(y>1.40)); C=mz(C,R['c3'],((ax>.022)&(ax<.027))*(y>1.40)); C=mz(C,R['cas2'],ban(y-.25*(z+.1),1.352,1.372)*(z>-.17))
        if ID=='b' and nm=='HelmetRidge': C=np.ones((len(P0),3))*R['cas2']
        if ID=='c': C=mz(C,R['cas2'],((ax>.030)&(ax<.046))*(y>1.39))
        if ID=='d': C=mz(C,R['cas2'],(x+.5*(z+.1)>.02)*(x+.5*(z+.1)<.075)*(y>1.33)); C=mz(C,R['cas2'],y<1.335)
    Q,k=forma(P0,W,nm in ropa)
    if nm in ropa and R['holgura']:   # ropa suelta: más aire lejos del cuello y los puños
        h=R['holgura']*ss(1.17,1.10,y)*np.where(br>.5,ss(-.115,-.06,z),1); Q+=N*h[:,None]*(.75+.5*np.sin(y*37+x*23)*np.sin(z*29+y*11))[:,None]
    if nm in('Pants','PantCuff','PantSeam') and ID in'd': Q+=N*(.010*ss(.80,.66,y)*(.8+.5*np.sin(y*41+z*30)*np.sin(x*50)))[:,None]
    if nm in ropa and R['largo']>0:   # el faldón sigue a los muslos
        for s,sg in (('R',1),('L',-1)): W[:,bi['hp'+s]]+=k*.42*ss(-.03,.05,x*sg)*ss(.07,.02,0*x)*min(1,R['largo']/.1)
        W/=W.sum(1,keepdims=True)
    q['Q']=Q; mete(Q,N,uv,C,P0,W,T,t)
# ---------------------------------------------------------------- cara
d=np.load(f'z8/c{R["cara"]}.npz'); P,N,UV,T=d['P'],d['N'],d['UV'],d['I'].astype(int)
if not U:
    import subprocess
    L=f'z8/cl{R["cara"]}.npz'; d=np.load(L); P,N,UV,T=d['P'],d['N'],d['UV'],d['I'].astype(int)
ok=(P[T][:,:,1].max(1)<1.445)&(P[T][:,:,1].min(1)>1.16)&~((P[T][:,:,2].min(1)>-.075)&(P[T][:,:,1].min(1)>1.30)); T=T[ok]; us=np.unique(T); r=-np.ones(len(P),int); r[us]=np.arange(len(us)); P,N,UV,T=P[us],N[us],UV[us],r[T]
W=np.zeros((len(P),len(NB))); k=ss(1.19,1.265,P[:,1]); W[:,bi['cab']]=k; W[:,bi['cue']]=1-k; mete(P,N,uvq(UV,'ca'),np.ones((1,3)),P,W,T,ti['Skin']); CAR=(P,T)
# ---------------------------------------------------------------- pelo, barba, capucha, mochila
def cinta(pts,anc,colr,W,t,plano=None,v0=0,rep=1.,norm=None):   # cinta con lomo: 3 vértices por punto
    p=np.asarray(pts,float); m=len(p); tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; nn=np.asarray(norm,float); nn=np.broadcast_to(nn,p.shape); nn=nn-(nn*tg).sum(1,keepdims=True)*tg; nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; sd=np.cross(tg,nn); w=np.broadcast_to(np.asarray(anc,float),(m,))[:,None]
    Pq=np.r_[p-sd*w,p+nn*w*.45,p+sd*w]; aj=lambda a:a/np.linalg.norm(a,axis=1,keepdims=True); Nq=np.r_[aj(nn-sd*.8),nn,aj(nn+sd*.8)]; u0=rg.uniform(.05,.9); uu=np.r_[np.full(m,u0),np.full(m,u0+.02),np.full(m,u0+.04)]; vv=np.tile(np.linspace(0,1,m),3); i=np.arange(m-1); T=np.r_[np.c_[i,i+m,i+1],np.c_[i+1,i+m,i+m+1],np.c_[i+m,i+2*m,i+m+1],np.c_[i+m+1,i+2*m,i+2*m+1]]
    c=np.asarray(colr)*np.interp(vv,[0,.15,1],[.6,1,1.05])[:,None]; mete(Pq,Nq,pelouv(uu,vv),c,Pq,np.tile(W,(3,1)),T,t)
def tubo(pts,rad,seg,colr,W,t,vrep=1.,sec=None,norm=(0,0,1)):   # tubo con sección libre
    p=np.asarray(pts,float); m=len(p); tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; n0=np.broadcast_to(np.asarray(norm,float),p.shape); a=np.cross(tg,n0); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(a,tg); th=np.linspace(0,2*np.pi,seg,endpoint=False); rad=np.broadcast_to(np.asarray(rad,float).reshape(len(p) if np.ndim(rad) else 1,-1),(m,2)) if np.ndim(rad)>1 else np.repeat(np.broadcast_to(rad,(m,))[:,None],2,1)
    Pq=(p[:,None]+a[:,None]*(np.cos(th)[None,:,None]*rad[:,None,:1])+b[:,None]*(np.sin(th)[None,:,None]*rad[:,None,1:])).reshape(-1,3); Nq=(a[:,None]*(np.cos(th)[None,:,None]/rad[:,None,:1])+b[:,None]*(np.sin(th)[None,:,None]/rad[:,None,1:])).reshape(-1,3); Nq/=np.linalg.norm(Nq,axis=1,keepdims=True)
    i,k=np.meshgrid(np.arange(m-1),np.arange(seg),indexing='ij'); i,k=i.ravel(),k.ravel(); k2=(k+1)%seg; T=np.r_[np.c_[i*seg+k,i*seg+k2,(i+1)*seg+k],np.c_[i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k]]; uu=np.tile(.5+.45*np.cos(th),m); vv=np.repeat((np.linspace(0,vrep,m)*1.)%1.0001,seg)
    cR=np.asarray(colr); cR=np.repeat(cR,seg,0) if cR.ndim==2 else cR; mete(Pq,Nq,pelouv(uu,vv) if t==ti['Hair'] else np.tile(BLANCO,(len(Pq),1)),cR,Pq,np.repeat(W,seg,0),T,t)
def Wb(**k): w=np.zeros((1,len(NB))); [w.__setitem__((0,bi[a]),v) for a,v in k.items()]; return w
Wt=lambda n,**k:np.tile(Wb(**k),(n,1))
SP=np.concatenate([PZ[k]['Q'] for k in('Shirt',)]); ESP=SP[(SP[:,2]>-.06)]
def espalda(x,y):   # z de la espalda ya deformada
    d=(ESP[:,0]-x)**2+(ESP[:,1]-y)**2; i=np.argsort(d)[:6]; return ESP[i,2].max()
PE=R['pelo']; NUCA=np.array([0,1.275,-.012])
J.update(tr1=(0,1.262,.006),tr2=(0,1.13,.10),tr3=(0,1.00,.135))
def wtr(y,ys):   # pesos a lo largo de la trenza o cola
    w=np.zeros((len(y),len(NB))); a=ss(ys[0]+.012,ys[0]-.03,y); b=ss(ys[1]+.045,ys[1]-.045,y); c=ss(ys[2]+.045,ys[2]-.045,y); w[:,bi['cab']]=1-a; w[:,bi['tr1']]=a*(1-b); w[:,bi['tr2']]=a*b*(1-c); w[:,bi['tr3']]=a*b*c; return w
if ID=='a':      # trenza larga por la espalda
    s=np.linspace(0,1,46 if U else 26); y=1.285-.325*s; zb=np.array([max(espalda(0,v) if v<1.20 else -.01,-.02) for v in y]); zb=np.convolve(np.pad(zb,4,'edge'),np.ones(9)/9,'valid'); ce=np.c_[.004*np.sin(s*5),y,zb+.016+.008*s+.012*np.sin(np.pi*np.clip(s*1.6,0,1))]; g=np.interp(s,[0,.08,.85,.93,1],[.014,.0165,.0115,.0095,.004]); W=wtr(y,(1.262,1.13,1.00)); J['tr1']=(0,1.262,float(np.interp(1.262,y[::-1],ce[::-1,2]))); J['tr2']=(0,1.13,float(np.interp(1.13,y[::-1],ce[::-1,2]))); J['tr3']=(0,1.0,float(np.interp(1.0,y[::-1],ce[::-1,2])))
    fa=s*2*np.pi*7.2; viv=(s<.9)
    for k in range(3):
        a=fa+k*2*np.pi/3; of_=np.c_[np.sin(a)*g*.95,0*a,np.sin(2*a)*g*.52]; tubo(ce+of_*viv[:,None]+0,np.c_[g*.86,g*.62],10 if U else 7,np.tile(PE*(1+.12*(k-1)),(len(s),1))*(.72+.38*np.clip(np.sin(2*a)*.5+.5,0,1))[:,None],W,ti['Hair'],vrep=3)
    i0=int(.895*len(s)); tubo(ce[i0:i0+3],g[i0]*1.25,10,R['ch'],W[i0:i0+3],ti['Collar'])
if ID=='b':      # dos colas sueltas y onduladas, adelante de los hombros no: caen por la espalda
    J['tr1']=(0,1.25,.01); J['tr2']=(0,1.15,.085); J['tr3']=(0,1.05,.11); nh=300 if U else 120
    for sg in(-1,1):
        for h in range(nh):
            r1,a1=np.sqrt(rg.random()),rg.uniform(0,6.283); la=rg.uniform(.75,1.05)*.235; m=14 if U else 9; s=np.linspace(0,1,m); y=1.290-la*s; an=np.interp(s,[0,.12,.55,1],[.012,.014,.028,.016]); x0=sg*(np.interp(s,[0,.3,1],[.052,.064,.072])); xx_=x0+r1*np.cos(a1)*an+.0035*np.sin(s*13+a1); b=np.array([espalda(v,min(w,1.185)) for v,w in zip(x0,y)]); b=np.where(y>1.2,-.03+0*b,b); b=np.maximum.accumulate(np.convolve(np.pad(b,2,'edge'),np.ones(5)/5,'valid')); zz=b+.030+r1*np.sin(a1)*an*.8+.003*np.sin(s*11+a1*2)
            cinta(np.c_[xx_,y,zz],np.interp(s,[0,.5,1],[.0034,.0044,.0012])*(1.25 if U else 2.0),PE*rg.uniform(.62,1.25),wtr(y,(1.25,1.15,1.05)),ti['Hair'],norm=np.c_[0*s+np.cos(a1)*.5*r1,0*s+.15,0*s+1])
        tubo(np.c_[[sg*.052]*3,[1.292,1.283,1.274],[.0,.001,.002]],.0165,10,R['c3'],Wt(3,cab=1),ti['Collar'])
if ID in 'cd' or ID in 'ab':   # pelo que asoma bajo el casco, atrás y a los lados
    nh={'a':260,'b':240,'c':420,'d':700}[ID]; nh=nh if U else nh//3
    for h in range(nh):
        a=rg.uniform(-1.95,1.95); rr=.083+rg.uniform(0,.006); l={'a':.022,'b':.030,'c':.050,'d':.046}[ID]*rg.uniform(.6,1.15); y0=1.318-.008*np.cos(a); m=7; s=np.linspace(0,1,m); ab=ss(1.25,1.95,abs(a)); x=np.sin(a)*(rr+(.010*np.sin(s*np.pi) if ID=='d' else -.006*s)); z=-.095+np.cos(a)*(rr+(.016*s if ID in'd' else 0)); y=y0-l*s*(1-.4*ab); p=np.c_[x*np.ones(m),y,z*np.ones(m)]
        if ID=='d': ph=rg.uniform(0,6); p+=np.c_[.0045*np.sin(s*9+ph),0*s,.0045*np.cos(s*9+ph)]*s[:,None]
        cinta(p,np.interp(s,[0,.6,1],[.0030,.0030,.0006])*(1. if U else 1.7),PE*rg.uniform(.6,1.3),Wt(m,cab=1),ti['Hair'],norm=(np.sin(a),.1,np.cos(a)))
if ID=='c':      # barba larga y bigote, mechones sobre la cara
    P,T=CAR; Pf=P; x,y,z=P.T; cen=P[T].mean(1); nT=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); ar=np.linalg.norm(nT,axis=1); nT/=ar[:,None]+1e-12; nT*=np.sign((nT*(cen-np.array([0,1.33,-.10]))).sum(1,keepdims=True)); cx_,cy_,cz_=cen.T
    m_=(cy_<1.322-.0*abs(cx_))&(cy_>1.212)&(cz_<-.105)&~((np.abs(cx_)<.031)&(np.abs(cy_-1.283)<.0085)); m_&=~((cy_>1.300)&(np.abs(cx_)<.060)&~((np.abs(cx_)<.032)&(cy_<1.306))); m_&=(cy_<1.300+.5*(np.abs(cx_)-.05).clip(0)); p=ar*m_; cu=np.cumsum(p)/p.sum(); nh=3600 if U else 1100
    for h in range(nh):
        t=np.searchsorted(cu,rg.random()); b=rg.dirichlet((1,1,1)); p0=b@P[T[t]]; nn=nT[t]; big=p0[1]>1.290 and abs(p0[0])<.036; l=rg.uniform(.010,.016) if big else rg.uniform(.016,.030)*np.interp(p0[1],[1.22,1.25,1.31],[1.5,1.4,.6]); di=np.array([np.sign(p0[0]+1e-6)*(.85 if big else .12),-.45 if big else -1.,-.25]); s=np.linspace(0,1,5); crv=np.c_[p0[0]+nn[0]*.006*np.sin(s*2)+di[0]*l*s*.8+.0012*np.sin(s*7+h),p0[1]+nn[1]*.004*s+di[1]*l*s,p0[2]+nn[2]*(.0075*np.sin(s*2.2))+di[2]*l*s*.35]
        cinta(crv,np.interp(s,[0,.6,1],[.0015,.0015,.0003])*(1.05 if U else 2.0),PE*rg.uniform(.55,1.45)*(1+.25*(rg.random()<.06)),Wt(5,cab=1),ti['Hair'],norm=nn)
def superf(pu,nu,nv_,colr,wf,t,cerr=False,uv=None,dobl=False):   # superficie paramétrica
    u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv_),indexing='ij'); P=pu(u.ravel(),v.ravel()); I=np.arange(nu*nv_).reshape(nu,nv_); a,b,c,d_=I[:-1,:-1].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(),I[:-1,1:].ravel(); T=np.r_[np.c_[a,b,c],np.c_[a,c,d_]]
    _,w=np.unique(np.round(P,5),axis=0,return_inverse=True); w=w.ravel(); f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); N=np.zeros((w.max()+1,3)); [np.add.at(N,w[T[:,k]],f) for k in range(3)]; N=N[w]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; c_=np.tile(colr,(len(P),1)) if np.ndim(colr)==1 else colr(u.ravel(),v.ravel(),P); mete(P,N,np.tile(BLANCO,(len(P),1)),c_,P,wf(P),T,t); return P,N
Wpec=lambda P:(lambda k:np.c_[[Wb(pec=1)[0]*(1-q)+Wb(cue=1)[0]*q for q in k]])(ss(1.10,1.20,P[:,1])*.7)
if R['capu']:    # capucha caída; la de Isidora con piel
    WW=.112 if ID=='b' else .104
    def cap(u,v):
        uu=u*2-1; x=uu*WW*(1-.28*v**2); y=1.188+.016*uu**2-(.105 if ID=='b' else .120)*v*(1-.35*uu**2); b=np.array([espalda(a,min(c,1.165)) for a,c in zip(x,y)]); bo=1-np.abs(uu)**6; return np.c_[x,y,b+bo*(.030*np.exp(-(v/.16)**2)+.034*np.sin(np.pi*np.clip(.10+v*.9,0,1))**.8-.012*np.exp(-(uu/.12)**2)*ss(0,.5,v)+.004*np.sin(8*uu+6*v)*np.sin(np.pi*v))+.002-.030*(1-bo)]
    cc=R['c2'] if ID=='b' else R['ch']; superf(cap,34 if U else 22,22 if U else 14,cc,Wpec,ti['Shirt'])
    def boca(u,v): uu=u*2-1; x=uu*WW*(1-.10*v); y=1.188+.016*uu**2-.020*v; b=np.array([espalda(a,min(c,1.165)) for a,c in zip(x,y)]); bo=1-np.abs(uu)**6; return np.c_[x,y,b+bo*(.030*(1-v))+.0015]
    superf(boca,24,5,cc*.10,Wpec,ti['Collar'])
    if ID=='b':
        nh=1500 if U else 420
        for h in range(nh):
            u=rg.random(); p=cap(np.array([u]),np.array([rg.uniform(0,.10)]))[0]; uu=u*2-1; di=np.array([uu*.5+rg.normal()*.35,.75+rg.normal()*.3,.45+rg.normal()*.35]); di/=np.linalg.norm(di); l=rg.uniform(.012,.024); s=np.linspace(0,1,4); cinta(p+di*l*s[:,None]+np.array([0,-1,.5])*(.006*s**2)[:,None],np.interp(s,[0,.5,1],[.0016,.0014,.0002])*(1 if U else 1.9),H(0xC9B08C)*rg.uniform(.45,1.35),Wpec(np.tile(p,(4,1))),ti['Hair'],norm=(rg.normal()*.3,.3,1))
if ID=='c':      # mochila de montaña
    ZE=max(espalda(0,y) for y in(.95,1.0,1.05,1.1))-.006; wm=lambda P:np.c_[[Wb(pec=1)[0]*q+Wb(cin=1)[0]*(1-q) for q in ss(.90,1.03,P[:,1])]]
    def caja(cx,cy,cz,rx,ry,rz,e1=.34,e2=.42):
        f=lambda a,e:np.sign(a)*np.abs(a)**e
        def g(u,v): th=u*2*np.pi; ph=(v-.5)*np.pi; x=f(np.cos(ph),e1)*f(np.cos(th),e2); z=f(np.cos(ph),e1)*f(np.sin(th),e2); y=f(np.sin(ph),e1); return np.c_[cx+rx*x*(1-.10*ss(.2,1,y)),cy+ry*y,cz+rz*z*(1-.12*np.abs(y))]
        return g
    K1,K2=H(0x22252B),H(0xB4231C); nu,nq=(48,34) if U else (28,20)
    superf(caja(0,1.010,ZE+.050,.108,.128,.052),nu,nq,lambda u,v,P:mz(np.tile(K1,(len(P),1)),R['ch'],(np.abs(P[:,0])<.072)*(P[:,1]<1.045)*(P[:,1]>.915)*(P[:,2]>ZE+.07)),wm,ti['Pack']); superf(caja(0,1.140,ZE+.050,.098,.026,.055,.5,.5),nu,nq//2,K1*1.5,wm,ti['Pack']); superf(caja(0,.975,ZE+.104,.066,.052,.016,.5,.35),nu,nq//2,R['ch']*.92,wm,ti['Pack'])
    for sx in(-1,1):
        for y0 in(.94,1.07): superf(caja(sx*.109,y0,ZE+.045,.0025,.006,.045),14,8,K2,wm,ti['Strap'])
        superf(caja(sx*.075,1.085,ZE+.103,.006,.055,.0025),10,10,K2,wm,ti['Strap'])
        s=np.linspace(0,1,22); yc=np.interp(s,[0,.22,.45,1],[1.145,1.185,1.16,.93]); xc=sx*np.interp(s,[0,.22,.45,1],[.060,.070,.085,.112]); zs=[]
        FR=SP[SP[:,2]<-.02]
        for a,b,t_ in zip(xc,yc,s):
            if t_<.25: zs.append(np.interp(t_,[0,.25],[ZE-.0,-.045]))
            else: d_=(FR[:,0]-a)**2+(FR[:,1]-b)**2; zs.append(FR[np.argsort(d_)[:5],2].min())
        zs=np.convolve(np.pad(zs,1,'edge'),np.ones(3)/3,'valid'); p=np.c_[xc,yc+np.where(s<.45,.010,0),zs-np.where(s>.25,.006,0)]; tubo(p,np.c_[np.full(22,.016),np.full(22,.005)],10,K1,Wpec(p),ti['Strap'],norm=np.c_[0*s,np.interp(s,[0,.22,.5],[.6,1,.1]),np.interp(s,[0,.22,.5],[.8,0,-1])])
    p=np.c_[[.112]*2,[.90,1.24],[ZE+.02]*2]; p=np.c_[np.full(8,.104),np.linspace(.915,1.245,8),np.full(8,ZE+.075)]; tubo(p,.0085,10,H(0xC9CCD1)*.6,wm(p),ti['Metal'])        # mango de la pala
if ID=='a':      # barra de slalom: protege el mentón
    a=np.linspace(-1.45,1.45,30 if U else 18); p=np.c_[np.sin(a)*.112,1.318-.052*np.cos(a)**1.,-.115-np.cos(a)*.168]; tubo(p,.0058,10,H(0x202126),Wt(len(a),cab=1),ti['BootStrap'],norm=(0,1,0))
if ID=='d':      # visera corta del casco
    def vis(u,v): a=(u-.5)*1.9; r=.128+.030*v*np.cos(a*.8); return np.c_[np.sin(a)*r*.93,1.452+.010*np.cos(a)-.012*v,-.115-np.cos(a)*r*1.02]
    superf(vis,20,5,R['cas2'],lambda P:Wt(len(P),cab=1),ti['Helmet']); superf(lambda u,v:vis(u,1-v)-np.array([0,.0035,0]),20,5,R['cas2']*.6,lambda P:Wt(len(P),cab=1),ti['Helmet'])
# ---------------------------------------------------------------- junta, medios huesos y salida
P,N,UV,C,A0,W,T=[np.concatenate(A[k]) for k in('P','N','UV','C','A0','W','T')]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
corr=.166*(R['hom']-1)
for s,sg in(('R',1),('L',-1)):
    for k in('sh','el','mu'): J[k+s]=(J[k+s][0]+sg*corr,)+tuple(J[k+s][1:])
    J['cl'+s]=(J['cl'+s][0]*R['hom'],)+tuple(J['cl'+s][1:])
def arco(a,b): a,b=a/np.linalg.norm(a),b/np.linalg.norm(b); q=np.r_[np.cross(a,b),1+a@b]; return q/np.linalg.norm(q)
AB=np.array([0,-1.,0]); JQ={k:np.array([0,0,0,1.]) for k in NB}; v=lambda a,b:np.array(J[b])-np.array(J[a])
for s in'RL': JQ['sh'+s]=arco(AB,v('sh'+s,'el'+s)); JQ['el'+s]=JQ['mu'+s]=arco(AB,v('el'+s,'mu'+s)); JQ['hp'+s]=arco(AB,v('hp'+s,'kn'+s)); JQ['kn'+s]=arco(AB,v('kn'+s,'ft'+s))
JU=[('cin','pec'),('pec','cue'),('shR','elR'),('shL','elL'),('hpR','knR'),('hpL','knL'),('pv','hpR'),('pv','hpL'),('clR','shR'),('clL','shL')]
W=np.c_[W,np.zeros((len(W),len(JU)))]
for i,(a,b) in enumerate(JU):
    m=np.minimum(W[:,bi[a]],W[:,bi[b]]); m=np.where(m>.02,m,0); W[:,bi[a]]-=m; W[:,bi[b]]-=m; W[:,len(NB)+i]=2*m; q=JQ[a]+JQ[b]*np.sign(JQ[a]@JQ[b]+1e-9); JQ[f'm{i}']=q/np.linalg.norm(q); J[f'm{i}']=J[b]
ix=np.argsort(-W,axis=1)[:,:4]; w=np.take_along_axis(W,ix,1); w/=w.sum(1,keepdims=True); ix=np.where(w>1e-4,ix,0)
P*=S; todos=NB+[f'm{i}' for i in range(len(JU))]
for k,a in dict(POSITION=P,NORMAL=N,TEXCOORD_0=UV,COLOR_0=C,_AORI=A0,JOINTS_0=ix,WEIGHTS_0=w).items(): np.asarray(a,'<f4').tofile(f'{O}/cuerpo_{k}.bin')
np.asarray(T,'<u4').tofile(O+'/cuerpo_T.bin')
json.dump(dict(huesos=todos,p={k:[float(x)*S for x in J[k]] for k in todos},q={k:[float(x) for x in JQ[k]] for k in todos},ju=JU,S=S,el=R['el'],ea=R['ea'],tipos=TY,esq=[list(map(float,c)) for c in R['esq']],baston=list(map(float,R['baston']))),open(O+'/meta.json','w'))
print(ID,LV,'vért',len(P),'tri',len(T),'alto',P[:,1].max().round(2))
