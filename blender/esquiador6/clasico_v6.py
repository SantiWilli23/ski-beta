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
GOG_DZ = float(os.environ.get('GOG_DZ', 0.066)); GOG_DY = float(os.environ.get('GOG_DY', -0.025)); GOG_ROT = float(os.environ.get('GOG_ROT', 16))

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

HEL_S = np.array([float(x) for x in os.environ.get('HEL_S', '1.20,1.14,1.10').split(',')])   # casco más grande (x, y, z) alrededor de la cabeza
HEL_P = np.array([0.0, 0.12, 1.38]); HEL_DZ = float(os.environ.get('HEL_DZ', 0.012))
def escalar_casco(p):
    return (p - HEL_P) * HEL_S + HEL_P + np.array([0, 0, HEL_DZ])

def mover_antiparras(M):
    piv = np.array([0, 0.14, 1.37]); r = math.radians(GOG_ROT)
    R = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    tg = lambda p: (escalar_casco(p) - piv) @ R.T + piv + np.array([0, GOG_DY, GOG_DZ])   # las antiparras crecen con el casco y se inclinan menos
    for nm in ('GoggleFrame', 'GoggleLens'):
        me = M[nm].data; p = co(me); setco(me, tg(p))
    # correa de las antiparras (vive dentro de Strap y Metal: vértices altos, de la cabeza)
    me = M['Metal'].data; p = co(me); m = (p[:, 2] > 1.28) & (np.abs(p[:, 0]) < 0.14) & (p[:, 1] > -0.05)
    p[m] = tg(p[m]); setco(me, p)
    me = M['Strap'].data; p = co(me); m = p[:, 2] > 1.27
    p[m] = tg(p[m]); setco(me, p)
    for nm in ('Helmet', 'HelmetRidge', 'Vent'):
        me = M[nm].data; setco(me, escalar_casco(co(me)))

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
    deg = np.bincount(np.concatenate([a, b]), minlength=m); w = w * (deg > 0)   # un vértice suelto (sin aristas) no se promedia: se iba al origen y arrastraba piezas pegadas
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

HOOD_Z = float(os.environ.get('HOOD_Z', 1.15)); HOOD_W = float(os.environ.get('HOOD_W', 0.17)); HOOD_D = float(os.environ.get('HOOD_D', 0.05)); HOOD_H = float(os.environ.get('HOOD_H', 0.045))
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

def quitar_cuello_viejo(M):
    me = M['Collar'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if 1.14 < f.calc_center_median().z < 1.33 and abs(f.calc_center_median().x) < 0.14 and -0.09 < f.calc_center_median().y < 0.2], context='FACES')
    bm.to_mesh(me); bm.free()

def suavizar_mangas(M, iters=int(os.environ.get('MANGA_IT', 160))):
    """brazos y hombros lisos: las mangas del escaneo tenían arrugas y bultos; se suaviza la camisa y la capa de costuras (JacketSeam) sigue el mismo desplazamiento, así no queda escalón de color entre ambas"""
    from scipy.spatial import cKDTree
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    wf = lambda P: sm((np.abs(P[:, 0]) - 0.10) / 0.05) * sm((P[:, 2] - 1.0) / 0.07) * (1 - sm((P[:, 2] - 1.3) / 0.03))   # solo el hombro; de ahí para abajo el brazo queda como en la versión restaurada
    A0 = co(M['Shirt'].data); B0 = co(M['JacketSeam'].data)
    _lap(M['Shirt'].data, wf, iters)
    D = co(M['Shirt'].data) - A0
    d, ix = cKDTree(A0).query(B0)
    B = B0 + D[ix] * (d < 0.03)[:, None]
    setco(M['JacketSeam'].data, B)
    C0 = co(M['Collar'].data); d2, i2 = cKDTree(A0).query(C0)
    setco(M['Collar'].data, C0 + D[i2] * (d2 < 0.03)[:, None])   # puños y bordes de mangas siguen a la camisa
    for nm in ('Metal', 'Strap', 'Zipper'):   # la etiqueta del brazo y otros herrajes también siguen a la camisa (si no, quedan como pico)
        Q = co(M[nm].data); dq, iq = cKDTree(A0).query(Q)
        setco(M[nm].data, Q + D[iq] * ((dq < 0.03) & (Q[:, 2] < 1.2) & (np.abs(Q[:, 0]) > 0.1))[:, None])

CIL_K = float(os.environ.get('CIL_K', 0.9))
def cilindrar_brazos(M):
    """brazos largos y cilíndricos con codo marcado: cada manga se acerca a un cilindro alrededor del eje hombro-codo-muñeca (radio mediano por tramo, suavizado). Sin bultos ni arrugas del escaneo."""
    from scipy.spatial import cKDTree
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mw = np.array(rig.matrix_world)
    hd = lambda n: mw[:3, :3] @ np.array(rig.data.bones[n].head_local) + mw[:3, 3]
    A0 = co(M['Shirt'].data); Dtot = np.zeros_like(A0); sel_any = np.zeros(len(A0), bool)
    out = {}
    for S in 'LR':
        pts = np.array([hd('UpperArm' + S), hd('Forearm' + S), hd('Hand' + S)])
        sgn = 1 if pts[0][0] > 0 else -1
        seg = [(pts[0], pts[1]), (pts[1], pts[2])]; ln = [np.linalg.norm(b - a) for a, b in seg]; L = sum(ln)
        def proj(P):
            best = None
            for si, (a, b) in enumerate(seg):
                d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); q = a + t[:, None] * d; r = P - q; dist = np.linalg.norm(r, axis=1)
                u = (sum(ln[:si]) + t * ln[si]) / L
                cand = (dist, u, r, q)
                if best is None: best = [np.array(c) for c in cand]
                else:
                    m = dist < best[0]
                    for k_, c in enumerate(cand): best[k_] = np.where(m[:, None] if c.ndim == 2 else m, c, best[k_])
            return best
        dist, u, r, q = proj(A0)
        sel = (sgn * A0[:, 0] > 0.17) & (dist < 0.16) & (A0[:, 2] < 1.15) & (u > 0.05)
        if sel.sum() < 50: continue
        bins = np.linspace(0.05, 1.0, 19); rad = np.zeros(18)
        for i in range(18):
            mm = sel & (u >= bins[i]) & (u < bins[i + 1])
            rad[i] = np.median(dist[mm]) if mm.sum() > 5 else np.nan
        ok = ~np.isnan(rad); rad = np.interp(np.arange(18), np.where(ok)[0], rad[ok])
        for _ in range(3): rad[1:-1] = 0.25 * rad[:-2] + 0.5 * rad[1:-1] + 0.25 * rad[2:]
        ub = (bins[:-1] + bins[1:]) / 2
        R = np.interp(u, ub, rad) * float(os.environ.get('CIL_R', 0.94))
        el = 1 + 0.05 * np.exp(-((u - ln[0] / L) / 0.05) ** 2)   # codo marcado: un poco más ancho justo en la articulación
        m = sm((sgn * A0[:, 0] - 0.17) / 0.05) * sm((1.15 - A0[:, 2]) / 0.03) * (dist < 0.16) * sm((u - 0.04) / 0.08)
        newr = r / np.maximum(dist, 1e-6)[:, None] * (R * el)[:, None]
        Dtot += (newr - r) * (CIL_K * m)[:, None] * (sel | (m > 0))[:, None]
    P1 = A0 + Dtot
    setco(M['Shirt'].data, P1)
    kd = cKDTree(A0)
    for nm in ('JacketSeam', 'Collar', 'Metal', 'Strap', 'Zipper'):
        Q = co(M[nm].data); dq, iq = kd.query(Q)
        ok = (dq < 0.03) & (np.abs(Q[:, 0]) > 0.17) & (Q[:, 2] < 1.15)
        setco(M[nm].data, Q + Dtot[iq] * ok[:, None])
    print('BRAZOS cilindrados', int((np.abs(Dtot).sum(1) > 0).sum()))

def quitar_costuras_brazo(M):
    """en el brazo la capa de costuras (JacketSeam) levantaba un borde y se veía como otra pieza: se borra del brazo hacia abajo; queda solo la manga lisa de la camisa"""
    me = M['JacketSeam'].data; bm = bmesh.new(); bm.from_mesh(me)
    lim = float(os.environ.get('COS_Z', 1.12)); xl = float(os.environ.get('COS_X', 0.16))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) > xl and f.calc_center_median().z < lim], context='FACES')
    bm.to_mesh(me); bm.free(); me.update()

SH_DROP = float(os.environ.get('SH_DROP', 0.05)); SH_X = float(os.environ.get('SH_X', 0.04)); SH_LEN = float(os.environ.get('SH_LEN', 0.16)); TAPER = float(os.environ.get('TAPER', 0.08))
def aplanar_hombros(M):
    """hombros casi planos: se baja la cresta del hombro (más abajo cuanto más lejos del cuello)"""
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    for nm in ('Shirt', 'JacketSeam', 'Collar', 'Metal', 'Strap', 'Zipper'):
        me = M[nm].data; P = co(me)
        k = sm((np.abs(P[:, 0]) - 0.05) / 0.12) * sm((P[:, 2] - 0.98) / 0.12)
        if nm in ('Metal', 'Strap', 'Zipper'): k = k * (P[:, 2] < 1.2) * (np.abs(P[:, 0]) > 0.1)
        P[:, 2] -= SH_DROP * k; P[:, 0] *= 1 - SH_X * k
        kk = sm((np.abs(P[:, 0]) - 0.08) / 0.12) * sm((P[:, 2] - 0.85) / 0.15)   # hombro menos largo hacia los lados (la espalda sigue ancha)
        if nm in ('Metal', 'Strap', 'Zipper'): kk = kk * (P[:, 2] < 1.2) * (np.abs(P[:, 0]) > 0.1)
        P[:, 0] *= 1 - SH_LEN * kk
        if nm in ('Shirt', 'JacketSeam', 'Collar'):   # silueta de hombre: cadera/cintura más angosta que la espalda alta y los hombros (V)
            tz = 1 - sm((P[:, 2] - 0.80) / 0.24); tx = sm((0.215 - np.abs(P[:, 0])) / 0.05)
            P[:, 0] *= 1 - TAPER * tz * tx
        setco(me, P)

def quitar_lazos_cuello(M):
    """sin cuello de chaqueta quedaban a la vista los lazos de la correa del casco alrededor del cuello: se borran (la correa del mentón se queda)"""
    me = M['Strap'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 1.272 and abs(f.calc_center_median().x) < 0.10 and f.calc_center_median().z > 1.10], context='FACES')
    bm.to_mesh(me); bm.free()

def soldar_tapa(M):
    if os.environ.get("SIN_SOLDAR"): return
    """la tapa y la chaqueta se sueldan en el borde (mismos vértices): sombreado continuo, sin la arruga que se veía en la espalda"""
    me = M['Shirt'].data; bm = bmesh.new(); bm.from_mesh(me)
    vs = [v for v in bm.verts if v.co.z > 1.08]
    bmesh.ops.remove_doubles(bm, verts=vs, dist=0.0006)
    bm.to_mesh(me); bm.free(); me.update()
    for p_ in me.polygons: p_.use_smooth = True

HOMB_K = float(os.environ.get('HOMB_K', 0.05))
def ensanchar_hombros(M):
    """hombros un poco más anchos: la chaqueta de la cintura para arriba se abre en x (suave con la altura)"""
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    for nm in ('Shirt', 'JacketSeam'):
        me = M[nm].data; P = co(me); k = 1 + HOMB_K * sm((P[:, 2] - 0.95) / 0.15) * sm((np.abs(P[:, 0]) - 0.06) / 0.10)
        P[:, 0] *= k; setco(me, P)

TAPA_SOLAPE = float(os.environ.get('TAPA_SOLAPE', 0.0))
TAPA_ABOMB = float(os.environ.get('TAPA_ABOMB', 0.0))   # abombado del hombro: más alto = más redondo
TAPA_RING_R = float(os.environ.get('TAPA_RING_R', 0.059)); TAPA_RING_Z = float(os.environ.get('TAPA_RING_Z', 1.235))
def tapa_hombros(M):
    """Cierra el hueco de arriba de la chaqueta (hombros y espalda alta): una membrana lisa (Poisson con abombado) cosida a los vértices del borde, alrededor del cuello. Sustituye la esfera de la capucha."""
    from scipy.spatial import Delaunay
    import scipy.sparse as sp, scipy.sparse.linalg as spl
    from mathutils import kdtree
    C = np.array([0.0, 0.095])
    # 1) borde exterior: lazo mayor de Shirt+JacketSeam soldados
    bm = bmesh.new(); src = []
    for nm in ('Shirt', 'JacketSeam'):
        o = M[nm]; b2 = bmesh.new(); b2.from_mesh(o.data); me_ = bpy.data.meshes.new('t'); b2.to_mesh(me_); b2.free(); bm.from_mesh(me_); bpy.data.meshes.remove(me_)
        for v in o.data.vertices: src.append((nm, v.index))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(os.environ.get('TAPA_WELD', 0.004)))
    be = [e for e in bm.edges if e.is_boundary]; adj = {}
    for e in be:
        for v in e.verts: adj.setdefault(v.index, []).append(e)
    seen = set(); best = None
    for e in be:
        if e.index in seen: continue
        comp = []; st = [e]; seen.add(e.index)
        while st:
            x = st.pop(); comp.append(x)
            for v in x.verts:
                for f in adj[v.index]:
                    if f.index not in seen: seen.add(f.index); st.append(f)
        Pc = np.array([v.co[:] for x in comp for v in x.verts]); span = Pc[:, 0].max() - Pc[:, 0].min()
        print('TAPA cand', len(comp), round(span, 3), Pc.min(0).round(3), Pc.max(0).round(3)) if len(comp) > 150 else None
        if span > 0.35 and (best is None or len(comp) > len(best)): best = comp
    # vértices del lazo ordenados por ángulo alrededor del cuello (el lazo rodea el cuello)
    vs = {v.index: v for x in best for v in x.verts}
    Pall = np.array([v.co[:] for v in vs.values()]); ang = np.arctan2(Pall[:, 0] - C[0], Pall[:, 1] - C[1]); o_ = np.argsort(ang); Pall = Pall[o_]
    P = [Pall[0]]
    for q in Pall[1:]:
        if np.linalg.norm(q[:2] - P[-1][:2]) > 0.004: P.append(q)
    P = np.array(P); order = list(range(len(P)))
    print('TAPA lazo', len(P), P.min(0).round(3), P.max(0).round(3))
    d_ = P[:, :2] - C; L_ = np.linalg.norm(d_, axis=1, keepdims=True); Pex = P.copy(); Pex[:, :2] = P[:, :2] + d_ / np.maximum(L_, 1e-6) * TAPA_SOLAPE; Pex[:, 2] -= abs(TAPA_SOLAPE) * 0.5; P = Pex   # el borde de la tapa se mete un poco bajo la chaqueta: sin rendijas
    # 2) puntos: borde + anillo del cuello + rejilla interior
    N_R = 56; th = np.linspace(0, 2 * np.pi, N_R, endpoint=False)
    Rg = np.stack([C[0] + TAPA_RING_R * 1.0 * np.sin(th), C[1] + TAPA_RING_R * 1.14 * np.cos(th)], 1)
    h = 0.0065; gx, gy = np.meshgrid(np.arange(P[:, 0].min(), P[:, 0].max(), h), np.arange(P[:, 1].min(), P[:, 1].max(), h)); G = np.stack([gx.ravel(), gy.ravel()], 1)
    def dentro(pt, poly):
        x, y = pt[:, 0], pt[:, 1]; ins = np.zeros(len(pt), bool); j = len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]; xj, yj = poly[j]
            c = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); ins ^= c; j = i
        return ins
    def dist_poly(pt, poly):
        d = np.full(len(pt), 9.0)
        for i in range(len(poly)):
            a = poly[i]; b = poly[(i + 1) % len(poly)]; ab = b - a; t = np.clip(((pt - a) @ ab) / (ab @ ab + 1e-12), 0, 1); q = a + t[:, None] * ab; d = np.minimum(d, np.linalg.norm(pt - q, axis=1))
        return d
    ok = dentro(G, P[:, :2]) & (dist_poly(G, P[:, :2]) > 0.0045) & (np.linalg.norm((G - C) / np.array([1.0, 1.14]), axis=1) > TAPA_RING_R + 0.0045)
    G = G[ok]
    X = np.vstack([P[:, :2], Rg, G]); nB = len(P); nR = len(Rg); T = Delaunay(X)
    tri = T.simplices; cen = X[tri].mean(1)
    keep = dentro(cen, P[:, :2]) & (np.linalg.norm((cen - C) / np.array([1.0, 1.14]), axis=1) > TAPA_RING_R * 0.995)
    # fuera: triángulos con aristas larguísimas entre puntos del borde (concavidades)
    e1 = np.linalg.norm(X[tri[:, 0]] - X[tri[:, 1]], axis=1); e2 = np.linalg.norm(X[tri[:, 1]] - X[tri[:, 2]], axis=1); e3 = np.linalg.norm(X[tri[:, 2]] - X[tri[:, 0]], axis=1)
    keep &= (np.maximum(np.maximum(e1, e2), e3) < 0.06)
    tri = tri[keep]
    # 3) Poisson con abombado: L z = -k
    n = len(X); rows = []; cols = []; vals = []
    E = set()
    for a, b, c in tri:
        for u, v in ((a, b), (b, c), (c, a)): E.add((min(u, v), max(u, v)))
    deg = np.zeros(n)
    for u, v in E: deg[u] += 1; deg[v] += 1
    fixed = np.zeros(n, bool); fixed[:nB + nR] = True
    z = np.zeros(n); z[:nB] = P[:, 2]; z[nB:nB + nR] = TAPA_RING_Z
    idx = np.where(~fixed)[0]; pos = -np.ones(n, int); pos[idx] = np.arange(len(idx))
    A = sp.lil_matrix((len(idx), len(idx))); b = np.zeros(len(idx))
    nb = [[] for _ in range(n)]
    for u, v in E: nb[u].append(v); nb[v].append(u)
    for i in idx:
        r = pos[i]; A[r, r] = len(nb[i]); b[r] = 0.0
        for j in nb[i]:
            if fixed[j]: b[r] += z[j]
            else: A[r, pos[j]] = -1
    b += TAPA_ABOMB * h * h * np.array([len(nb[i]) for i in idx]) / 4.0   # abombado: el hombro sube en el centro como una cúpula suave
    z[idx] = spl.spsolve(A.tocsr(), b)
    # 3b) cuello de la chaqueta: tubo cerrado que sale del anillo de la tapa (el cuello original solo cubría el frente; atrás lo tapaba la capucha)
    ring0 = nB; tube = []; rowsI = [list(range(ring0, ring0 + nR))]
    prof = [(0.006, 1.0), (0.010, 1.0), (0.008, 0.965), (-0.004, 0.955), (-0.018, 0.955), (-0.032, 0.96)]   # solo un dobladillo de 1 cm en el escote: sin cuello aparte
    Xl = [tuple(X[i]) for i in range(n)]; zl = list(z)
    for k, (dz, f) in enumerate(prof):
        r0 = TAPA_RING_R * f
        ids = []
        for t_ in th:
            Xl.append((C[0] + r0 * np.sin(t_), C[1] + r0 * 1.14 * np.cos(t_))); zl.append(TAPA_RING_Z + dz); ids.append(len(Xl) - 1)
        rowsI.append(ids)
    for k in range(len(rowsI) - 1):
        for j in range(nR):
            a_, b_ = rowsI[k][j], rowsI[k][(j + 1) % nR]; c_, d_ = rowsI[k + 1][(j + 1) % nR], rowsI[k + 1][j]
            tube.append((a_, b_, c_, d_))
    nOld = n; n = len(Xl); X = np.array(Xl); z = np.array(zl)
    # 4) objeto
    me = bpy.data.meshes.new('tapa'); me.from_pydata([(X[i, 0], X[i, 1], z[i]) for i in range(n)], [], [tuple(t) for t in tri] + tube); me.update()
    o = bpy.data.objects.new('tapa', me); bpy.context.collection.objects.link(o)
    bm2 = bmesh.new(); bm2.from_mesh(me); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    nUp = len(tri)
    for fi, f in enumerate(bm2.faces):
        if fi < nUp:
            if f.normal.z < 0: f.normal_flip()
        else:
            cx = np.array(f.calc_center_median()[:2]) - C; nx = np.array(f.normal[:2]); outward = (cx @ nx) > 0
            k_row = (fi - nUp) // nR
            want_out = k_row < 2   # el resto (dobladillo + pared interior hacia abajo): normal hacia adentro   # filas de subida: normal hacia afuera; borde y pared interior: hacia adentro
            if outward != want_out: f.normal_flip()
    bm2.to_mesh(me); bm2.free()
    # 5) pesos: interpolación inversa a la distancia de los vértices del borde (de Shirt/JacketSeam)
    kd = kdtree.KDTree(nB); srcO = []
    sidx = []
    for k_, i in enumerate(order):
        kd.insert(Vector(P[k_]), k_)
    kd.balance()
    # índice fuente: vértice de Shirt/JacketSeam más cercano a cada punto del borde
    kds = {}
    for nm in ('Shirt', 'JacketSeam'):
        kk = kdtree.KDTree(len(M[nm].data.vertices))
        for i, v in enumerate(M[nm].data.vertices): kk.insert(v.co, i)
        kk.balance(); kds[nm] = kk
    bw = []
    for k_ in range(nB):
        bestd = 9; bw_ = None
        for nm in ('Shirt', 'JacketSeam'):
            _, ii, d = kds[nm].find(Vector(P[k_]))
            if d < bestd: bestd = d; src_o = M[nm]; bw_ = {src_o.vertex_groups[g.group].name: g.weight for g in src_o.data.vertices[ii].groups}
        bw.append(bw_)
    names = sorted({k for w in bw for k in w})
    for nm in names: o.vertex_groups.new(name=nm)
    for i in range(n):
        if i < nB: w = bw[i]
        else:
            nn = kd.find_n(Vector((X[i, 0], X[i, 1], z[i])), 4); tot = 0; w = {}
            for _, k_, d in nn:
                wt = 1.0 / (d + 0.01) ** 2; tot += wt
                for g, v in bw[k_].items(): w[g] = w.get(g, 0) + v * wt
            w = {g: v / tot for g, v in w.items()}
        for g, v in w.items():
            if v > 0.002: o.vertex_groups[g].add([i], v, 'REPLACE')
    for p_ in me.polygons: p_.use_smooth = True
    me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER'); ca = me.color_attributes[0]
    ca.data.foreach_set('color', np.full(len(ca.data) * 4, 1.0, dtype=np.float32)); me.update()
    # material del yugo
    o.data.materials.append(M['Shirt'].data.materials[0])
    return o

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



def _suave(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def huesos_extra(M):
    """Fase 3: huesos nuevos para movimiento fluido: Neck (entre pecho y cabeza), ClavicleL/R (hombro sube con el brazo)
    y ForearmTwL/R (la torsión de la muñeca se reparte en el antebrazo, sin 'caramelo' en el puño). Reparte los pesos existentes."""
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = rig.data.edit_bones
    def nuevo(n, h, t, par):
        b = eb.new(n); b.head = Vector(h); b.tail = Vector(t); b.parent = eb[par]; b.use_connect = False; b.use_deform = True; return b
    nuevo('Torso2', (0, 0.049, 1.076), (0, 0.075, 1.16), 'Spine'); eb['Chest'].parent = eb['Torso2']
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
    NEW = ['Torso2', 'ClavicleL', 'ClavicleR', 'ForearmTwL', 'ForearmTwR', 'ElbowL', 'ElbowR']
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
            if False and T > 0.3 and 1.15 < z < 1.33:   # sin hueso Neck: la cabeza queda como en la versión restaurada
                t = float(_suave((z - 1.17) / 0.13)); f = 0.85 * math.sin(math.pi * float(np.clip((z - 1.17) / 0.13, 0, 1)))
                if f > 0.001:
                    ch['Neck'] = w.get('Neck', 0) + f * T; ch['Chest'] = wC * (1 - f); ch['Head'] = wH * (1 - f); wC = ch['Chest']
            S = 'L' if x > 0 else 'R'
            HX = os.environ.get('HX_ONLY', 'cef')
            if 'c' in HX and wC > 0.05 and 0.05 < abs(x) < 0.22 and 1.0 < z < 1.27:
                f = float(_suave((abs(x) - 0.05) / 0.12) * _suave((z - 1.0) / 0.12)) * 0.75
                if f > 0.001:
                    ch['Clavicle' + S] = f * wC; ch['Chest'] = wC * (1 - f)
            for S2 in 'LR':
                wF = w.get('Forearm' + S2, 0)
                if 'f' in HX and wF > 0.02:
                    h, t_ = FA[S2]; ax = t_ - h; tt = float(np.dot(P[vi] - h, ax) / np.dot(ax, ax))
                    f = float(_suave((tt - 0.25) / 0.7)) * 0.9
                    if f > 0.001: ch['ForearmTw' + S2] = f * wF; ch['Forearm' + S2] = wF * (1 - f)
            wS, wC2 = w.get('Spine', 0), ch.get('Chest', w.get('Chest', 0))
            if 't' in HX and 1.02 < z < 1.16 and wS + wC2 > 0.3:   # banda del torso: parte del peso pasa al hueso intermedio
                f = 0.8 * math.sin(math.pi * float(np.clip((z - 1.02) / 0.14, 0, 1)))
                if f > 0.001: ch['Torso2'] = (wS + wC2) * f; ch['Spine'] = wS * (1 - f); ch['Chest'] = wC2 * (1 - f)
            for S2 in 'LR':   # codo: el hueso auxiliar toma parte del brazo y del antebrazo cerca de la articulación
                h, t_ = FA[S2]; d = np.linalg.norm(P[vi] - h)
                wU, wF = w.get('UpperArm' + S2, 0), ch.get('Forearm' + S2, w.get('Forearm' + S2, 0))
                if 'e' in HX and d < 0.11 and wU + wF > 0.3:
                    f = 0.75 * float(1 - _suave(d / 0.11))
                    ch['Elbow' + S2] = ch.get('Elbow' + S2, 0) + (wU + wF) * f; ch['UpperArm' + S2] = wU * (1 - f); ch['Forearm' + S2] = wF * (1 - f)
            for k, val in ch.items(): o.vertex_groups[k].add([int(vi)], float(val), 'REPLACE')
    print('HUESOS_EXTRA ok')


def pesos_espalda(M):
    """al girar, la espalda y el costado de la chaqueta se quedaban atrás: arrastraban los huesos del brazo y del muslo. Aquí el centro de la espalda y el pecho siguen solo a la columna (Spine/Chest) y a la pelvis."""
    sm = lambda t: float(np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)))
    for nm in ('Shirt', 'JacketSeam', 'Collar', 'Zipper'):
        o = M[nm]; me = o.data; vg = {g.index: g.name for g in o.vertex_groups}
        for v in me.vertices:
            if v.co.z < 0.78 or v.co.z > 1.3: continue
            mx = sm((0.135 - abs(v.co.x)) / 0.05) if v.co.z < 1.06 else max(sm((0.135 - abs(v.co.x)) / 0.05), sm((0.20 - abs(v.co.x)) / 0.07) * sm((v.co.z - 1.06) / 0.05))
            if mx <= 0: continue
            ws = {vg[g.group]: g.weight for g in v.groups}
            mv = {}; dest = 'Chest' if v.co.z > 1.0 else 'Spine'
            for n, w in ws.items():
                if n.startswith(('UpperArm', 'Elbow', 'Forearm', 'Clavicle', 'Hand')):
                    mv[n] = (w * mx, dest)
                elif n.startswith('Thigh') and v.co.z > 0.84:
                    mv[n] = (w * mx * sm((v.co.z - 0.84) / 0.06), 'Pelvis')
                elif n == 'Pelvis' and v.co.z > 0.9:
                    mv[n] = (w * mx * 0.85 * sm((v.co.z - 0.9) / 0.08), 'Spine')
            if not mv: continue
            for n, (dw, d) in mv.items():
                ws[n] -= dw; ws[d] = ws.get(d, 0) + dw
            for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
            tot = sum(ws.values()) or 1
            for n, w in ws.items():
                if w > 0.005:
                    gr = o.vertex_groups.get(n) or o.vertex_groups.new(name=n); gr.add([v.index], w / tot, 'REPLACE')

def suavizar_pesos_hombros(M, iters=int(os.environ.get('PESOS_IT', 60)), a=float(os.environ.get('PESOS_A', 0.8))):
    """Pesos del hombro: promedio suave entre vecinos (también entre la tapa y el yugo, que son mallas separadas pero pegadas) para que no salgan puntas al subir el brazo."""
    from scipy.spatial import cKDTree
    import scipy.sparse as sp
    objs = [M['Shirt'], M['JacketSeam']]; Ps = []; names = sorted({g.name for o in objs for g in o.vertex_groups}); gi = {n: i for i, n in enumerate(names)}
    offs = [0]; Ws = []; edges = []
    for o in objs:
        me = o.data; P = co(me); Ps.append(P); n = len(P); W = np.zeros((n, len(names)))
        for v in me.vertices:
            for g in v.groups: W[v.index, gi[o.vertex_groups[g.group].name]] = g.weight
        Ws.append(W)
        e = np.zeros(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', e); edges.append(e.reshape(-1, 2) + offs[-1]); offs.append(offs[-1] + n)
    P = np.vstack(Ps); W = np.vstack(Ws); N = len(P)
    E = np.vstack(edges); kd = cKDTree(P); pr = np.array(list(kd.query_pairs(0.0025)))
    if len(pr): E = np.vstack([E, pr])
    A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(N, N)); A = (A + A.T).tocsr(); A.data[:] = 1
    d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; A = sp.diags(1 / d) @ A
    m = ((P[:, 2] > 0.86) & (np.abs(P[:, 0]) > 0.12)) | ((P[:, 2] > 0.95) & (np.abs(P[:, 0]) > 0.06)) | (P[:, 2] > 1.1)
    for _ in range(iters):
        Wm = A @ W; W[m] = (1 - a) * W[m] + a * Wm[m]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    for k, o in enumerate(objs):
        sel = np.where(m[offs[k]:offs[k + 1]])[0]; Wk = W[offs[k]:offs[k + 1]]
        gmap = {n: o.vertex_groups.get(n) or o.vertex_groups.new(name=n) for n in names if Wk[:, gi[n]].max() > 0.01}
        for vi in sel:
            for g in o.vertex_groups: g.remove([int(vi)])
            top = np.argsort(-Wk[vi])[:4]; tw = Wk[vi, top].sum()
            for t in top:
                if Wk[vi, t] > 0.01 and names[t] in gmap: gmap[names[t]].add([int(vi)], float(Wk[vi, t] / tw), 'REPLACE')
    print('PESOS suavizados', int(m.sum()))

def pesos_como_camisa(M):
    """la banda blanca, el cierre y los herrajes del pecho/brazo tenían pesos distintos a la chaqueta de abajo (uno con el brazo, otro con la pelvis): al girar se quedaban atrás o iban de más. Aquí copian los pesos de la camisa más cercana."""
    from scipy.spatial import cKDTree
    sh = M['Shirt']; P = co(sh.data); names = {g.index: g.name for g in sh.vertex_groups}
    W = [{names[g.group]: g.weight for g in v.groups} for v in sh.data.vertices]
    kd = cKDTree(P); n_ = 0
    for nm in ('Zipper', 'Metal'):
        o = M[nm]; Q = co(o.data)
        for v in o.data.vertices:
            q = Q[v.index]
            if not (0.78 < q[2] < 1.30 and abs(q[0]) < 0.32): continue
            d, i = kd.query(q)
            if d > 0.03: continue
            for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
            for k, w in W[i].items():
                gr = o.vertex_groups.get(k) or o.vertex_groups.new(name=k); gr.add([v.index], w, 'REPLACE')
            n_ += 1
    print('PESOS como camisa', n_)

def pesos_pecho(M):
    """los hombros y el pecho giran con el pecho (Chest): el peso de Spine/Pelvis por encima de la cintura pasa a Chest, si no esa parte se queda atrás cuando el tronco gira"""
    sm = lambda t: float(np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)))
    n_ = 0
    for nm in ('Shirt', 'JacketSeam', 'Collar', 'Zipper', 'Metal'):
        o = M[nm]; vg = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            z = v.co.z
            if z < 1.0 or z > 1.30: continue
            if nm == 'Metal' and abs(v.co.x) < 0.0: continue
            f = sm((z - 1.0) / 0.07)
            ws = {vg[g.group]: g.weight for g in v.groups}
            mv = {k: w * f for k, w in ws.items() if k in ('Spine', 'Pelvis')}
            if not mv or sum(mv.values()) < 1e-4: continue
            for k, d in mv.items(): ws[k] -= d; ws['Chest'] = ws.get('Chest', 0) + d
            for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
            tot = sum(ws.values()) or 1
            for k, w in ws.items():
                if w > 0.004:
                    gr = o.vertex_groups.get(k) or o.vertex_groups.new(name=k); gr.add([v.index], w / tot, 'REPLACE')
            n_ += 1
    print('PESOS pecho', n_)

def mover_huesos():
    """los huesos del brazo siguen a la manga: si el hombro se acorta y baja en la malla y el hueso no, la manga gira alrededor de un eje que queda fuera de ella y se ve como una tela aplastada"""
    sm = lambda t: float(np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)))
    def f(c):
        x, y, z = c; k = sm((abs(x) - 0.05) / 0.12) * sm((z - 0.98) / 0.12)
        z2 = z - SH_DROP * k; x2 = x * (1 - SH_X * k)
        kk = sm((abs(x2) - 0.08) / 0.12) * sm((z2 - 0.85) / 0.15)
        return Vector((x2 * (1 - SH_LEN * kk), y, z2))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); eb = rig.data.edit_bones
    arm = [b for b in eb if any(k in b.name for k in ('UpperArm', 'Forearm', 'Hand'))]
    pos = {b.name: (f(b.head.copy()), f(b.tail.copy())) for b in arm}
    for b in eb: b.use_connect = False
    for b in arm: b.head, b.tail = pos[b.name]
    for b in arm:
        if 'UpperArm' in b.name: print('HUESO', b.name, [round(v, 3) for v in b.head])
    bpy.ops.object.mode_set(mode='OBJECT')

HOM_X = [0.06, 0.10, 0.15, 0.17, 0.185, 0.20, 0.215, 0.235, 0.26]
HOM_Z = [1.235, 1.222, 1.207, 1.196, 1.170, 1.122, 1.085, 1.035, 0.96]   # plano hasta 0,17, punta redondeada, y el brazo sigue en recta con el mismo grosor de antes (sin bíceps)
LEV = {}
def hombro_recto(M):
    """la línea de Willy: del cuello sale casi horizontal hasta la punta del hombro, ahí una esquina y recién baja el brazo (antes caía en curva del cuello al codo). Levanta la parte de arriba de la chaqueta hasta esa línea; más abajo el brazo queda igual."""
    nms = ('Shirt', 'JacketSeam', 'Collar', 'Zipper', 'Metal', 'Strap')
    J = np.vstack([co(M[n].data) for n in ('Shirt', 'JacketSeam')]); ax = np.abs(J[:, 0])
    xs = np.arange(0.05, 0.305, 0.01); zt = np.full(len(xs), np.nan)
    for i, x0 in enumerate(xs):
        m = (np.abs(ax - x0) < 0.008) & (J[:, 2] < 1.27)
        if m.any(): zt[i] = J[m, 2].max()
    ok = ~np.isnan(zt); zt = np.interp(xs, xs[ok], zt[ok])
    for _ in range(2): zt[1:-1] = 0.25 * zt[:-2] + 0.5 * zt[1:-1] + 0.25 * zt[2:]
    k = float(os.environ.get('HOM_K', 1.0))
    for n in nms:
        me = M[n].data; P = co(me); a = np.abs(P[:, 0])
        top = np.interp(a, xs, zt); tgt = np.interp(a, HOM_X, HOM_Z)
        dz = np.clip(tgt - top, 0, None) * np.clip((a - 0.06) / 0.03, 0, 1) * np.clip((0.30 - a) / 0.03, 0, 1) * k
        w = np.clip((P[:, 2] - (top - 0.17)) / 0.17, 0, 1); w = w * w * (3 - 2 * w)
        lift = dz * w * (P[:, 2] < 1.27)
        P[:, 2] += lift; setco(me, P); LEV[n] = lift
    print('HOMBRO levantado max', max(float(v.max()) for v in LEV.values()))
    # la punta de cada hombro quedaba en pico: se alisa solo esa esquina y las piezas pegadas siguen a la camisa
    from scipy.spatial import cKDTree
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    wf = lambda P: sm((np.abs(P[:, 0]) - 0.13) / 0.035) * (1 - sm((np.abs(P[:, 0]) - 0.215) / 0.035)) * sm((P[:, 2] - 1.10) / 0.04)
    A0 = co(M['Shirt'].data); _lap(M['Shirt'].data, wf, int(os.environ.get('PUNTA_IT', 40))); D = co(M['Shirt'].data) - A0; tree = cKDTree(A0)
    for n in nms[1:]:
        Q = co(M[n].data); d, ix = tree.query(Q); setco(M[n].data, Q + D[ix] * (d < 0.03)[:, None])

def pesos_hombrera(M):
    """la parte levantada es del torso: casi no sigue al brazo (si no, al moverlo se vuelve a levantar una aleta)"""
    for n, lift in LEV.items():
        o = M[n]; vg = {g.index: g.name for g in o.vertex_groups}
        for i in np.where(lift > 0.008)[0]:
            v = o.data.vertices[int(i)]; ws = {vg[g.group]: g.weight for g in v.groups}
            f = 0.85 * min(1.0, float(lift[i]) / 0.06)
            mv = sum(w * f for k, w in ws.items() if k.startswith(('UpperArm', 'Forearm')))
            if mv < 1e-3: continue
            for k in list(ws):
                if k.startswith(('UpperArm', 'Forearm')): ws[k] *= 1 - f
            ws['Chest'] = ws.get('Chest', 0) + mv
            for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
            for k, w in ws.items():
                if w > 0.004:
                    gr = o.vertex_groups.get(k) or o.vertex_groups.new(name=k); gr.add([v.index], w, 'REPLACE')
            vg = {g.index: g.name for g in o.vertex_groups}

SIL_D = float(os.environ.get('SIL_D', 0.055))
SIL_Z = [0.80, 0.90, 0.98, 1.06, 1.17, 1.22, 1.27]
SIL_S = [1.00, 1.20, 1.21, 1.22, 1.32, 1.18, 1.00]
def silueta_hombre(M):
    """Willy: cintura igual de ancha que la cadera y espalda alta más ancha que ambas. El torso se ensancha según la altura y los brazos se abren desde el hombro. Las manos NO se mueven: el juego usa su propio esqueleto y ahí van los bastones"""
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        vg = {g.index: g.name for g in o.vertex_groups}; P = co(o.data)
        a = np.zeros(len(P)); d = np.zeros(len(P))
        for v in o.data.vertices:
            tot = sum(g.weight for g in v.groups)
            if tot <= 0: continue
            for g in v.groups:
                n = vg[g.group]; w = g.weight / tot
                if n.startswith(('UpperArm', 'Forearm', 'Hand')):
                    a[v.index] += w; d[v.index] += w * (SIL_D if n.startswith('UpperArm') else SIL_D * 0.6 if n.startswith('Forearm') else 0)
        x = P[:, 0]; torso = x * np.interp(P[:, 2], SIL_Z, SIL_S)
        P[:, 0] = np.where(P[:, 2] < 1.27, (1 - a) * torso + a * x + d * np.sign(x) * np.clip(np.abs(x) / 0.08, 0, 1), x); setco(o.data, P)

def construir():
    M = cargar()
    mover_antiparras(M); quitar_aro(M); recortar_cintura(M); suavizar_asiento(M); espalda_lisa(M)
    suavizar_mangas(M); cilindrar_brazos(M); quitar_costuras_brazo(M); aplanar_hombros(M); mover_huesos(); quitar_cuello_viejo(M); quitar_lazos_cuello(M)
    h = tapa_hombros(M)
    igualar_grises(M, h)
    fr = banda(M, 1.03, 1.047, 0.04, 0.2, 'franja')
    pe = banda(M, 0.79, 0.84, -9, 9, 'tmp_no')   # no se usa
    bpy.data.objects.remove(pe, do_unlink=True)
    bpy.context.view_layer.objects.active = M['Collar']
    cp = lineas_espalda(M)   # único cambio al modelo restaurado: líneas finas del pantalón por detrás
    unir(M['Shirt'], [h]); soldar_tapa(M); unir(M['Zipper'], [fr]); unir(M['PantSeam'], [cp])
    hombro_recto(M)
    colorear(M)
    pesos_espalda(M)
    suavizar_pesos_hombros(M)
    pesos_como_camisa(M); pesos_pecho(M)
    pesos_hombrera(M)
    silueta_hombre(M)
    # huesos extra (clavícula, codo, torsión, Torso2) APAGADOS: eran los que aplastaban la manga y levantaban la aleta al girar (probado en el banco de giro); CON_HUESOS=1 los vuelve a poner
    if os.environ.get('CON_HUESOS'): huesos_extra(M)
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
