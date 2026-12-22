"""Escritor mínimo de GLB: mallas con UV, color, morphs (POSITION) y texturas."""
import json, struct, numpy as np
def write(path, meshes, mats, images):
    """meshes: dict(name, at, P, N, UV, T, C(opc, lineal rgb), mat, morph={n: delta}); mats: dict gltf; images: [(mime, bytes)]"""
    B = bytearray(); bv = []; ac = []
    def view(b, tgt=None):
        while len(B) % 4: B.append(0)
        o = len(B); B.extend(b); v = dict(buffer=0, byteOffset=o, byteLength=len(b));
        if tgt: v['target'] = tgt
        bv.append(v); return len(bv) - 1
    def acc(a, typ, ct, tgt=34962, mm=False, norm=False):
        d = dict(bufferView=view(a.tobytes(), tgt), componentType=ct, count=len(a), type=typ)
        if typ == 'SCALAR': d['count'] = a.size
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        if norm: d['normalized'] = True
        ac.append(d); return len(ac) - 1
    nodes, ms = [], []
    for m in meshes:
        P = np.asarray(m['P'], '<f4') - np.asarray(m['at'], '<f4')
        at = dict(POSITION=acc(P, 'VEC3', 5126, mm=True), NORMAL=acc(np.asarray(m['N'], '<f4'), 'VEC3', 5126), TEXCOORD_0=acc(np.asarray(m['UV'], '<f4'), 'VEC2', 5126))
        if m.get('C') is not None: at['COLOR_0'] = acc(np.c_[np.clip(m['C'], 0, 1) * 255 + .5, np.full(len(P), 255)].astype('u1'), 'VEC4', 5121, norm=True)
        pr = dict(attributes=at, indices=acc(np.asarray(m['T'], '<u4').ravel(), 'SCALAR', 5125, 34963), material=m['mat']); me = dict(name=m['name'], primitives=[pr])
        if m.get('morph'):
            pr['targets'] = [dict(POSITION=acc(np.asarray(d, '<f4'), 'VEC3', 5126, mm=True)) for d in m['morph'].values()]
            me['extras'] = dict(targetNames=list(m['morph'])); me['weights'] = [0] * len(m['morph'])
        ms.append(me); nodes.append(dict(name=m['name'], mesh=len(ms) - 1, translation=[float(x) for x in m['at']]))
    im = [dict(mimeType=t, bufferView=view(b)) for t, b in images]
    J = dict(asset=dict(version='2.0', generator='ski-beta personajes5'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, materials=mats, accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(B))])
    if im: J.update(images=im, textures=[dict(source=i, sampler=0) for i in range(len(im))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    while len(B) % 4: B.append(0)
    J2 = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B)
    open(path, 'wb').write(J2)
def normals(P, T):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
