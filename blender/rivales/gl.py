import numpy as np,json,struct,io
from PIL import Image
CT={5120:'<i1',5121:'<u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class G:
    def __init__(s,f): b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+n]); s.b=b[28+n:]
    def acc(s,i,norm=True):
        a=s.j['accessors'][i]; t=np.dtype(CT[a['componentType']]); c=NC[a['type']]
        def lee(bv,off,t,c,k):
            v=s.j['bufferViews'][bv]; st=v.get('byteStride') or t.itemsize*c; o=v.get('byteOffset',0)+off; r=np.frombuffer(s.b,np.uint8)[o:]; idx=np.arange(k)[:,None]*st+np.arange(t.itemsize*c)[None]; return r[idx].copy().view(t).reshape(k,c)
        x=(lee(a['bufferView'],a.get('byteOffset',0),t,c,a['count']) if 'bufferView' in a else np.zeros((a['count'],c),t)).astype(float)
        if 'sparse' in a: q=a['sparse']; ii=lee(q['indices']['bufferView'],q['indices'].get('byteOffset',0),np.dtype(CT[q['indices']['componentType']]),1,q['count']).ravel(); x[ii]=lee(q['values']['bufferView'],q['values'].get('byteOffset',0),t,c,q['count'])
        if a.get('normalized') and norm: x/={1:127 if t.kind=='i' else 255,2:32767 if t.kind=='i' else 65535}[t.itemsize]
        return x
    def malla(s,nombre):
        n=next(x for x in s.j['nodes'] if x.get('name')==nombre); p=s.j['meshes'][n['mesh']]['primitives'][0]; o={k:s.acc(i) for k,i in p['attributes'].items()}; o['POSITION']=o['POSITION']*np.array(n.get('scale',[1,1,1]))+np.array(n.get('translation',[0,0,0])); o['T']=s.acc(p['indices']).astype(int).reshape(-1,3); o['mat']=s.j['materials'][p['material']]; return o
    def img(s,i): v=s.j['bufferViews'][s.j['images'][i]['bufferView']]; return Image.open(io.BytesIO(s.b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]))
def raster(xy,z,T,A,W,H):
    """z menor = más cerca"""
    B=np.zeros((H,W,A.shape[1]),np.float32); D=np.full((H,W),1e9); I=-np.ones((H,W),int); p=xy[T]; lo=np.floor(p.min(1)).astype(int); hi=np.ceil(p.max(1)).astype(int); det=(p[:,1,1]-p[:,2,1])*(p[:,0,0]-p[:,2,0])+(p[:,2,0]-p[:,1,0])*(p[:,0,1]-p[:,2,1])
    for i in np.nonzero((abs(det)>1e-9)&(hi[:,0]>=0)&(hi[:,1]>=0)&(lo[:,0]<W)&(lo[:,1]<H))[0]:
        a,b,c=p[i]; x0,y0=max(lo[i,0],0),max(lo[i,1],0); x1,y1=min(hi[i,0],W-1),min(hi[i,1],H-1); xx,yy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); w0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/det[i]; w1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/det[i]; w2=1-w0-w1; m=(w0>=-1e-3)&(w1>=-1e-3)&(w2>=-1e-3)
        if not m.any(): continue
        ys,xs=np.nonzero(m); w=np.c_[w0[m],w1[m],w2[m]]; d=w@z[T[i]]; ys+=y0; xs+=x0; k=d<D[ys,xs]; D[ys[k],xs[k]]=d[k]; B[ys[k],xs[k]]=w[k] @ A[T[i]]; I[ys[k],xs[k]]=i
    return B,I>=0,I
def vista(P,N,UV,T,tex,C=None,ang=0,K=3600,W=900,H=1000,cy=1.33,luz=(.35,.45,-.8)):
    c,s=np.cos(ang),np.sin(ang); R=np.array([[c,0,s],[0,1,0],[-s,0,c]]); Q=(P-np.array([0,0,-.05]))@R.T; n=N@R.T; xy=np.c_[W/2-Q[:,0]*K,H/2-(Q[:,1]-cy)*K]; A=np.c_[UV,n,P] if C is None else np.c_[UV,n,P,C[:,:3]]; B,M,_=raster(xy,Q[:,2],T,A,W,H); t=np.asarray(tex.convert('RGB')).astype(float); u=(B[...,0]%1*t.shape[1]).astype(int).clip(0,t.shape[1]-1); v=(B[...,1]%1*t.shape[0]).astype(int).clip(0,t.shape[0]-1); im=t[v,u]; l=np.array(luz)/np.linalg.norm(luz); im*=(.5+.6*np.clip(B[...,2:5] @ l,0,1))[...,None]; im[~M]=(150,160,170); return Image.fromarray(im.clip(0,255).astype(np.uint8)),B,M
