import struct,json,numpy as np
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n; m=struct.unpack('<I',b[o:o+4])[0]; return j,b[o+8:o+8+m]
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(j,bin,i,raw=False):
    a=j['accessors'][i]; t=CT[a['componentType']]; k=NC[a['type']]; n=a['count']
    def rd(bv,off,cnt,dt,k):
        v=j['bufferViews'][bv]; st=v.get('byteStride') or k*dt().itemsize; s=v.get('byteOffset',0)+off
        buf=np.frombuffer(bin,np.uint8,offset=s,count=(cnt-1)*st+k*dt().itemsize)
        idx=(np.arange(cnt)[:,None]*st+np.arange(k*dt().itemsize)[None,:])
        return buf[idx].view(dt).reshape(cnt,k).copy()
    out=rd(a['bufferView'],a.get('byteOffset',0),n,t,k) if 'bufferView' in a else np.zeros((n,k),t)
    if 'sparse' in a:
        s=a['sparse']; ic=CT[s['indices']['componentType']]; ii=rd(s['indices']['bufferView'],0,s['count'],ic,1).ravel(); out[ii]=rd(s['values']['bufferView'],0,s['count'],t,k)
    if a.get('normalized') and not raw: out=np.maximum(out.astype(float)/np.iinfo(t).max,-1)
    return out
