"""python arma.py a [render expr1,expr2] -> glb/a.glb (cabeza con morphs) + renders"""
import sys, os, math, numpy as np, bpy, cfg, mh; PEST = {}; LISTA = []
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ID = sys.argv[1]; C = cfg.P[ID]; D = dict(np.load(f'build/{ID}.npz')); rng = np.random.default_rng({'a': 3, 'b': 5, 'c': 8, 'd': 12, 'e': 17}[ID]); EX = list(cfg.EXP)
V0, VT, G, GT = mh.base(); g2b = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1); FW = .004   # la cara avanza un poco para quedar donde estaba la del Clásico
sh3 = np.array([0, 0, -FW])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.environ.get('V5U', '../w/v5u.glb'))
for o in list(bpy.data.objects):
    if o.name in ('Icosphere', 'V3_Skin', 'V3_Eye', 'V3_Iris'): bpy.data.objects.remove(o, do_unlink=True)
def limpia(o):
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); vis = set(); kill = []
    for v in bm.verts:
        if v.index in vis: continue
        pila, isla = [v], []; vis.add(v.index)
        while pila:
            q = pila.pop(); isla.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in vis: vis.add(w.index); pila.append(w)
        c = np.mean([w.co[:] for w in isla], 0)
        if abs(c[0]) < .078 and c[1] > .10 and 1.215 < c[2] < 1.34: kill += isla
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); return len(kill)
for n in ('V3_Strap', 'V3_Metal', 'V3_BootStrap', 'V3_GloveSeam'): print('limpia', n, limpia(bpy.data.objects[n]))
def mat(name, col=(1, 1, 1), rough=.5, tex=None, nor=None, ns=1., coat=0, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = tuple((np.array(col, float) ** 2.2).tolist()) + (1,); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .03
    if tex: t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(tex)); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    if nor:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(nor)); t.image.colorspace_settings.name = 'Non-Color'
        n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = ns; nt.links.new(t.outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .35, .2); b.inputs['Subsurface Scale'].default_value = .006
    return m
def obj(name, P, T, m, uv=None, morph=None, vc=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in g2b(P + sh3)], [], [tuple(int(i) for i in t) for t in T]); me.polygons.foreach_set('use_smooth', [True] * len(T))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, float).ravel())
    if vc is not None:
        a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[vc, np.ones(len(vc))].ravel())
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if morph:
        o.shape_key_add(name='Basis')
        for n in EX: k = o.shape_key_add(name=n); k.data.foreach_set('co', g2b(morph[n] + sh3).ravel()); k.value = 0
    o['nuevo'] = 1; return o
def comp(P, T): u, i = np.unique(T, return_inverse=True); return u, i.reshape(-1, T.shape[1])
# cuello: entra en el cuello de la chaqueta nueva (aro: |x|<.066, y de .040 a .172, tope 1.262)
def cuello(Q):
    Q = Q.copy(); s_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); y = -(Q[:, 2] - FW); k = s_(1.330, 1.262, Q[:, 1]) * s_(.165, .115, y)
    x2 = Q[:, 0] * (1 - .22 * k); y2 = np.where(y < .10, .10 - (.10 - y) * (1 - .40 * k), y); b = s_(1.258, 1.225, Q[:, 1]); xm = .056 + .05 * (1 - b); x2 = np.where(b > 0, np.clip(x2, -xm, xm), x2); y2 = np.where(b > 0, np.maximum(y2, .047 - .04 * (1 - b)), y2)
    lo = Q[:, 1] < 1.215; y2 = np.where(lo, np.minimum(y2, .140), y2); Q[:, 0] = x2; Q[:, 2] = FW - y2; return Q
for n in ['base'] + EX: D['S_' + n] = cuello(D['S_' + n])
# piel
T, L, UV = D['T'], D['L'], D['UV']; P = D['S_base']; N = D['N']
def oreja(Q): Q = Q.copy(); a = np.abs(Q[:, 0]); k = np.clip((a - .088) / .01, 0, 1); Q[:, 0] = np.sign(Q[:, 0]) * np.where(a > .088, .088 + (a - .088) * .35, a); return Q   # orejas pegadas: van bajo el casco
MS = mat('Cara', tex=f'tex/{ID}_piel.png', nor=f'tex/{ID}_nor.png', ns=.7, rough=.52, sss=.12)
uvc = UV[L].mean(1); dentro = (uvc[:, 1] < .147) & (uvc[:, 0] > D['BOCA'][0]) & (uvc[:, 0] < D['BOCA'][1])
MB = mat('Boca', (.20, .06, .06), 1.0); next(n for n in MB.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value = 0
# el interior de la boca se mete un poco para no asomar por la mejilla al reír
from scipy.spatial import cKDTree
ub = np.setdiff1d(np.unique(T[dentro]), np.unique(T[~dentro]))
bb = np.intersect1d(np.unique(T[dentro]), np.unique(T[~dentro]))
wb = np.clip(cKDTree(P[bb]).query(P[ub])[0] / .006, 0, 1) if len(bb) else np.ones(len(ub))
for n in ['base'] + EX: Q = D['S_' + n]; Q[ub, 0] *= 1 - .22 * wb; Q[ub, 2] += .004 * wb
P = D['S_base']
for nm, sel, m in (('Cara', ~dentro, MS), ('Boca', dentro, MB)): u_, F_ = comp(None, T[sel]); obj(nm, oreja(P)[u_], F_, m, uv=UV[L][sel].reshape(-1, 2), morph={n: oreja(D['S_' + n])[u_] for n in EX})
# ojos
def ball(c, r):
    nu, nv = 40, 22; V, U, F = [], [], []
    for i in range(nv + 1):
        th = math.pi * .62 * (i / nv) ** .9
        for j in range(nu):
            ph = 2 * math.pi * j / nu; s = math.sin(th); q = np.array([s * math.cos(ph), s * math.sin(ph), -math.cos(th)]); b = 1 + .035 * max(0, 1 - (th / .50) ** 2); V.append(c + q * r * b)
            e = s if th < math.pi / 2 else 1.0; U.append((.5 + .5 * e * math.cos(ph) * .985, .5 + .5 * e * math.sin(ph) * .985))
    for i in range(nv):
        for j in range(nu): a, b_, c_, d = i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j; F += [(a, b_, c_), (a, c_, d)]
    return np.array(V), np.array(U), np.array(F)
ME = mat('Ojo', tex=f'tex/{ID}_ojo.png', rough=.3, coat=.3)
for k, e in enumerate(D['eyes']): V, U, F = ball(e[:3], e[3] * .985); obj('Ojo%d' % k, V, F, ME, uv=U[F].reshape(-1, 2))
# dientes y lengua
tri = lambda fs: np.array([(f[0], f[i], f[i + 1]) for f in fs for i in range(1, len(f) - 1)])
from PIL import Image as Im, ImageDraw as Dr
_im = Im.new('RGB', (1024, 128), (240, 232, 216)); _d = Dr.Draw(_im); _x = 512; _w = [62, 50, 54, 50, 52, 64, 64]; _d.line([(512, 0), (512, 128)], fill=(150, 128, 112), width=4)
for sg in (-1, 1):
    x_ = 512
    for w_ in _w: x_ += sg * w_; _d.line([(x_, 0), (x_, 128)], fill=(150, 128, 112), width=4)
_a = np.asarray(_im, float); _q = np.clip((.30 - np.abs(np.arange(1024) / 1023 - .5)) / .16, .06, 1)[None, :, None]; Im.fromarray((_a * _q).astype(np.uint8)).save('tex/dientes.png'); MT = mat('Dientes', tex='tex/dientes.png', rough=.22, coat=.4); MG = mat('Lengua', (.42, .15, .15), .5)
for g, m in (('helper-upper-teeth', MT), ('helper-lower-teeth', MT), ('helper-tongue', MG)):
    u, F = comp(None, tri(G[g])); Q = D['R_base'][u]; zc = Q[:, 2].max() - .004; U_ = np.c_[.5 + np.arctan2(Q[:, 0], -(Q[:, 2] - zc)) / np.pi * .92, (Q[:, 1] - Q[:, 1].min()) / np.ptp(Q[:, 1])]; o = obj(g, Q, F, m, uv=U_[F].reshape(-1, 2), morph={n: D['R_' + n][u] for n in EX})
# pestañas: pelitos sobre las tiras de MakeHuman
ML = mat('Pestana', (.06, .04, .035), .5)
for g in ('helper-l-eyelashes-1', 'helper-l-eyelashes-2', 'helper-r-eyelashes-1', 'helper-r-eyelashes-2'):
    R = D['R_base']; e = D['eyes'][np.abs(D['eyes'][:, 0] - R[G[g][0][0], 0]).argmin()]; arriba = np.mean([R[i, 1] for f in G[g] for i in f]) > e[1]
    if not arriba: continue
    A = []
    for f in G[g]:   # arista de raíz = la más cercana al ojo
        d = [np.linalg.norm(R[i] - e[:3]) for i in f]; r = sorted(range(4), key=lambda i: d[i])[:2]
        if (r[0] - r[1]) % 4 not in (1, 3): continue
        a, b = min(r), max(r)
        if (b - a) != 1: a, b = b, a
        A.append((f[a], f[b], f[(b + 1) % 4], f[(a - 1) % 4]))
    A = [q for q in A]; W = []
    for q in A:
        for s in np.linspace(.05, .95, 7 if arriba else 4): W.append((q, s + rng.normal(0, .04), rng.uniform(.7, 1.05) * (1.0 if arriba else .55), rng.normal(0, .12)))
    def mk(R, W=W, gr=1., arriba=arriba):
        V = []
        for q, s, l, j in W:
            ro = R[q[0]] * (1 - s) + R[q[1]] * s; ti = R[q[3]] * (1 - s - j) + R[q[2]] * (s + j); d = ti - ro; w = (R[q[1]] - R[q[0]]); w = w / (np.linalg.norm(w) + 1e-9) * .00042 * gr
            up = np.array([0, .0016 if arriba else -.0006, 0]); V += [ro - w, ro + w, ro + d * l * .55 + w * .7, ro + d * l * .55 - w * .7, ro + d * l + up * l]
        return np.array(V)
    PEST[g] = (W, mk); F = np.concatenate([np.array([(0, 1, 2), (0, 2, 3), (3, 2, 4)]) + 5 * i for i in range(len(W))]); obj(g, mk(R), F, ML, morph={n: mk(D['R_' + n]) for n in EX})
# ---- pelo: mechones que salen por debajo del casco
hel = next(o for o in bpy.data.objects if o.name == 'V3_Helmet'); hv = np.array([hel.matrix_world @ v.co for v in hel.data.vertices]); hv = np.stack([hv[:, 0], hv[:, 2], -hv[:, 1]], -1); hel.data.calc_loop_triangles()
bh = BVHTree.FromPolygons([tuple(p) for p in hv], [tuple(t.vertices) for t in hel.data.loop_triangles]); PP = oreja(P) + sh3; bf = BVHTree.FromPolygons([tuple(p) for p in PP], [tuple(int(i) for i in t) for t in T])
pel = np.array(C['pelo'], float) / 255
def mechones(lista, name='Pelo'):
    LISTA.extend(lista)
    if os.environ.get('DUMP'): return
    V, F, K = [], [], []
    for pts, r, tono in lista:
        n = len(pts); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; b0 = len(V)
        for i in range(n):
            loc = bf.find_nearest(Vector(pts[i]))[1]; nn = np.array(loc); s = np.cross(tg[i], nn); s /= np.linalg.norm(s) + 1e-9; u = np.cross(s, tg[i]); w = r * (1 - (i / (n - 1)) ** 2.2 * .94) * (min(1, .15 + i / 3) if ID == 'd' else 1)
            for a, k in ((s, 1.), (u, .45), (-s, 1.), (-u, .3)): V.append(pts[i] + a * w * k); K.append(np.clip(pel * tono * (.80 + .35 * i / (n - 1)), 0, 1) ** 2.2)
        for i in range(n - 1):
            for j in range(4): a, b = b0 + i * 4 + j, b0 + i * 4 + (j + 1) % 4; F += [(a, b, b + 4), (a, b + 4, a + 4)]
    m = mat(name, (1, 1, 1), .48); nt = m.node_tree; vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; nt.links.new(vc.outputs[0], next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    obj(name, np.array(V) - sh3, np.array(F), m, vc=np.array(K))
def sobre(p, lift):   # deja el punto a cierta altura de la piel
    l, n, _, d = bf.find_nearest(Vector(p)); l, n = np.array(l), np.array(n); return l + n * lift
rp = [o for o in bpy.data.objects if o.name in ('V3_Shirt', 'V3_Collar', 'V3_JacketSeam', 'V3_Zipper')]; rv, rt = [], []
for o in rp:
    k = len(rv); rv += [(v.co[0], v.co[2], -v.co[1]) for v in o.data.vertices]; o.data.calc_loop_triangles(); rt += [tuple(i + k for i in t.vertices) for t in o.data.loop_triangles]
br_ = BVHTree.FromPolygons(rv, rt); C['ropa'] = br_
import pelo; pelo.hacer(ID, C, rng, sobre, mechones, PP, D, bh)
# ---- barba: capas finas con alfa
if C['barba'] and not os.environ.get('DUMP'):
    from PIL import Image
    im = np.asarray(Image.open(f'tex/{ID}_bm.png'), np.float32) / 255; h = im.shape[0]; uv = UV[L]; ce = uv.mean(1); val = np.max([im[np.clip(((1 - uv[:, i, 1]) * h).astype(int), 0, h - 1), np.clip((uv[:, i, 0] * h).astype(int), 0, h - 1)] for i in range(3)], 0); ok = val > .02
    u, F = comp(None, T[ok]); vb = np.zeros(len(P)); np.maximum.at(vb, T[ok].ravel(), np.repeat(val[ok], 3)); import barba
    capas = barba.capas(ID, C, im)
    def nrm(Q): a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; f = np.cross(b - a, c - a); n = np.zeros_like(Q); [np.add.at(n, T[:, i], f) for i in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    for k, (fn, alt, corte) in enumerate(capas):
        cap = lambda Q: (Q + (nrm(Q) + np.array([0, -.45, 0])) * alt)[u]
        m = mat('Barba%d' % k, rough=.75, tex=fn); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); t.image = bpy.data.images.load(os.path.abspath(fn), check_existing=True); mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'GREATER_THAN'; mth.inputs[1].default_value = corte; nt.links.new(t.outputs['Alpha'], mth.inputs[0]); nt.links.new(mth.outputs[0], b.inputs['Alpha'])
        obj('Barba%d' % k, cap(P), F, m, uv=uv[ok].reshape(-1, 2), morph={n: cap(D['S_' + n]) for n in EX})
if not os.environ.get('DUMP'):
    # ---- exportar solo la cabeza
    os.makedirs('glb', exist_ok=True); bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects: o.select_set(bool(o.get('nuevo')))
    bpy.ops.export_scene.gltf(filepath=f'glb/{ID}.glb', export_format='GLB', use_selection=True, export_morph=True, export_morph_normal=True, export_animations=False, export_yup=True, export_image_format='JPEG' if not C['barba'] else 'AUTO')
    # ropa del Clásico sin la cara vieja, para las capturas en el juego
    if ID == 'a':
        bpy.ops.object.select_all(action='DESELECT')
        for o in bpy.data.objects: o.select_set(o.type == 'ARMATURE' or o.name.startswith('V3_'))
        bpy.ops.export_scene.gltf(filepath='glb/ropa.glb', export_format='GLB', use_selection=True, export_skins=True, export_animations=False, export_yup=True)
    print(ID, 'GLB', os.path.getsize(f'glb/{ID}.glb') // 1024, 'KB', sum(len(o.data.polygons) for o in bpy.data.objects if o.get('nuevo')))
    if len(sys.argv) > 2: import render; render.go(ID, sys.argv[2].split(','))
