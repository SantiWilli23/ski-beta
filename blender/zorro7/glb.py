import json,struct,io,numpy as np
from PIL import Image
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def load(p):
    b=open(p,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+L]); B=b[28+L:]
    def acc(i):
        a=g['accessors'][i]
        if 'bufferView' not in a or 'sparse' in a: return spa(a)
        v=g['bufferViews'][a['bufferView']]; t=np.dtype(CT[a['componentType']]); n=NC[a['type']]; st=v.get('byteStride') or t.itemsize*n; o=v.get('byteOffset',0)+a.get('byteOffset',0)
        r=np.ndarray((a['count'],n),t,B,o,(st,t.itemsize)).copy()
        if a.get('normalized'): r=np.maximum(r/float(np.iinfo(t).max),-1).astype(np.float32)
        return r
    def raw(bv,o,t,c,n):
        v=g['bufferViews'][bv]; return np.frombuffer(B,np.dtype(CT[t]),c*n,v.get('byteOffset',0)+o).reshape(c,n)
    def spa(a):
        n=NC[a['type']]; r=np.zeros((a['count'],n),np.float32); q=a.get('sparse')
        if 'bufferView' in a: e=dict(a); e.pop('sparse'); g['accessors'].append(e); r=acc(len(g['accessors'])-1).astype(np.float32); g['accessors'].pop(); 
        if q:
            i=raw(q['indices']['bufferView'],q['indices'].get('byteOffset',0),q['indices']['componentType'],q['count'],1)[:,0]
            v=g['bufferViews'][q['values']['bufferView']]; t=np.dtype(CT[a['componentType']]); st=v.get('byteStride') or t.itemsize*n
            x=np.ndarray((q['count'],n),t,B,v.get('byteOffset',0)+q['values'].get('byteOffset',0),(st,t.itemsize)).astype(np.float32)
            if a.get('normalized'): x=np.maximum(x/np.iinfo(t).max,-1)
            r[i]=x
        return r
    out={}
    for nd in g['nodes']:
        if 'mesh' not in nd: continue
        m=g['meshes'][nd['mesh']]; p=m['primitives'][0]; s=np.array(nd.get('scale',[1,1,1])); t=np.array(nd.get('translation',[0,0,0]))
        d={k:acc(v) for k,v in p['attributes'].items()}; d['POSITION']=d['POSITION']*s+t; d['I']=acc(p['indices']).reshape(-1,3).astype(int)
        d['M']={n:acc(q['POSITION'])*s for n,q in zip(m.get('extras',{}).get('targetNames',[]),p.get('targets',[]))}; d['mat']=p.get('material'); out[nd.get('name')]=d
    im=[Image.open(io.BytesIO(B[g['bufferViews'][i['bufferView']]['byteOffset']:][:g['bufferViews'][i['bufferView']]['byteLength']])).convert('RGBA') for i in g.get('images',[])]
    return out,im,g
