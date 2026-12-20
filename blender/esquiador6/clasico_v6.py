"""Esquiador v6 'Clásico' (hoja ref_clasico_v6b): rehace la forma y el diseño sobre el v3a antes del pipeline de bake de esquiador5.
Cambios: antiparras subidas sobre el casco, casco azul mate, capucha tras la cabeza, chaqueta naranja pareja (hombros iguales),
franja blanca en el pecho, franja celeste en el pantalón, guantes rojos, botas blanco/negro.
Uso: blender -b --factory-startup -P clasico_v6.py -- <skier_v3a.glb> <salida.glb> [paso1|render <carpeta>]
"""
import math, os, sys
import bmesh, bpy
import numpy as np
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = os.path.abspath(A[0]), os.path.abspath(A[1])
MODO = A[2] if len(A) > 2 else 'build'
GOG_DZ = float(os.environ.get('GOG_DZ', 0.062)); GOG_DY = float(os.environ.get('GOG_DY', 0.045)); GOG_ROT = float(os.environ.get('GOG_ROT', 12))

def srgb(h):
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

COL = dict(Shirt=srgb(0xff5a14), JacketSeam=srgb(0xff5a14), Collar=srgb(0xff5a14), Helmet=srgb(0x153c8c), HelmetRidge=srgb(0x163a8a),
           Vent=srgb(0x0e2656), GoggleFrame=srgb(0x1a1a1c), Gloves=srgb(0xc4161c), GloveSeam=srgb(0x161616), Pants=srgb(0x0e1a3a),
           PantSeam=srgb(0x4aa8e8), PantCuff=srgb(0x0a1226), Zipper=srgb(0xf4f4f2), Strap=srgb(0x141414), Boots=srgb(0xe9ecef),
           BootSole=srgb(0x101012), BootStrap=srgb(0x141416), Metal=srgb(0x8a929c), Skin=srgb(0xe6b49a))

def cargar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    for o in list(bpy.data.objects):
        if o.name == 'Icosphere': bpy.data.objects.remove(o, do_unlink=True)
    return {o.name[3:]: o for o in bpy.data.objects if o.type == 'MESH'}

def co(me):
    a = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(np.float64)
def setco(me, a):
    me.vertices.foreach_set('co', a.astype(np.float32).ravel()); me.update()

HEL_P = np.array([0.0, 0.12, 1.38])
GOG_S = float(os.environ.get('GOG_S', 1.0)); GOG_SX = float(os.environ.get('GOG_SX', 0.86))   # las antiparras conservan su tamaño (antes crecían con el casco y quedaban más anchas que la cara)
def mover_antiparras(M):
    piv = np.array([0, 0.14, 1.37]); r = math.radians(GOG_ROT)
    R = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    tg = lambda p: ((p - HEL_P) * np.array([GOG_SX, 1.0, 1.0]) * GOG_S + HEL_P - piv) @ R.T + piv + np.array([0, GOG_DY, GOG_DZ])
    for nm in ('GoggleFrame', 'GoggleLens'):
        me = M[nm].data; p = co(me); setco(me, tg(p))
    # correa de las antiparras (vive dentro de Strap y Metal: vértices altos, de la cabeza)
    me = M['Metal'].data; p = co(me); m = (p[:, 2] > 1.28) & (np.abs(p[:, 0]) < 0.14) & (p[:, 1] > -0.05)
    p[m] = tg(p[m]); setco(me, p)
    me = M['Strap'].data; p = co(me); m = p[:, 2] > 1.27
    p[m] = tg(p[m]); setco(me, p)
    # los herrajes laterales de la correa quedaban sueltos fuera del casco nuevo (alitas negras junto a las sienes): se quitan
    for nm in ('Strap', 'Metal'):
        me = M[nm].data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 1.34 and abs(f.calc_center_median().x) > 0.092 and f.calc_center_median().y > -0.02], context='FACES')
        bm.to_mesh(me); bm.free()

# ---------- casco nuevo: cúpula que sigue la cabeza (borde más alto en la frente y bajo en la nuca), con grosor y borde ----------
HC = dict(ax=float(os.environ.get('HC_AX', 0.106)), byf=float(os.environ.get('HC_BYF', 0.128)), byb=float(os.environ.get('HC_BYB', 0.122)),
          cy=0.135, zt=float(os.environ.get('HC_ZT', 1.522)), zs=float(os.environ.get('HC_ZS', 1.335)), zf=float(os.environ.get('HC_ZF', 1.412)), zb=float(os.environ.get('HC_ZB', 1.318)))
def casco_pt(th, v, off=0.0):
    """punto de la cúpula: th = ángulo (0 = frente, +x = lado), v = 0 borde .. 1 coronilla"""
    c, s_ = math.cos(th), math.sin(th)
    zr = HC['zs'] + (HC['zf'] - HC['zs']) * max(0, c) ** 1.6 + (HC['zb'] - HC['zs']) * max(0, -c) ** 1.6
    ph = v * math.pi / 2; rho = math.cos(ph) ** 0.8
    by = HC['byf'] if c >= 0 else HC['byb']
    # superelipse: lados más rectos que una elipse
    n = 2.5; k = (abs(c) ** n + abs(s_) ** n) ** (1 / n) if (abs(c) + abs(s_)) > 0 else 1
    x = HC['ax'] * s_ / k * rho + off * s_; y = HC['cy'] + by * c / k * rho + off * c
    z = zr + (HC['zt'] - zr) * math.sin(ph) ** 0.9 + off * math.sin(ph)
    return (x, y, z)

def rehacer_casco(M):
    NU, NV = 48, 16
    bm = bmesh.new(); T = 0.013
    out = [[None] * NU for _ in range(NV + 1)]; inn = [[None] * NU for _ in range(NV + 1)]
    for j in range(NV + 1):
        v = j / NV
        for i in range(NU):
            th = 2 * math.pi * i / NU
            if j == NV and i > 0: out[j][i] = out[j][0]; inn[j][i] = inn[j][0]; continue
            po = casco_pt(th, v); out[j][i] = bm.verts.new(po)
            pi_ = casco_pt(th, v, -T) if j < NV else (po[0], po[1], po[2] - T)
            inn[j][i] = bm.verts.new((pi_[0] * 1.0, pi_[1], pi_[2]))
    for j in range(NV):
        for i in range(NU):
            i2 = (i + 1) % NU
            a, b, c, d = out[j][i], out[j][i2], out[j + 1][i2], out[j + 1][i]
            try: bm.faces.new((a, b, c, d) if j < NV - 1 else (a, b, c))
            except ValueError: pass
            a, b, c, d = inn[j][i], inn[j][i2], inn[j + 1][i2], inn[j + 1][i]
            try: bm.faces.new((d, c, b, a) if j < NV - 1 else (c, b, a))
            except ValueError: pass
    for i in range(NU):   # borde: une el borde exterior con el interior
        i2 = (i + 1) % NU
        try: bm.faces.new((out[0][i], inn[0][i], inn[0][i2], out[0][i2]))
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = M['Helmet']; me = ob.data
    bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    ob.vertex_groups.clear(); g = ob.vertex_groups.new(name='Head'); g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    if not me.color_attributes: me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
    ca = me.color_attributes[0]; ca.data.foreach_set('color', np.full(len(ca.data) * 4, 0.9, dtype=np.float32)); me.update()
    # cresta y vientos (HelmetRidge / Vent) sobre la cúpula nueva
    def tira(th0, th1, v0, v1, off, nu=10, nv=8):
        verts = [[bm2.verts.new(casco_pt(th0 + (th1 - th0) * i / nu, v0 + (v1 - v0) * j / nv, off)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu): bm2.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    for nm in ('HelmetRidge', 'Vent'):
        bm2 = bmesh.new()
        if nm == 'HelmetRidge':
            for sg in (0, math.pi):   # cresta de frente a nuca (dos mitades, tira angosta)
                for k in range(-1, 2, 2): pass
            th_w = 0.07
            tira(-th_w, th_w, 0.30, 0.995, 0.0045, 3, 12); tira(math.pi - th_w, math.pi + th_w, 0.30, 0.995, 0.0045, 3, 12)
            tira(0, 2 * math.pi - 1e-6, 0.0, 0.07, 0.0035, 48, 2)   # banda del borde
        else:
            for sd in (1, -1):
                for t0 in (0.75, 1.05, 1.35, 1.65, 1.95):   # 5 ranuras por lado
                    th = t0 if sd > 0 else 2 * math.pi - t0
                    tira(th - 0.09, th + 0.09, 0.45, 0.78, 0.0035, 3, 4)
        me2 = M[nm].data; bmesh.ops.recalc_face_normals(bm2, faces=list(bm2.faces)); bm2.to_mesh(me2); bm2.free()
        o2 = M[nm]; o2.vertex_groups.clear(); g2 = o2.vertex_groups.new(name='Head'); g2.add(list(range(len(me2.vertices))), 1.0, 'REPLACE')
        for pl in me2.polygons: pl.use_smooth = True
        if not me2.color_attributes: me2.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        ca2 = me2.color_attributes[0]; ca2.data.foreach_set('color', np.full(len(ca2.data) * 4, 0.9, dtype=np.float32)); me2.update()

def pesos(o, nombres_w):
    for n in nombres_w:
        if n not in o.vertex_groups: o.vertex_groups.new(name=n)

def quitar_aro(M):
    me = M['Vent'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > 0.17 or (f.calc_center_median().z < 1.415 and f.calc_center_median().y > 0.1)], context='FACES')   # sin la lengüeta oscura del frente (parecía una visera bajo las antiparras)
    bm.to_mesh(me); bm.free()


def recortar_cintura(M, zmax=0.80):
    # la parte alta del pantalón queda dentro de la chaqueta: se quita para que el horneado no pinte manchas oscuras en el bajo de la chaqueta
    for nm in ('Pants', 'PantSeam'):
        me = M[nm].data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > zmax], context='FACES')
        bm.to_mesh(me); bm.free()

def suavizar_asiento(M, iters=int(os.environ.get('SEAT_IT', 220)), infl=float(os.environ.get('SEAT_INFL', 0.0))):
    # glúteos: el pantalón terminaba en un escalón plano y colgaba como bolsa; se suaviza atrás (Laplaciano soldado) y se redondea un poco hacia fuera
    me = M['Pants'].data; p = co(me)
    key = {}; ids = np.empty(len(p), dtype=np.int64)
    for i, k in enumerate(map(tuple, np.round(p * 2e3).astype(np.int64))): ids[i] = key.setdefault(k, len(key))
    m = len(key); ed = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    a, b = ids[ed[:, 0]], ids[ed[:, 1]]
    pos = np.zeros((m, 3)); pos[ids] = p
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    w = sm((pos[:, 2] - 0.56) / 0.10) * sm((0.74 - pos[:, 2]) / -0.01 + 0)  # placeholder, se redefine abajo
    w = sm((pos[:, 2] - 0.46) / 0.12) * (1 - sm((pos[:, 2] - 0.78) / 0.04))   # llega hasta el muslo: asiento y piernas se funden
    w *= sm((0.12 - pos[:, 1]) / 0.08)                                        # solo atrás (y negativa = espalda)
    w *= sm((0.17 - np.abs(pos[:, 0])) / 0.05 + 0.5)                          # no tocar el lado exterior de las piernas
    for _ in range(iters):
        s_ = np.zeros((m, 3)); c = np.zeros(m)
        np.add.at(s_, a, pos[b]); np.add.at(c, a, 1); np.add.at(s_, b, pos[a]); np.add.at(c, b, 1)
        pos += (s_ / np.maximum(c, 1)[:, None] - pos) * (0.55 * w)[:, None]
    pos[:, 1] -= infl * w * sm((pos[:, 2] - 0.60) / 0.06)                     # un poco más de volumen atrás
    setco(me, pos[ids])
    rampa_gluteo(M)

def rampa_gluteo(M, z0=0.57, z1=0.76):
    # el glúteo salía como una repisa (9 cm de salto en 4 cm de alto): la espalda del pantalón sigue una curva suave del muslo a la cadera
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    p = co(M['Pants'].data); sel = np.abs(p[:, 0]) < 0.25
    def back(z):
        m = sel & (np.abs(p[:, 2] - z) < 0.012); return p[m, 1].min() if m.sum() else None
    b0, b1 = back(z0), back(z1)
    if b0 is None or b1 is None: return
    zs = np.arange(0.50, 0.80, 0.01); cur = {round(z, 2): back(z) for z in zs}
    me = M['PantSeam'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < 0.10 and 0.50 < f.calc_center_median().z < 0.80 and abs(f.calc_center_median().x) < 0.22], context='FACES')   # sin costuras sueltas bajo el glúteo
    bm.to_mesh(me); bm.free()
    for nm in ('Pants',):
        me = M[nm].data; q = co(me)
        for i, v in enumerate(q):
            z = v[2]
            if z < z0 - 0.04 or z > z1 + 0.02: continue
            c = cur.get(round(float(np.clip(z, 0.5, 0.79)), 2))
            if c is None: continue
            tgt = b0 + (b1 - b0) * sm((z - z0) / (z1 - z0))
            wb = sm((0.10 - (v[1] - c)) / 0.10)   # solo lo que está cerca de la espalda de ese nivel
            q[i, 1] += (tgt - c) * wb
        setco(me, q)

def _lap(me, wfun, iters, f=0.6, borde=True):
    p = co(me); key = {}; ids = np.empty(len(p), dtype=np.int64)
    for i, k in enumerate(map(tuple, np.round(p * 2e3).astype(np.int64))): ids[i] = key.setdefault(k, len(key))
    m = len(key); ed = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    a, b = ids[ed[:, 0]], ids[ed[:, 1]]; pos = np.zeros((m, 3)); pos[ids] = p; w = wfun(pos)
    if borde:   # los bordes abiertos no se mueven (si se encogen, entre las piezas asoma el interior oscuro)
        cnt = {}
        for e in me.edges:
            k = tuple(sorted((ids[e.vertices[0]], ids[e.vertices[1]]))); cnt[k] = cnt.get(k, 0)
        fc = {}
        for pl in me.polygons:
            vs = [ids[v] for v in pl.vertices]
            for i in range(len(vs)):
                k = tuple(sorted((vs[i], vs[(i + 1) % len(vs)]))); fc[k] = fc.get(k, 0) + 1
        for k, n in fc.items():
            if n == 1: w[k[0]] = 0; w[k[1]] = 0
        for _ in range(3):   # y un par de anillos más, con rampa
            pass
    for _ in range(iters):
        s_ = np.zeros((m, 3)); c = np.zeros(m)
        np.add.at(s_, a, pos[b]); np.add.at(c, a, 1); np.add.at(s_, b, pos[a]); np.add.at(c, b, 1)
        pos += (s_ / np.maximum(c, 1)[:, None] - pos) * (f * w)[:, None]
    setco(me, pos[ids])

def espalda_lisa(M, iters=int(os.environ.get('BACK_IT', 120))):
    # espalda y hombros arrugados: se suavizan Shirt y JacketSeam fuera del pecho (donde van cierre y bolsillos)
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    wf = lambda P: sm((0.10 - P[:, 1]) / 0.08) * sm((P[:, 2] - 0.80) / 0.04) * (1 - sm((P[:, 2] - 1.31) / 0.03)) * np.maximum(sm((0.34 - np.abs(P[:, 0])) / 0.04), sm((np.abs(P[:, 0]) - 0.28) / 0.05) * sm((P[:, 2] - 0.78) / 0.04))
    _lap(M['Shirt'].data, wf, iters); _lap(M['JacketSeam'].data, wf, iters)
    me = M['JacketSeam'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().y < -0.02 and 0.80 < f.calc_center_median().z < 1.30 and abs(f.calc_center_median().x) < 0.55) or (f.calc_center_median().y < 0.10 and f.calc_center_median().z > 1.0)], context='FACES')   # costuras de la espalda baja
    bm.to_mesh(me); bm.free()

def _suave(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def bajo_chaqueta(M):
    """9: el bajo de la chaqueta quedaba metido dentro del trasero (como si no hubiera trasero): se empuja hacia fuera hasta caer sobre el volumen del pantalón"""
    bvh, bmj = _union_bvh(M, ('Pants',)); bmj.free()
    for nm in ('Shirt', 'JacketSeam', 'Zipper'):
        if nm not in M: continue
        me = M[nm].data; p = co(me); ch = 0
        for i in range(len(p)):
            x, y, z = p[i]
            if not (0.70 < z < 1.02) or y > 0.06: continue
            w = float(_suave((z - 0.70) / 0.08) * (1 - _suave((z - 0.92) / 0.10)))
            if w < 0.01: continue
            h = bvh.ray_cast(Vector((x, 0.2, min(z, 0.78))), Vector((0, -1, 0)), 0.6)
            if h[0] is None: continue
            ty = h[0].y - 0.016
            if y > ty: p[i, 1] = y + (ty - y) * w; ch += 1
        setco(me, p); print('BAJO', nm, ch)

def _union_bvh(M, nombres=('Shirt', 'JacketSeam', 'Collar')):
    from mathutils.bvhtree import BVHTree
    bmj = bmesh.new()
    for nm in nombres: bmj.from_mesh(M[nm].data)
    return BVHTree.FromBMesh(bmj), bmj

def _pesos_de(M, o, src_nm='JacketSeam'):
    from mathutils import kdtree
    src = M[src_nm]; kd = kdtree.KDTree(len(src.data.vertices))
    for i, v in enumerate(src.data.vertices): kd.insert(v.co, i)
    kd.balance()
    sgn = {g.index: g.name for g in src.vertex_groups}
    for g in src.vertex_groups: o.vertex_groups.new(name=g.name)
    for v in o.data.vertices:
        _, idx, _ = kd.find(v.co)
        for ge in src.data.vertices[idx].groups: o.vertex_groups[sgn[ge.group]].add([v.index], ge.weight, 'REPLACE')

YC = Vector((0.0, 0.04, 1.10))
YUGO_A = float(os.environ.get('YUGO_A', 148)); YUGO_B0 = float(os.environ.get('YUGO_B0', -3)); YUGO_B1 = float(os.environ.get('YUGO_B1', 60))
def yugo(M):
    """hombros y espalda alta: la chaqueta tenía capas rotas y escalones; se lanza una malla de rayos desde el centro del torso, se toma lo más exterior,
    se cierra y se alisa, y se coloca una piel nueva y lisa sobre toda la zona (lo de abajo queda tapado)"""
    from scipy import ndimage
    Z0 = float(os.environ.get('YUGO_ZCUT', 1.10))
    for nm in ('Shirt', 'JacketSeam', 'Collar'):   # fuera los pedazos sueltos de hombros y nuca: la piel nueva los reemplaza
        me = M[nm].data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: c.z > Z0 and ((abs(c.x) > 0.09) or (c.y < 0.035)))(f.calc_center_median())], context='FACES')
        bm.to_mesh(me); bm.free()
    bvh, bmj = _union_bvh(M)
    NA, NB = 72, 42
    al = np.radians(np.linspace(-YUGO_A, YUGO_A, NA)); be = np.radians(np.linspace(YUGO_B0, YUGO_B1, NB))
    R = np.full((NB, NA), np.nan); D = np.zeros((NB, NA, 3))
    for j, b_ in enumerate(be):
        for i, a_ in enumerate(al):
            d = Vector((math.sin(a_) * math.cos(b_), -math.cos(a_) * math.cos(b_), math.sin(b_))); D[j, i] = d
            h = bvh.ray_cast(YC + d * 0.9, -d, 0.9)
            if h[0] is not None: R[j, i] = (h[0] - YC).length
    bmj.free()
    # huecos: se rellenan con el vecino más cercano
    mk = np.isnan(R); mk0 = mk.copy()
    if mk.any():   # la espalda alta de la chaqueta no tiene malla: se rellena con una membrana lisa (difusión desde los bordes con datos)
        idx = ndimage.distance_transform_edt(mk, return_distances=False, return_indices=True); R = R[tuple(idx)]
        R[NB - 1, mk[NB - 1]] = 0.115   # arriba del todo la superficie es el cuello: el hombro baja hacia él en vez de subir en 'orejas'
        for _ in range(900):
            Rn = (np.roll(R, 1, 0) + np.roll(R, -1, 0) + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 4
            Rn[0] = R[0]; Rn[-1] = R[-1]; Rn[:, 0] = R[:, 0]; Rn[:, -1] = R[:, -1]
            R = np.where(mk, Rn, R)
    Rr = R.copy()
    Rc = ndimage.grey_closing(R, size=(5, 5)); Rs = ndimage.gaussian_filter(Rc, sigma=2.2, mode='nearest')
    Rs = np.maximum(Rs, ndimage.gaussian_filter(R, 1.2, mode='nearest'))   # nunca por dentro de la forma suavizada original
    # borde: transición a la superficie real
    yy, xx = np.mgrid[0:NB, 0:NA]; bd = np.minimum.reduce([yy, NB - 1 - yy, xx, NA - 1 - xx]).astype(float)
    w = np.clip(bd / 6.0, 0, 1); w = w * w * (3 - 2 * w)
    Rf = Rs * w + Rr * (1 - w) + 0.0035
    bm = bmesh.new(); V = [[bm.verts.new(YC + Vector(D[j, i]) * Rf[j, i]) for i in range(NA)] for j in range(NB)]
    for j in range(NB - 1):
        for i in range(NA - 1):
            if min(Rr[j, i], Rr[j, i + 1], Rr[j + 1, i], Rr[j + 1, i + 1]) < 0.0: continue   # cerca del cuello no se cubre
            bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    # las normales deben mirar hacia afuera del torso
    f0 = bm.faces[len(bm.faces) // 2]
    if f0.normal.dot(f0.calc_center_median() - YC) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new('yugo'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('yugo', me); bpy.context.collection.objects.link(o)
    for p_ in me.polygons: p_.use_smooth = True
    _pesos_de(M, o)
    return o


def cintas(M, bvh, trazos, ancho, off, nombre, src_nm):
    """cintas finas pegadas a la superficie: cada trazo es una lista de puntos (x, z) vistos desde atrás; se proyectan sobre la malla con rayos"""
    bm = bmesh.new()
    for pts in trazos:
        P = []
        for k in range(len(pts) - 1):   # se densifica
            (x0, z0), (x1, z1) = pts[k], pts[k + 1]; n = max(2, int(math.hypot(x1 - x0, z1 - z0) / 0.01))
            for i in range(n): P.append((x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n))
        P.append(pts[-1]); rows = []
        for k, (x, z) in enumerate(P):
            a, b = P[max(0, k - 1)], P[min(len(P) - 1, k + 1)]; tx, tz = b[0] - a[0], b[1] - a[1]; L = math.hypot(tx, tz) or 1
            nx, nz = -tz / L, tx / L; pair = []
            for sg in (-1, 1):
                h = bvh.ray_cast(Vector((x + nx * ancho / 2 * sg, -0.7, z + nz * ancho / 2 * sg)), Vector((0, 1, 0)))
                pair.append(bm.verts.new(h[0] + h[1] * off) if h[0] is not None else None)
            rows.append(pair)
        for k in range(len(rows) - 1):
            q = (rows[k][0], rows[k][1], rows[k + 1][1], rows[k + 1][0])
            if all(q):
                try: bm.faces.new(q)
                except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    _pesos_de(M, o, src_nm)
    for p_ in me.polygons: p_.use_smooth = True
    me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER'); ca = me.color_attributes[0]
    ca.data.foreach_set('color', np.full(len(ca.data) * 4, 1.0, dtype=np.float32)); me.update()
    return o

def lineas_espalda(M):
    """pantalón por detrás: las mismas líneas finas del frente (costura central, línea de asiento y dos en los muslos). La chaqueta y la forma del pantalón no se tocan."""
    bp, bj = _union_bvh(M, ('Pants',)); bj.free()
    asiento = [(-0.19, 0.60), (-0.10, 0.575), (0.0, 0.567), (0.10, 0.575), (0.19, 0.60)]
    return cintas(M, bp, [[(0.0, 0.79), (0.0, 0.567)], asiento, [(-0.105, 0.575), (-0.112, 0.40)], [(0.105, 0.575), (0.112, 0.40)]], 0.0075, 0.0032, 'cinta_pant', 'Pants')


HOOD_Z = float(os.environ.get('HOOD_Z', 1.175)); HOOD_W = float(os.environ.get('HOOD_W', 0.11)); HOOD_D = float(os.environ.get('HOOD_D', 0.05)); HOOD_H = float(os.environ.get('HOOD_H', 0.035))
def capucha(M):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=22, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * HOOD_W, y * HOOD_D - 0.02, z * HOOD_H + HOOD_Z))   # capucha caída: ancha y plana sobre la espalda alta, no un chorizo detrás del cuello
        if v.co.y > 0.04: v.co.y = 0.04 + (v.co.y - 0.04) * 0.2   # la parte de delante queda pegada al cuello
    me = bpy.data.meshes.new('hood'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('hood', me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name='Head'); o.vertex_groups.new(name='Chest')
    for v in me.vertices:
        w = min(1, max(0, (1.27 - v.co.z) / 0.12 + 0.5)); o.vertex_groups['Head'].add([v.index], 0.04, 'REPLACE'); o.vertex_groups['Chest'].add([v.index], 0.96, 'REPLACE')   # casi todo al pecho: con la cabeza el juego la agrandaba y salía como una oreja detrás
    for p in me.polygons: p.use_smooth = True
    return o

CU_RX = float(os.environ.get("CU_RX", 0.064)); CU_RY = float(os.environ.get('CU_RY', 0.072)); CU_Y = float(os.environ.get('CU_Y', 0.10))
CU_PERFIL = [(1.09, 1.95), (1.112, 1.55), (1.134, 1.25), (1.154, 1.08), (1.185, 1.03), (1.212, 1.0)]   # (z, factor del radio): cuello alto que ensancha hacia los hombros
def cuello(M):
    """cuello alto de la chaqueta: anillo cerrado alrededor del cuello que tapa el hueco oscuro de la nuca y une pecho, cuello y casco"""
    bm = bmesh.new(); N = 40; filas = []
    for z, k in CU_PERFIL:
        filas.append([bm.verts.new((CU_RX * k * math.sin(2 * math.pi * i / N), CU_Y + CU_RY * k * math.cos(2 * math.pi * i / N), z)) for i in range(N)])
    for j in range(len(filas) - 1):
        for i in range(N):
            i2 = (i + 1) % N; bm.faces.new((filas[j][i], filas[j][i2], filas[j + 1][i2], filas[j + 1][i]))
    inn = [[bm.verts.new((v.co.x * 0.9, CU_Y + (v.co.y - CU_Y) * 0.9, v.co.z - 0.002)) for v in f] for f in filas]
    for j in range(len(filas) - 1):
        for i in range(N):
            i2 = (i + 1) % N; bm.faces.new((inn[j][i], inn[j + 1][i], inn[j + 1][i2], inn[j][i2]))
    for i in range(N):
        i2 = (i + 1) % N; bm.faces.new((filas[-1][i], filas[-1][i2], inn[-1][i2], inn[-1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new('cuello'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('cuello', me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name='Head'); o.vertex_groups.new(name='Chest')
    for v in me.vertices:
        t = min(1, max(0, (v.co.z - 1.14) / 0.065)); o.vertex_groups['Head'].add([v.index], 0.35 * t, 'REPLACE'); o.vertex_groups['Chest'].add([v.index], 1 - 0.35 * t, 'REPLACE')
    for p in me.polygons: p.use_smooth = True
    return o

def correa_casco(M):
    """la correa de las antiparras da toda la vuelta al casco, pegada a la cúpula (si no, las antiparras se caerían)"""
    bm = bmesh.new(); NU = 56; filas = []
    for v in (0.27, 0.33):
        filas.append([bm.verts.new(casco_pt(2 * math.pi * i / NU, v, 0.0042)) for i in range(NU)])
    for i in range(NU):
        i2 = (i + 1) % NU; bm.faces.new((filas[0][i], filas[0][i2], filas[1][i2], filas[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new('correa'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('correa', me); bpy.context.collection.objects.link(o)
    g = o.vertex_groups.new(name='Head'); g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    for p in me.polygons: p.use_smooth = True
    if not me.color_attributes: me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
    ca = me.color_attributes[0]; ca.data.foreach_set('color', np.full(len(ca.data) * 4, 0.9, dtype=np.float32)); me.update()
    unir(M['Strap'], [o])

def quitar_cuello_viejo(M):
    """el cuello viejo de la chaqueta (abierto atrás, con un hueco) se borra: queda un solo cuello, el nuevo"""
    me = M['Collar'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 1.10 and abs(f.calc_center_median().x) < 0.11], context='FACES')
    bm.to_mesh(me); bm.free()

def igualar_grises(M, h):
    # el gris de detalle (color de vértice) marcaba una banda más oscura en hombros/espalda y la capucha sin gris salía más clara: todo arriba de la cintura queda parejo
    for o in (M['Shirt'], M['JacketSeam'], M['Collar'], h):
        me = o.data
        if not me.color_attributes: me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        ca = me.color_attributes[0]
        c = np.zeros(len(ca.data) * 4, dtype=np.float32); ca.data.foreach_get('color', c); c = c.reshape(-1, 4)
        li = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', li)
        z = co(me)[li, 2]
        k = np.clip((z - 0.92) / 0.08, 0, 1) if o is not h else np.ones(len(z))
        c[:, :3] = c[:, :3] * (1 - k[:, None]) + GRIS_ALTO * k[:, None]; c[:, 3] = 1
        ca.data.foreach_set('color', c.ravel()); me.update()

GRIS_ALTO = float(os.environ.get("GRIS_ALTO", 0.96))
def banda(M, z0, z1, ymin, xmax, nombre):
    src = M['Shirt']; me = src.data.copy(); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    for g in src.vertex_groups: o.vertex_groups.new(name=g.name)
    # copiar pesos
    sg = {g.index: g.name for g in src.vertex_groups}
    for v_src, v_dst in zip(src.data.vertices, me.vertices):
        for ge in v_src.groups: o.vertex_groups[sg[ge.group]].add([v_dst.index], ge.weight, 'REPLACE')
    bm = bmesh.new(); bm.from_mesh(me)
    for zc in (z0, z1):   # cortes rectos: sin ellos el borde de la franja salía dentado
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, zc), plane_no=(0, 0, 1))
    quitar = [f for f in bm.faces if not (z0 <= f.calc_center_median().z <= z1 and f.calc_center_median().y > ymin and abs(f.calc_center_median().x) < xmax)]
    bmesh.ops.delete(bm, geom=quitar, context='FACES')
    for v in bm.verts: v.co += v.normal * 0.0035
    bm.to_mesh(me); bm.free()
    return o

def unir(dest, extras):
    for e in extras: e.select_set(True)
    for s in bpy.context.selected_objects: s.select_set(False)
    for e in extras: e.select_set(True)
    dest.select_set(True); bpy.context.view_layer.objects.active = dest
    bpy.ops.object.join()
    me = dest.data
    for p in me.polygons: p.material_index = 0
    while len(me.materials) > 1: me.materials.pop(index=len(me.materials) - 1)

def colorear(M):
    for nm, c in COL.items():
        o = M.get(nm)
        if not o: continue
        mt = o.data.materials[0]
        bs = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for l in list(bs.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        bs.inputs['Base Color'].default_value = c
        mt.diffuse_color = c

def huesos_extra(M):
    """Fase 3: huesos nuevos para movimiento fluido: Neck (entre pecho y cabeza), ClavicleL/R (hombro sube con el brazo)
    y ForearmTwL/R (la torsión de la muñeca se reparte en el antebrazo, sin 'caramelo' en el puño). Reparte los pesos existentes."""
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = rig.data.edit_bones
    def nuevo(n, h, t, par):
        b = eb.new(n); b.head = Vector(h); b.tail = Vector(t); b.parent = eb[par]; b.use_connect = False; b.use_deform = True; return b
    nuevo('Neck', (0, 0.085, 1.175), (0, 0.098, 1.26), 'Chest')
    nuevo('Torso2', (0, 0.049, 1.076), (0, 0.075, 1.16), 'Spine'); eb['Chest'].parent = eb['Torso2']
    eb['Head'].parent = eb['Neck']
    FA = {}
    for S, sx in (('L', 1), ('R', -1)):
        ua = eb['UpperArm' + S]; fa = eb['Forearm' + S]
        FA[S] = (np.array(fa.head), np.array(fa.tail))
        nuevo('Clavicle' + S, (sx * 0.03, 0.08, 1.19), tuple(ua.head), 'Chest')
        ua.parent = eb['Clavicle' + S]
        mid = (np.array(fa.head) + np.array(fa.tail)) / 2
        nuevo('ForearmTw' + S, tuple(mid), tuple(fa.tail), 'Forearm' + S)
        eh = np.array(fa.head); nuevo('Elbow' + S, tuple(eh), tuple(eh + (np.array(fa.tail) - eh) * 0.3), 'UpperArm' + S)
    bpy.ops.object.mode_set(mode='OBJECT')
    NEW = ['Neck', 'Torso2', 'ClavicleL', 'ClavicleR', 'ForearmTwL', 'ForearmTwR', 'ElbowL', 'ElbowR']
    for o in bpy.data.objects:
        if o.type != 'MESH' or not len(o.vertex_groups): continue
        P = co(o.data); mw = np.array(o.matrix_world); P = P @ mw[:3, :3].T + mw[:3, 3]
        gi = {g.name: g.index for g in o.vertex_groups}
        for n in NEW:
            if n not in gi: gi[n] = o.vertex_groups.new(name=n).index
        nm = {v: k for k, v in gi.items()}
        sel = np.where((P[:, 2] > 1.0) | ((np.abs(P[:, 0]) > 0.15) & (P[:, 2] > 0.8) & (P[:, 2] < 1.3)) | (np.abs(P[:, 0]) > 0.18))[0]
        for vi in sel:
            v = o.data.vertices[int(vi)]; w = {nm[g.group]: g.weight for g in v.groups}
            if not w: continue
            x, y, z = P[vi]; ch = {}
            wC, wH = w.get('Chest', 0), w.get('Head', 0); T = wC + wH
            if T > 0.3 and 1.15 < z < 1.33:
                t = float(_suave((z - 1.17) / 0.13)); f = 0.85 * math.sin(math.pi * float(np.clip((z - 1.17) / 0.13, 0, 1)))
                if f > 0.001:
                    ch['Neck'] = w.get('Neck', 0) + f * T; ch['Chest'] = wC * (1 - f); ch['Head'] = wH * (1 - f); wC = ch['Chest']
            S = 'L' if x > 0 else 'R'
            if wC > 0.05 and 0.05 < abs(x) < 0.22 and 1.0 < z < 1.27:
                f = float(_suave((abs(x) - 0.05) / 0.12) * _suave((z - 1.0) / 0.12)) * 0.75
                if f > 0.001:
                    ch['Clavicle' + S] = f * wC; ch['Chest'] = wC * (1 - f)
            for S2 in 'LR':
                wF = w.get('Forearm' + S2, 0)
                if wF > 0.02:
                    h, t_ = FA[S2]; ax = t_ - h; tt = float(np.dot(P[vi] - h, ax) / np.dot(ax, ax))
                    f = float(_suave((tt - 0.25) / 0.7)) * 0.9
                    if f > 0.001: ch['ForearmTw' + S2] = f * wF; ch['Forearm' + S2] = wF * (1 - f)
            wS, wC2 = w.get('Spine', 0), ch.get('Chest', w.get('Chest', 0))
            if 1.02 < z < 1.16 and wS + wC2 > 0.3:   # banda del torso: parte del peso pasa al hueso intermedio
                f = 0.8 * math.sin(math.pi * float(np.clip((z - 1.02) / 0.14, 0, 1)))
                if f > 0.001: ch['Torso2'] = (wS + wC2) * f; ch['Spine'] = wS * (1 - f); ch['Chest'] = wC2 * (1 - f)
            for S2 in 'LR':   # codo: el hueso auxiliar toma parte del brazo y del antebrazo cerca de la articulación
                h, t_ = FA[S2]; d = np.linalg.norm(P[vi] - h)
                wU, wF = w.get('UpperArm' + S2, 0), ch.get('Forearm' + S2, w.get('Forearm' + S2, 0))
                if d < 0.11 and wU + wF > 0.3:
                    f = 0.75 * float(1 - _suave(d / 0.11))
                    ch['Elbow' + S2] = ch.get('Elbow' + S2, 0) + (wU + wF) * f; ch['UpperArm' + S2] = wU * (1 - f); ch['Forearm' + S2] = wF * (1 - f)
            for k, val in ch.items(): o.vertex_groups[k].add([int(vi)], float(val), 'REPLACE')
    print('HUESOS_EXTRA ok')

def construir():
    M = cargar()
    mover_antiparras(M); quitar_aro(M); rehacer_casco(M); correa_casco(M); bajo_chaqueta(M); recortar_cintura(M); suavizar_asiento(M); espalda_lisa(M)
    yg = yugo(M); unir(M['Shirt'], [yg]); quitar_cuello_viejo(M); h = cuello(M)
    igualar_grises(M, h)
    fr = banda(M, 1.03, 1.047, 0.04, 0.2, 'franja')
    pe = banda(M, 0.79, 0.84, -9, 9, 'tmp_no')   # no se usa
    bpy.data.objects.remove(pe, do_unlink=True)
    bpy.context.view_layer.objects.active = M['Collar']
    cp = lineas_espalda(M)
    unir(M['Collar'], [h]); unir(M['Zipper'], [fr]); unir(M['PantSeam'], [cp])
    colorear(M)
    if not os.environ.get('SIN_HUESOS'): huesos_extra(M)
    # reescribir: juntar quedó con el material del destino
    for o in bpy.data.objects:
        if o.type == 'MESH' and len(o.data.color_attributes) and 'Color' in o.data.color_attributes:
            pass
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type in ('MESH', 'ARMATURE'): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False, export_yup=True, export_vertex_color='ACTIVE')
    print('EXPORTADO', OUT, os.path.getsize(OUT))

def render(carpeta):
    import json, struct
    b = open(SRC, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    FAC = {mm['name']: tuple(mm['pbrMetallicRoughness'].get('baseColorFactor', [.5, .5, .5, 1])) for mm in j['materials']}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0]:
            m = o.data.materials[0]; m.diffuse_color = FAC.get(m.name.split('.')[0], (0.5, 0.5, 0.5, 1))
            if o.name == 'Icosphere': o.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = 600, 900; sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.75, 0.82, 0.9)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.95
    c = Vector((0, 0.1, 0.8)); d = 6
    for nm, ang in (('frente', 0), ('lado', 90), ('atras', 180)):
        a = math.radians(ang); cam.location = c + Vector((math.sin(a) * d, math.cos(a) * d, 0)); 
        cam.rotation_euler = (math.pi / 2, 0, math.radians(180) + a) if False else (Vector(c - cam.location)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(carpeta, f'r_{nm}.png'); bpy.ops.render.render(write_still=True)

if MODO == 'render': render(A[3])
else: construir()
