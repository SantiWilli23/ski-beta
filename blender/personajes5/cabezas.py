"""python cabezas.py tomas|zorro alta|baja salida.glb  -> mallas `head` (casco, antiparras, pelo), `face` (cara con expresiones, dientes, lengua y correa), `eyeR`, `eyeL`.
Cara: MakeHuman (CC0). Pide bpy, numpy, scipy, pillow. Después: node une.mjs (la pone en el modelo del juego)."""
import sys, io, os, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb, mh, equipo as E
from cara import Cara, G, OJO, EX, ss, idx
import estilo
Q, LV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; ALTA = LV == 'alta'; TX = 1024 if ALTA else 512; rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
c = Cara(Q); ST = estilo.make(Q, c, ALTA); eR, eL, er = c.eye['R'], c.eye['L'], c.er; ey = eR[1]
VT, GT = [], {}
g_ = None
for l in open(mh.OBJ):
    if l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
    elif l.startswith('g '): g_ = l.split()[1]
    elif l.startswith('f '): GT.setdefault(g_, []).append([int(x.split('/')[1]) - 1 for x in l.split()[1:]])
VT = np.array(VT)
def sub(P, faces, uvf, lv):
    ids = np.unique(np.concatenate([np.array(f) for f in faces])); rem = -np.ones(len(P), int); rem[ids] = np.arange(len(ids)); me = bpy.data.meshes.new('t')
    me.from_pydata([tuple(p) for p in P[ids]], [], [[int(rem[i]) for i in f] for f in faces]); ul = me.uv_layers.new(name='u'); ul.data.foreach_set('uv', np.concatenate([VT[np.array(f)] for f in uvf]).ravel())
    ob = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(ob)
    if lv: md = ob.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = lv
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); m.calc_loop_triangles(); R = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', R); R = R.reshape(-1, 3)
    T = np.array([t.vertices[:] for t in m.loop_triangles]); L = np.array([t.loops[:] for t in m.loop_triangles]); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True)
    return R, T, L, uv.reshape(-1, 2)
# ---------------------------------------------------------------- cara: malla fina para pintar y malla del juego (la fina o la base)
B = c.N; fi = [i for i, f in enumerate(G['body']) if B[f, 1].min() > ST['corte'] and abs(B[f, 0]).max() < .25 and not (B[f, 1].mean() < 1.565 and np.hypot(B[f, 0], B[f, 2] - .02).mean() > ST['cuello']) and not ST['tapado'](B[f].mean(0))]
hf = [G['body'][i] for i in fi]; hu = [GT['body'][i] for i in fi]
def lids(P):   # la piel nunca entra en el ojo
    P = P.copy()
    for e in (eR, eL): d = P - e; r = np.linalg.norm(d, axis=1); m = (r < 1.05 * er) & (d[:, 2] < -.10 * er); P[m] = e + d[m] / r[m, None] * 1.05 * er
    r = np.hypot(P[:, 0], P[:, 2]); t = 1.592 - .016 * ss(0, -.06, P[:, 2]); k = np.minimum(1, (.088 + .10 * ss(t - .010, t + .045, P[:, 1])) / (r + 1e-9)); k = 1 - (1 - np.where(P[:, 1] < t + .045, k, 1)) * ss(-.115, -.070, P[:, 2]); P[:, 0] *= k; P[:, 2] *= k     # el cuello cabe dentro de la bufanda
    return P
# interior de la boca: se achica y se va hacia atrás para que no asome por las mejillas al reír
def interior():
    par = {}; f = lambda a: par.setdefault(a, a)
    def r(a):
        while f(a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in hu:
        for a in t[1:]: par[r(a)] = r(t[0])
    I = {};
    for f_, t in zip(hf, hu): I.setdefault(r(t[0]), []).append(f_)
    W = np.zeros(len(B))
    for k, fs in I.items():
        ids = np.unique(np.concatenate([np.array(q) for q in fs])); p = B[ids]
        if np.abs(p[:, 0]).max() < .085 and p[:, 1].min() > ST['menton'][1] - .03 and np.ptp(p[:, 0]) > .05:
            den = set(ids.tolist()); fuera_ = {v for q in hf for v in q if not all(x in den for x in q)}; dist = {v: 0 for v in ids if v in fuera_}; cur = list(dist); nb = {}
            for q in fs:
                for i in range(4): nb.setdefault(q[i], set()).update((q[i - 1], q[(i + 1) % 4]))
            while cur:
                nx = [w for v in cur for w in nb[v] if w not in dist and not dist.update({w: dist[v] + 1})]; cur = nx
            for v in ids: W[v] = min(1, dist.get(v, 9) / 3)
    return W
BW = interior(); MB = np.array([0, np.average(B[:, 1], weights=BW + 1e-9), -.12]); print('boca', (BW > 0).sum(), MB.round(3))
def boca(P): w = BW[:, None]; return P + ((P - MB) * np.array([-.30, -.12, 0]) + np.array([0, 0, .012])) * w
X = dict(ST.get('EX', EX))
def meshes(lv):
    S, T, L, UV = sub(boca(B), hf, hu, lv); S = lids(ST['post'](S)); M = {k: lids(ST['post'](sub(boca(c.expr(e)), hf, hu, lv)[0], k)) - S for k, e in X.items()}
    for k in M: M[k][np.linalg.norm(M[k], axis=1) < 2e-5] = 0
    return S, T, L, UV, M
P, T, L, UV, MO = meshes(1); N = glb.normals(P, T)
# ---------------------------------------------------------------- UV: la cara ocupa los 3/4 de arriba; abajo ojo, interior de la boca, dientes, lengua y correa
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_, inv = np.unique(np.round(UV * 1e5).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); e_ = np.concatenate([inv[L[:, [0, 1]]], inv[L[:, [1, 2]]]]); n_ = inv.max() + 1
comp = connected_components(coo_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), shape=(n_, n_)), directed=False)[1][inv]; main = np.bincount(comp).argmax()
w1 = lambda x, k: np.arcsinh(x * k) / np.arcsinh(k); q = UV[comp == main]; qa, qb = q.min(0), q.max(0); cu = ST.get('cu', .872); fu = lambda u: np.arcsinh((u - cu) * 16)
oth = [k for k in np.unique(comp[L.ravel()]) if k != main]; lim = {k: (UV[comp == k].min(0), UV[comp == k].max(0)) for k in oth}
FT = dict(ojo=(0, .76, .235, .235), otros=(.245, .76, .235, .235), diente=(.49, .76, .11, .11), lengua=(.49, .88, .11, .11), cinta=(.61, .76, .10, .235), oreja=(.72, .76, .11, .235), hebilla=(.84, .76, .07, .11), claro=(.92, .76, .07, .11), pelo=(.84, .88, .15, .11))
def remap(UV, comp):
    U = np.zeros_like(UV); m = comp == main; q = UV[m]; xv = w1((q[:, 1] - (qa[1] + qb[1]) / 2) / ((qb[1] - qa[1]) / 2), 6); xu = (fu(q[:, 0]) - fu(qa[0])) / (fu(qb[0]) - fu(qa[0])); U[m] = np.c_[.5 + xv * .492, (.006 + (1 - (1 - xu)) * .74)]
    for i, k in enumerate(oth): m = comp == k; a, b = lim[k]; q = (UV[m] - a) / (b - a + 1e-9); x, y, w, h = FT['otros']; U[m] = np.c_[x + w * (i + .06 + q[:, 0] * .88) / len(oth), y + h * (.03 + .94 * q[:, 1])]
    return U
def ft(k, u, v, m=.03): x, y, w, h = FT[k]; return np.c_[x + w * (m + np.clip(u, 0, 1) * (1 - 2 * m)), y + h * (m + np.clip(v, 0, 1) * (1 - 2 * m))]
UVF = remap(UV, comp)
# ---------------------------------------------------------------- equipo
gear = ST['equipo'](); print(Q, LV, 'piel', len(T), 'equipo', {k: len(m['T']) for k, m in gear.items()})
H = E.join(list(gear.values())); HN = glb.normals(H['P'], H['T'])
def bvh(Ps, Ts):
    o = 0; A, F = [], []
    for p, t in zip(Ps, Ts): A.append(p); F.append(t + o); o += len(p)
    A = np.concatenate(A); F = np.concatenate(F); return BVHTree.FromPolygons([tuple(x) for x in A], [tuple(int(i) for i in t) for t in F])
bv = bvh([P, H['P']], [T, H['T']]); bs = bvh([P], [T])
dirs = np.array([[np.cos(i * 2.39996) * np.sqrt(1 - z * z), z, np.sin(i * 2.39996) * np.sqrt(1 - z * z)] for i, z in ((i, 1 - (2 * i + 1) / 48) for i in range(48))])
def oclu(P, N, dist, two=False, eps=8e-4):
    out = np.zeros(len(P))
    for i in range(len(P)):
        best = 0
        for sg in ((1, -1) if two else (1,)):
            n = N[i] * sg; o = Vector(P[i] + n * eps); h = w = 0
            for d in dirs:
                k = float(d @ n)
                if k <= .05: continue
                w += k
                if bv.ray_cast(o, Vector(d), dist)[0] is None: h += k
            best = max(best, h / max(w, 1e-6))
        out[i] = best
    return out
ao = oclu(P, N, .07); Hao = oclu(H['P'], HN, .06, True)
# ---------------------------------------------------------------- pintura de la cara: se rasteriza la malla fina en su UV y se pinta por posición
def raster(size, uv, tri, attrs):
    img = np.zeros((size, size, attrs.shape[1])); mk = np.zeros((size, size), bool); Z = uv * size - .5
    for t in tri:
        a, b, d = Z[t]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), d)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int) + 1; x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, size); y1 = min(y1, size)
        if x1 <= x0 or y1 <= y0: continue
        den = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
        if abs(den) < 1e-12: continue
        xx, yy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); l0 = ((b[1] - d[1]) * (xx - d[0]) + (d[0] - b[0]) * (yy - d[1])) / den; l1 = ((d[1] - a[1]) * (xx - d[0]) + (a[0] - d[0]) * (yy - d[1])) / den; l2 = 1 - l0 - l1
        m = (l0 > -.02) & (l1 > -.02) & (l2 > -.02)
        if m.any(): img[yy[m], xx[m]] = l0[m, None] * attrs[t[0]] + l1[m, None] * attrs[t[1]] + l2[m, None] * attrs[t[2]]; mk[yy[m], xx[m]] = 1
    return img, mk
def mag(names):
    V = np.zeros_like(mh.base()[0])
    for n in names: mh.add(V, n, 1.0)
    d = np.linalg.norm(V, axis=1); W = np.stack([d / d.max(), d * 0, d * 0], -1); return sub(W, hf, hu, 1)[0][:, 0]
lip = np.clip(np.maximum(mag(['mouth/mouth-upperlip-volume-incr']), mag(['mouth/mouth-lowerlip-volume-incr'])), 0, 1)
adentro = np.zeros(len(P)); vt = np.zeros(len(P))    # islas aparte = interior de la boca (y narices)
loopv = np.zeros(len(UVF), int); loopv[L.ravel()] = T.ravel()
isl = np.isin(comp, [k for k in oth if np.abs(P[loopv[comp == k]][:, 0]).max() < .085 and P[loopv[comp == k]][:, 1].min() > ST['menton'][1] - .03]); A_ = np.c_[P[loopv], N[loopv], ao[loopv], lip[loopv], isl.astype(float)]
S4 = 2048 if ALTA else 1024; I, MK = raster(S4, UVF, L, A_)
def noise(P, f, s=0):   # ruido de valor 3D barato
    r = np.random.default_rng(s); out = 0; amp = 1
    for o in range(3): D = r.normal(size=(6, 3)) * f * (2 ** o); ph = r.uniform(0, 6.28, 6); out = out + amp * np.sin(P @ D.T + ph).mean(-1); amp *= .55
    return out
ctx = dict(P=I[..., :3], N=I[..., 3:6], ao=I[..., 6], lip=I[..., 7], isl=I[..., 8] > .5, eye=(eR, eL), er=er, ab=(c.ab['R'], c.ab['L']), noise=noise, rng=rng, TX=S4)
col, rug = ST['piel'](ctx)
def dil(img, mk):   # relleno fuera de las islas
    ix = distance_transform_edt(~mk, return_distances=False, return_indices=True); return img[ix[0], ix[1]]
base = np.zeros((S4, S4, 3)); base[:] = dil(col, MK); R_ = dil(rug[..., None], MK)[..., 0]
def tile(k, f, rg):
    x, y, w, h = [int(round(v * S4)) for v in FT[k]]; v, u = np.mgrid[0:h, 0:w]; base[y:y + h, x:x + w] = np.clip(f((u + .5) / w, (v + .5) / h), 0, 1); R_[y:y + h, x:x + w] = rg
hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
tile('ojo', ST['ojo'], .16); tile('diente', lambda u, v: hx('#f6f1e6') * (1 - .18 * v[..., None]), .25); tile('lengua', lambda u, v: hx('#c24f58') * (1 - .25 * np.exp(-((u - .5) / .06) ** 2) - .3 * v ** 3)[..., None], .85)
wv = lambda u, v: (.88 + .12 * np.sin(u * 95) * np.sin(v * 170))
tile('cinta', lambda u, v: hx(ST['cinta']) * wv(u, v)[..., None] * (1 - .25 * (np.abs(u - .5) > .42))[..., None], .75); tile('hebilla', lambda u, v: np.broadcast_to(hx('#20232b'), (*u.shape, 3)), .35); tile('claro', lambda u, v: hx(ST.get('claro', '#efe6d8')) * (.80 + .22 * (np.sin(u * 60 + 3 * np.sin(v * 5)) * .5 + .5))[..., None] * (1 - .30 * (1 - v))[..., None], .8); tile('pelo', lambda u, v: hx(ST['pelo']) * (.75 + .5 * (np.sin(u * 70 + 3 * np.sin(v * 5)) * .5 + .5) * .7)[..., None], .55)
if 'oreja' in ST: tile('oreja', ST['oreja'], .8)
srgb = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
def png(im): b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()
FCOL = srgb(base).resize((TX, TX), Image.LANCZOS); fr = np.zeros((S4, S4, 3)); fr[..., 1] = R_; FORM = srgb(fr).resize((512, 512), Image.BOX)
# ---------------------------------------------------------------- malla de la cara para el juego
def mixta():   # subdividida solo en ojos, nariz y boca; el resto queda en la malla base (sin grietas: la cara vecina toma el punto medio del borde)
    nc = len(np.unique(np.concatenate([np.array(f) for f in hf]))); q = T.reshape(-1, 4, 2, 3); ql = L.reshape(-1, 4, 2, 3); cen = P[T].mean(1).reshape(-1, 8, 3).mean(1); assert len(q) == len(hf)
    fino = np.zeros(len(q), bool)
    for e in (eR, eL): fino |= np.linalg.norm(cen - e, axis=1) < 1.75 * er
    fino |= ST['fino'](cen); wb = np.array([BW[f].min() for f in hf]) > .3; fino &= ~wb; own = {}; F = []
    for i in range(len(q)):
        cor, uvl = {}, {}
        for s_ in range(4):
            a = [int(x) for x in q[i, s_].ravel()]; b = [int(x) for x in ql[i, s_].ravel()]; uvl.update(zip(a, b)); k = [x for x in a if x < nc][0]; quad = [a[0], a[1], a[2]] + [x for x in a[3:] if x not in a[:3]]; al = [a[0], a[1], a[2], [x for x in a[3:] if x not in a[:3]][0]]
            # orden del cuadrado a partir de los dos triángulos
            t1, t2 = a[:3], a[3:]; x = [v for v in t2 if v not in t1][0]; com = [v for v in t1 if v in t2]; o_ = [v for v in t1 if v not in t2][0]; j = t1.index(o_); cyc = [o_, t1[(j + 1) % 3], x, t1[(j + 2) % 3]]; j = cyc.index(k); cor[k] = (cyc[(j + 1) % 4], cyc[(j - 1) % 4])
        F.append((cor, uvl))
        for k, (n_1, p_1) in cor.items(): own.setdefault(n_1, []).append(i); own.setdefault(p_1, []).append(i)
    TT, LL = [], []
    for i in range(len(q)):
        if fino[i]: TT += q[i].reshape(-1, 3).tolist(); LL += ql[i].reshape(-1, 3).tolist(); continue
        cor, uvl = F[i]; k = next(iter(cor)); po = []
        nxt = {}
        for a, (n1, p1) in cor.items(): nxt[a] = n1
        prv = {p1: a for a, (n1, p1) in cor.items()}
        for _ in range(4):
            po.append(k); m = nxt[k]
            if any(fino[j] for j in own[m]): po.append(m)
            k = prv[m]
        st = 1 if len(po) > 4 and po[1] >= nc else 0; po = po[st:] + po[:st]
        for j in range(1, len(po) - 1): t = [po[0], po[j], po[j + 1]]; TT.append(t); LL.append([uvl[v] for v in t])
    return np.array(TT), np.array(LL)
if ALTA: gT, gL = mixta(); gP, gUV, gMO, gA = P, UVF, MO, ao
else:
    gP, gT, gL, uv, gMO = meshes(0); _, inv2 = np.unique(np.round(uv * 1e5).astype(int), axis=0, return_inverse=True); inv2 = inv2.ravel()
    e2 = np.concatenate([inv2[gL[:, [0, 1]]], inv2[gL[:, [1, 2]]]]); m2 = inv2.max() + 1; c2 = connected_components(coo_matrix((np.ones(len(e2)), (e2[:, 0], e2[:, 1])), shape=(m2, m2)), directed=False)[1][inv2]
    tr = cKDTree(UV); cm = comp[tr.query(uv)[1]]; gUV = remap(uv, cm); gA = ao[cKDTree(P).query(gP)[1]]
gN = glb.normals(gP, gT)
def alisa():   # sombreado parejo en sienes, frente y mejillas: se suavizan las normales y la sombra (no la forma), sin tocar párpados, nariz ni boca
    global gN, gA
    e = np.unique(np.sort(np.concatenate([gT[:, [0, 1]], gT[:, [1, 2]], gT[:, [2, 0]]]), 1), axis=0); dg = np.maximum(np.bincount(e.ravel(), minlength=len(gP)), 1); r = np.minimum(np.linalg.norm(gP - eR, axis=1), np.linalg.norm(gP - eL, axis=1)) / er; w = ss(1.25, 1.6, r) * ss(.055, .085, np.abs(gP[:, 0]) + .05 * ss(ey + .03, ey + .06, gP[:, 1])) * .7
    for _ in range(10 if ALTA else 4):
        for q, A in ((0, gN), (1, gA)): B_ = np.zeros_like(A); np.add.at(B_, e[:, 0], A[e[:, 1]]); np.add.at(B_, e[:, 1], A[e[:, 0]]); B_ = B_ / (dg[:, None] if A.ndim > 1 else dg); A += (B_ - A) * (w[:, None] if A.ndim > 1 else w)
    gN = gN / np.linalg.norm(gN, axis=1, keepdims=True)
gA = np.array(gA, float); alisa(); pares = np.c_[gT.ravel(), np.round(gUV[gL.ravel()] * 1e5)].astype(int); u_, i0, iv = np.unique(pares, axis=0, return_index=True, return_inverse=True); vi = gT.ravel()[i0]
in_ = np.isin(np.round(gUV[gL.ravel()][i0] * 1e5).astype(int)[:, 1], []) | ((gUV[gL.ravel()][i0][:, 1] > .75) & (np.abs(gP[vi][:, 0]) < .075) & (gP[vi][:, 1] > ST['menton'][1] - .02) & (gP[vi][:, 1] < ey - .06) & (gP[vi][:, 2] < -.03))    # interior de la boca: más oscuro mientras más adentro
A0 = np.where(in_, np.clip(.62 - 6 * (gP[vi][:, 2] - gP[vi][in_][:, 2].min()), .18, .6), gA[vi])
parts = [dict(P=gP[vi], N=gN[vi], UV=gUV[gL.ravel()][i0], T=iv.reshape(-1, 3), A=A0, M={k: d[vi] for k, d in gMO.items()})]
def add(m, M, A=None, N=None): parts.append(dict(P=m['P'], N=glb.normals(m['P'], m['T']) if N is None else N, UV=m['UV'], T=m['T'], A=np.ones(len(m['P'])) if A is None else A, M=M))
def helper(g, k, off=0, dt=0):
    ids = idx(g); rem = -np.ones(len(B), int); rem[ids] = np.arange(len(ids)); t = np.array([t for f in G[g] for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]); p = ST['post'](B)[ids] + off; p = p * [.84, 1, 1] + [0, 0, .003] if 'lower' in g else p; lo, hi = p.min(0), p.max(0); f = (p - lo) / (hi - lo)
    return dict(P=p, UV=ft(k, f[:, 0], (1 - f[:, 2]) if k == 'lengua' else f[:, 1]), T=rem[t]), {n: ST['post'](c.expr(e), n)[ids] - ST['post'](B)[ids] for n, e in X.items() if n == 'op'}, f
for g, k in (('helper-upper-teeth', 'diente'), ('helper-lower-teeth', 'diente'), ('helper-tongue', 'lengua')):
    m, M, f = helper(g, k, np.array(ST['dientes'].get(g, [0, 0, 0])));
    if k == 'lengua' and 'to' in ST: M['to'] = ST['to'](m['P'], f)
    add(m, M, np.full(len(m['P']), .80 if k == 'diente' else .62))
KD = cKDTree(P)
def pega(p, kk=6): d, i = KD.query(p, k=kk); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); return {k: (D[i] * w[..., None]).sum(1) for k, D in MO.items()}
def fuera(p, g):   # empuja el punto hacia afuera de la piel
    l, n, _, d = bs.find_nearest(Vector(p)); l, n = np.array(l), np.array(n); h = (p - l) @ n; return p + n * max(0, g - h) if d < .06 else p
def frente(x, y):   # punto y normal de la piel vista de frente
    h = bs.ray_cast(Vector((x, y, -.6)), Vector((0, 0, 1)), 1); return np.array(h[0]), np.array(h[1]) * (-1 if h[1].z > 0 else 1)
def pestana(k):   # línea de pestañas: una cinta fina en el borde del párpado de arriba
    B_, U_, L_ = c.ab[k]; e = c.eye[k]; sg = np.sign(e[0]); ok = np.nonzero(U_ - L_ > .12)[0]; n = 17 if ALTA else 9; be = np.linspace(B_[ok[0]], B_[ok[-1]], n); a = np.interp(be, B_, U_) + .015; d = np.stack([np.sin(be) * np.cos(a), np.sin(a), -np.cos(be) * np.cos(a)], -1); t = (be - be[0]) / (be[-1] - be[0]); t = t if sg > 0 else 1 - t
    p = e + d * er * (1.10 + .05 * t)[:, None] + np.array([sg, .5, 0]) * (er * .10 * ss(.6, 1, t))[:, None]; return E.tube(p, .0026 * ST.get('pest', 1), .0011, d * 0 + [0, .8, -.6], 'pelo', 5, True, (0, 1), .25 + .75 * np.sin(np.clip(t * .75 + .12, 0, 1) * np.pi))
for k in 'RL':
    m = pestana(k); m['UV'] = ft('hebilla', np.full(len(m['P']), .5), np.full(len(m['P']), .5)); add(m, pega(m['P'], 4))
for m in ST['correa'](fuera, ft): add(m, pega(m['P']))
for m, M in ST.get('extra', lambda *a: [])(fuera, frente, ft, pega): add(m, M)
for m in ST.get('cejas', lambda *a: [])(frente, ft): add(m, {k: (v * 0 + v.mean(0) if k[:2] in ('hb', 'bl') else v) for k, v in pega(m['P']).items()})     # con el párpado la ceja se mueve entera, sin deformarse
names = list(X) + (['to'] if 'to' in ST else []) + ST.get('mas', []); o = 0; FP = dict(P=[], N=[], UV=[], T=[], A=[]); FM = {k: [] for k in names}
for p in parts:
    for k in ('P', 'N', 'UV', 'A'): FP[k].append(p[k])
    FP['T'].append(p['T'] + o); o += len(p['P'])
    for k in names: FM[k].append(p['M'].get(k, np.zeros_like(p['P'])))
FP = {k: np.concatenate(v) for k, v in FP.items()}; FM = {k: np.concatenate(v) for k, v in FM.items()}
# ---------------------------------------------------------------- ojos: esfera con el polo hacia adelante y una córnea apenas abultada
def ojo(e):
    nr, ns = (18, 32) if ALTA else (11, 20); a = np.linspace(0, np.pi * .62, nr); b = np.linspace(0, 2 * np.pi, ns + 1); R = er * (1 + .05 * np.exp(-(a / .42) ** 4)); p = np.stack([R[:, None] * np.sin(a)[:, None] * np.cos(b)[None], R[:, None] * np.sin(a)[:, None] * np.sin(b)[None], -R[:, None] * np.cos(a)[:, None] * np.ones_like(b)[None]], -1)
    r = (a / (np.pi * .62))[:, None]; m = E.grid(p, ft('ojo', (.5 + .5 * r * np.cos(b)[None]).ravel(), (.5 - .5 * r * np.sin(b)[None]).ravel(), 0).reshape(nr, ns + 1, 2)); n = m['P'] / np.linalg.norm(m['P'], axis=1, keepdims=True); f = np.cross(m['P'][m['T'][:, 1]] - m['P'][m['T'][:, 0]], m['P'][m['T'][:, 2]] - m['P'][m['T'][:, 0]]); fl = ((f * n[m['T'][:, 0]]).sum(1).sum() < 0)
    return m['P'] + e, n, m['UV'], m['T'][:, ::-1] if fl else m['T']
GC, GR = ST['atlas'](1024 if ALTA else 512); gr = np.zeros((*GR.shape, 3)); gr[..., 1] = GR
aoc = lambda a, t: 1 - (1 - np.array(t)) * (1 - a)[:, None]    # la sombra de contacto se tiñe (cálida en la piel)
HD = [0, 1.54, 0]; M_ = lambda t, r, ds=False: dict(name=t, doubleSided=ds, pbrMetallicRoughness=dict(baseColorTexture=dict(index=r[0]), metallicRoughnessTexture=dict(index=r[1]), metallicFactor=0, roughnessFactor=1))
me = [dict(name='head', at=HD, P=H['P'], N=HN, UV=H['UV'], T=H['T'], C=aoc(np.clip(Hao * 1.15, 0, 1), [.16, .18, .24]), mat=0), dict(name='face', at=HD, P=FP['P'], N=FP['N'], UV=FP['UV'], T=FP['T'], C=aoc(np.clip(FP['A'] * 1.12, 0, 1), ST['sombra']), mat=1, morph=FM)]
for k, e in (('eyeR', eR), ('eyeL', eL)): p, n, uv, t = ojo(e); d = (p - e) / er; me.append(dict(name=k, at=e, P=p, N=n, UV=uv, T=t, C=np.repeat((1 - .45 * ss(.35, .95, d[:, 1]) - .15 * ss(.6, 1, np.abs(d[:, 0])))[:, None], 3, 1), mat=1))
glb.write(OUT, me, [M_('equipo', (0, 1), True), M_('cara', (2, 3), True)], [('image/png', png(srgb(GC))), ('image/png', png(srgb(gr).resize((256, 256), Image.BOX))), ('image/png', png(FCOL)), ('image/png', png(FORM))])
if os.environ.get('VER'): FCOL.save(OUT + '.cara.png'); srgb(GC).save(OUT + '.equipo.png')
print('tris cara', len(FP['T']), 'equipo', len(H['T']), 'verts cara', len(FP['P']), 'kb', os.path.getsize(OUT) >> 10)
