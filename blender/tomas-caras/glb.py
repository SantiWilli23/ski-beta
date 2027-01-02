import numpy as np, struct, json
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
    at=dict(POSITION=acc(pad(q16(P)),'VEC3',5122,True,True),NORMAL=acc(pad(q16(N)),'VEC3',5122,True),TEXCOORD_0=acc(np.round(np.clip(UV,0,1)*65535).astype('<u2'),'VEC2',5123,True),COLOR_0=acc(np.c_[np.clip(C,0,1)*255+.5,np.full(len(P),255)].astype('u1'),'VEC4',5121,True))
    if skin: at['JOINTS_0']=acc(skin[0].astype('u1'),'VEC4',5121); at['WEIGHTS_0']=acc(skin[1].astype('u1'),'VEC4',5121,True)
    pr=dict(attributes=at,indices=acc(T.astype('<u2' if len(P)<65536 else '<u4').ravel(),'SCALAR',5123 if len(P)<65536 else 5125,tg=34963),material=0); me=dict(primitives=[pr])
    if morph:
        pr['targets']=[]
        for k,d in morph.items():
            i=np.where(np.linalg.norm(d,axis=1)>5e-5)[0]; q=q16(d[i]); pr['targets'].append(dict(POSITION=len(ac))); ac.append(dict(componentType=5122,normalized=True,count=len(P),type='VEC3',min=np.minimum(q.min(0),0).tolist(),max=np.maximum(q.max(0),0).tolist(),sparse=dict(count=len(i),indices=dict(bufferView=view(i.astype('<u2').tobytes()),componentType=5123),values=dict(bufferView=view(q.tobytes())))))
        me['extras']=dict(targetNames=list(morph)); me['weights']=[0]*len(morph)
    return me
