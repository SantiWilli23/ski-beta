"""python cabeza.py a  -> build/a.npz (geometría + morphs + máscaras) y texturas"""
import sys, os, math, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mh, cfg
from PIL import Image, ImageDraw, ImageFilter
ID = sys.argv[1]; C = cfg.P[ID]; OUT = 'build'; os.makedirs(OUT, exist_ok=True)
TX = int(os.environ.get('TX', 2048)); rng = np.random.default_rng({'a': 3, 'b': 5, 'c': 8, 'd': 12, 'e': 17}[ID])
V0, VT, G, GT = mh.base()
JE = {}
def shape(expr=None):
    V = V0.copy()
    for k, w in C['cuerpo'].items(): mh.add(V, cfg.U % k, w)
    for k, w in C['raza'].items():
        if w: mh.add(V, 'macrodetails/%s-male-young' % k, w)
    for k, w in C['cara'].items(): mh.both(V, k, w)
    for k, w in (expr or {}).items(): mh.both(V, 'expression/units/%s/%s' % (C['exp'], k), w)
    return V * np.array([-1., 1., -1.])
VN = shape(cfg.NEUTRO)
def cen(V, g): i = np.unique(np.concatenate([np.array(f) for f in G[g]])); return (V[i].max(0) + V[i].min(0)) / 2, (V[i].max(0) - V[i].min(0))[0] / 2
eR, rR = cen(VN, 'helper-r-eye'); eL, rL = cen(VN, 'helper-l-eye')
KH = np.array([.1205, .1205, .1215]); MID_S = (eR + eL) / 2; MID_T = np.array([0, 1.368, -0.186])
xf = lambda x: MID_T + (x - MID_S) * KH
SH = {'base': xf(VN)}
for n, e in cfg.EXP.items(): SH[n] = xf(shape({k: w * C.get('ojo_risa', 1) if 'slit' in k and n == 'risa' else w for k, w in e.items()}))
for n in SH:
    for g, dy, dz in (('helper-upper-teeth', -.0036 if n in ('risa', 'sonrisa') else -.0008, .0006), ('helper-lower-teeth', -.0072 if n == 'risa' else -.0045, .0020)): i = np.unique(np.concatenate([np.array(f) for f in G[g]])); SH[n][i] += np.array([0, dy, dz])
EY = [(xf(eR), rR * .1225), (xf(eL), rL * .1225)]
print(ID, 'ojos', [(np.round(a, 4).tolist(), round(b, 4)) for a, b in EY])
g2b = lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1)
def sub(P, faces, uvf, lv):
    ids = np.unique(np.concatenate([np.array(f) for f in faces])); rem = -np.ones(len(P), int); rem[ids] = np.arange(len(ids))
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(p) for p in P[ids]], [], [[int(rem[i]) for i in f] for f in faces])
    ul = me.uv_layers.new(name='u'); k = 0
    fl = np.concatenate([VT[np.array(f)] for f in uvf]); ul.data.foreach_set('uv', fl.ravel())
    ob = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(ob)
    md = ob.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = lv
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); m.calc_loop_triangles()
    Q = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3)
    T = np.array([t.vertices[:] for t in m.loop_triangles]); L = np.array([t.loops[:] for t in m.loop_triangles])
    uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True)
    return Q, T, L, uv
bpy.ops.wm.read_factory_settings(use_empty=True)
B = SH['base']; yb = 1.178
fi = [i for i, f in enumerate(G['body']) if all(B[j, 1] > yb and abs(B[j, 0]) < 0.12 for j in f)]
hf = [G['body'][i] for i in fi]; hu = [GT['body'][i] for i in fi]
S2 = {}
for n, P in SH.items(): S2[n], T, L, UV = sub(P, hf, hu, 1)
P = S2['base']
def normals(P, T):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
N = normals(P, T)
# ---- oclusión: fosas, interior de la boca, cuencas
bv = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in t) for t in T])
u = rng.normal(size=(40, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
ao = np.zeros(len(P))
for i in range(len(P)):
    o = Vector(P[i] + N[i] * 6e-4); h = 0; w = 0
    for d in u:
        c = float(d @ N[i]); s = d if c > 0 else -d; c = abs(c); w += c
        if bv.ray_cast(o, Vector(s), 0.05)[0] is None: h += c
    ao[i] = h / w
# ---- labios: los vértices que mueven los objetivos de volumen de labio (en la malla fina)
def mag(names):
    V = np.zeros_like(V0)
    for n in names: mh.add(V, n, 1.0)
    d = np.linalg.norm(V, axis=1); Q = np.stack([d / d.max(), d * 0, d * 0], -1); return sub(Q, hf, hu, 1)[0][:, 0]
lip = np.maximum(mag(['mouth/mouth-upperlip-volume-incr']), mag(['mouth/mouth-lowerlip-volume-incr']))
i0 = np.nonzero((np.abs(P[:, 0]) < .006) & (P[:, 1] > MID_T[1] - .055) & (P[:, 1] < MID_T[1] - .01))[0]; NT = P[i0[P[i0, 2].argmin()]]
li = lip > .45; MOU = np.array([0, P[li, 1].mean(), P[li, 2].min()]); MW = np.abs(P[li, 0]).max()
ch = np.nonzero((np.abs(P[:, 0]) < .006) & (P[:, 2] < NT[2] + .045) & (P[:, 1] < MOU[1] - .012))[0]; CH = P[ch[P[ch, 1].argmin()]]
print(ID, 'nariz', NT.round(4), 'boca', MOU.round(4), round(MW, 4), 'menton', CH.round(4), 'tris', len(T), 'ancho', P.min(0).round(3), P.max(0).round(3))
# ---- UV propio: la cara ocupa casi toda la textura (las islas de MakeHuman la dejan diminuta)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_, inv = np.unique(np.round(UV * 1e5).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); e_ = np.concatenate([inv[L[:, [0, 1]]], inv[L[:, [1, 2]]]]); n_ = inv.max() + 1
comp = connected_components(coo_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), shape=(n_, n_)), directed=False)[1][inv]
main = np.bincount(comp).argmax(); oth = [c for c in np.unique(comp[L.ravel()]) if c != main]; UN = np.zeros_like(UV)
w1 = lambda x, k: np.arcsinh(x * k) / np.arcsinh(k)
m = comp == main; q = UV[m]; a, b = q.min(0), q.max(0); cu = .872
xv = w1((q[:, 1] - (a[1] + b[1]) / 2) / ((b[1] - a[1]) / 2), 6)
fu = lambda u: np.arcsinh((u - cu) * 16); xu = (fu(q[:, 0]) - fu(a[0])) / (fu(b[0]) - fu(a[0]))
UN[m] = np.c_[.5 + xv * .492, 1 - (.006 + xu * .83)]      # u nueva = de lado a lado; v nueva = de arriba a abajo
BOCA = [0, 0]; pl = P[T.ravel()]; cl = comp[L.ravel()]
for i, c in enumerate(oth):
    if np.abs(pl[cl == c][:, 0]).max() < .06 and np.ptp(pl[cl == c][:, 0]) > .06: BOCA = [i / len(oth), (i + 1) / len(oth)]
    m = comp == c; q = UV[m]; a, b = q.min(0), q.max(0); q = (q - a) / (b - a); UN[m] = np.c_[(i + .04 + q[:, 0] * .92) / len(oth), .01 + q[:, 1] * .13]
UV = UN
print(ID, 'boca uv', BOCA); np.savez(f'{OUT}/{ID}.npz', BOCA=BOCA, T=T, L=L, UV=UV, N=N, ao=ao, lip=lip, NT=NT, MOU=MOU, MW=MW, CH=CH, eyes=np.array([np.r_[a, b] for a, b in EY]),
         **{'S_' + k: v for k, v in S2.items()}, **{'R_' + k: v for k, v in SH.items()})
