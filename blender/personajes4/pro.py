"""Clásico Pro: corredor de velocidad. Modelo propio (cuerpo, mono, protecciones y casco) hecho con MakeHuman (CC0) + Blender.

Boceto aprobado por Willy (2026-12-22): peto y hombreras de «Carrera blindada», piernas y brazos de «Carrera fiel»,
espalda de «Casco cerrado» (espaldar con el 1), casco azul noche con la cara a la vista y un cuellito de tela.

Cómo está hecho:
  - Cuerpo: malla base de MakeHuman (hombre joven, atlético) llevada a la pose de enlace del esqueleto del esquiador
    (mismos nombres de hueso), así usa todas las animaciones. El mono es la piel separada unos milímetros: ajustado de verdad.
  - Protecciones: `plate()` dibuja cada pieza como un contorno plano y la apoya sobre el mono con canto, bisel y grosor reales.
  - Casco: superficie propia (dos elipsoides fundidos) con la ventana de la cara recortada.
  - Todo sale en UNA malla (una llamada de dibujo): color x sombra de contacto en COLOR_0 y (tipo+rugosidad, metal) en TEXCOORD_0.
    Tipos: 0 liso, 1 tela, 2 tela con panal, 3 carbono, 4 piel, 5 espejo. El material se arma en index.html (función proMat).
  - Solo botas y guantes se copian del esquiador v5 (ese archivo se lee, no se modifica).

Uso (los archivos se preparan igual que para rafa.py, ver su cabecera):
  MH_DATA=... MH_TARGETS=... python pro.py v5u.glb real.glb pro.glb [carpeta_render]      (VISTAS=frente,lado,espalda,tres,cara,cara3,nuca)
  npx @gltf-transform/cli draco pro.glb pro_v1.glb --quantize-texcoord 14                 (renombrar a models/pro_v1.wasm: calidad Ultra)
  npx @gltf-transform/cli weld pro.glb w.glb; ... simplify w.glb s.glb --ratio 0.36 --error 0.0008; ... draco s.glb pro_v1b.glb --quantize-texcoord 14   (models/pro_v1b.wasm: Baja)
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SRC, REAL, OUT = (os.path.abspath(a) for a in ARGS[:3])
RENDER = os.path.abspath(ARGS[3]) if len(ARGS) > 3 else None
MH_DATA = os.environ['MH_DATA']
MH_TARGETS = os.environ['MH_TARGETS']

# ---------------------------------------------------------------- materiales: (color, rugosidad, metal, tipo)
LISO, TELA, PANAL, CARBONO, PIEL, ESPEJO = range(6)
MAT = dict(
    Naranja=(0xe4490f, 0.62, 0.0, TELA), Panal=(0xe4490f, 0.62, 0.0, PANAL), Azul=(0x13204f, 0.60, 0.0, TELA),
    Costura=(0x0c1022, 0.8, 0.0, LISO), Hilo=(0xc9d0de, 0.7, 0.0, LISO), Cierre=(0x9aa3b2, 0.4, 0.6, LISO),
    Carbono=(0x23272f, 0.50, 0.0, CARBONO), CarbonoB=(0x2e333d, 0.52, 0.0, CARBONO), Negro=(0x0f1116, 0.7, 0.0, LISO),
    PNaranja=(0xe8490c, 0.46, 0.0, LISO), Acero=(0xa9b1bf, 0.36, 0.7, LISO), Blanco=(0xe9ecf2, 0.5, 0.0, LISO), Tinta=(0x13204f, 0.5, 0.0, LISO),
    Casco=(0x14235c, 0.34, 0.0, LISO), CascoN=(0xe8490c, 0.34, 0.0, LISO), Goma=(0x101217, 0.75, 0.0, LISO), Forro=(0x15171d, 0.95, 0.0, LISO),
    Cuello=(0x1a2a63, 0.85, 0.0, TELA), Marco=(0x1a1d25, 0.45, 0.0, LISO), Lente=(0xffffff, 0.07, 0.75, ESPEJO), Correa=(0x1d212a, 0.8, 0.0, TELA),
    Piel=(0xc98d6b, 0.56, 0.0, PIEL), Labio=(0xa8605a, 0.48, 0.0, PIEL), Boca=(0x4a241f, 0.7, 0.0, PIEL),
    Guante=(0x15171d, 0.62, 0.0, LISO), GuanteN=(0xe8490c, 0.55, 0.0, LISO), Bota=(0x22262f, 0.42, 0.0, LISO), Suela=(0x101114, 0.85, 0.0, LISO),
    BotaN=(0xe8490c, 0.45, 0.0, LISO), Metal=(0xb0b6c0, 0.32, 0.85, LISO), Palo=(0x20242d, 0.42, 0.1, CARBONO))


def lin(h):
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


# ---------------------------------------------------------------- esqueleto del esquiador (coordenadas glTF: Y arriba, mira a -Z)
def g2b(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def b2g(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
old_rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=REAL)
new = [o for o in bpy.data.objects if o not in before]
RIG = next(o for o in new if o.type == 'ARMATURE')
for o in new:
    if o.name.startswith('SkierBody'):   # bastón y mango del juego: se mide dónde están
        for mn_ in ('Poles', 'Grip'):
            mi_ = [m.name.split('.')[0] for m in o.data.materials].index(mn_)
            ids_ = sorted({v for p in o.data.polygons if p.material_index == mi_ for v in p.vertices})
            globals()[('POLE_P' if mn_ == 'Poles' else 'GRIP_P')] = b2g(np.array([(o.matrix_world @ o.data.vertices[i].co)[:] for i in ids_]))
    if o is not RIG:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.data.objects.remove(old_rig, do_unlink=True)
for o in bpy.data.objects:   # las piezas del equipo quedan sueltas (se copian sus vértices más abajo)
    if o.type == 'MESH':
        o.parent = None
RIG.name = 'SkierRig'
JT = {b.name: b2g(np.array(RIG.matrix_world @ b.head_local)) for b in RIG.data.bones}
BONES = ['Pelvis', 'Spine', 'Torso2', 'Chest', 'ClavicleL', 'ClavicleR', 'UpperArmL', 'UpperArmR', 'ForearmL', 'ForearmR',
         'ForearmTwL', 'ForearmTwR', 'HandL', 'HandR', 'Head', 'ThighL', 'ThighR', 'ShinL', 'ShinR', 'FootL', 'FootR']
BONES = [n for n in BONES if n in JT]
BI = {n: i for i, n in enumerate(BONES)}
FALLBACK = {'Torso2': 'Spine', 'ClavicleL': 'Chest', 'ClavicleR': 'Chest', 'ForearmTwL': 'ForearmL', 'ForearmTwR': 'ForearmR',
            'ElbowL': 'ForearmL', 'ElbowR': 'ForearmR', 'Neck': 'Head'}

# ---------------------------------------------------------------- MakeHuman
def mh_load():
    V, grp, G = [], None, {}
    with open(MH_DATA + '/3dobjs/base.obj') as f:
        for l in f:
            if l.startswith('v '):
                V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '):
                grp = l.split()[1]
            elif l.startswith('f '):
                G.setdefault(grp, []).append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
    V = np.array(V)
    z = np.load(MH_TARGETS, allow_pickle=True)

    def ap(n, w):
        V[z['targets/' + n + '.index']] += w * z['targets/' + n + '.vector'] / 1000.0

    ap('macrodetails/universal-male-young-averagemuscle-averageweight', 0.45)
    ap('macrodetails/universal-male-young-maxmuscle-averageweight', 0.55)
    ap('macrodetails/caucasian-male-young', 1.0)
    for s_ in ('left', 'right'):                      # expresión: ojos bien abiertos, cejas relajadas y una sonrisa leve
        ap('expression/units/caucasian/eye-%s-opened-up' % s_, 0.3)
        ap('expression/units/caucasian/eyebrows-%s-up' % s_, 0.2)
    ap('expression/units/caucasian/mouth-corner-puller', 0.38)
    sk = json.load(open(MH_DATA + '/rigs/default.mhskel'))
    J = {k: V[v].mean(0) for k, v in sk['joints'].items()}
    B = {k: (J[b['head']], J[b['tail']]) for k, b in sk['bones'].items()}
    W = json.load(open(MH_DATA + '/rigs/default_weights.mhw'))['weights']
    return V, G, B, W


V, G, B, W = mh_load()
turn = np.array([-1.0, 1.0, -1.0])   # MakeHuman mira a +Z; el esquiador a -Z
V = V * turn
B = {k: (a * turn, b * turn) for k, (a, b) in B.items()}
NV = len(V)


def side(n):   # MakeHuman .L queda en -x: en el esqueleto del esquiador esos huesos se llaman «R»
    return 'R' if n.endswith('.L') else 'L'


def map_bone(n):
    """hueso de MakeHuman -> [(hueso del esquiador, fracción)]"""
    base = n.split('.')[0]
    s = side(n)
    if base in ('root', 'pelvis', 'spine05'):
        return [('Pelvis', 1)]
    if base in ('spine04', 'spine03'):
        return [('Spine', 1)]
    if base == 'spine02':
        return [('Torso2', 1)]
    if base in ('spine01', 'breast'):
        return [('Chest', 1)]
    if base == 'neck01':
        return [('Chest', 0.7), ('Head', 0.3)]
    if base == 'neck02':
        return [('Chest', 0.35), ('Head', 0.65)]
    if base in ('clavicle', 'shoulder01'):
        return [('Clavicle' + s, 1)]
    if base.startswith('upperarm'):
        return [('UpperArm' + s, 1)]
    if base == 'lowerarm01':
        return [('Forearm' + s, 1)]
    if base == 'lowerarm02':
        return [('ForearmTw' + s, 1)]
    if base == 'wrist' or base.startswith('metacarpal') or base.startswith('finger'):
        return [('Hand' + s, 1)]
    if base.startswith('upperleg'):
        return [('Thigh' + s, 1)]
    if base.startswith('lowerleg'):
        return [('Shin' + s, 1)]
    if base == 'foot' or base.startswith('toe'):
        return [('Foot' + s, 1)]
    return [('Head', 1)]


WT = np.zeros((NV, len(BONES)))
ORIS = np.zeros(NV)
for n, lst in W.items():
    idx = np.array([i for i, _ in lst]); w = np.array([x for _, x in lst])
    if n.startswith('oris'):
        np.add.at(ORIS, idx, w)
    for t, f in map_bone(n):
        np.add.at(WT[:, BI[t if t in BI else FALLBACK[t]]], idx, w * f)
s_ = WT.sum(1)
WT[s_ > 0] /= s_[s_ > 0, None]
WT[s_ <= 0, BI['Head']] = 1


# ---------------------------------------------------------------- pose: MakeHuman -> pose de enlace del esquiador
def nz(v):
    return v / (np.linalg.norm(v) or 1)


def rot_between(a, b):
    a, b = nz(a), nz(b)
    v = np.cross(a, b); c = float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def seg(x, sa, sb, ta, tb, kr, kz=None):
    """lleva x del tramo sa->sb (MakeHuman) al tramo ta->tb (esquiador): a lo largo se estira, alrededor se escala kr"""
    u = nz(sb - sa); R = rot_between(u, tb - ta)
    kl = np.linalg.norm(tb - ta) / np.linalg.norm(sb - sa)
    d = x - sa
    al = d @ u
    rad = (d - al[:, None] * u) * np.array([kr, kr, kz or kr])
    return ta + (al[:, None] * u * kl + rad) @ R.T


KH = 0.114                                   # cabeza
eyeR_c = B['eye.L'][0]; eyeL_c = B['eye.R'][0]
EYE_MID_S = (eyeR_c + eyeL_c) / 2
EYE_MID_T = np.array([0, 1.366, -0.188])


def head_xf(x):
    return EYE_MID_T + (x - EYE_MID_S) * KH


ZC = -0.25                                   # centro del torso de MakeHuman (ya girado)


def pz(y, z=ZC):
    return np.array([0.0, y, z])


HIP_S = pz(0.03, -0.17)
S1, S2, S3 = pz(1.9), pz(3.65), pz(5.3)
HIP_T = np.array([0, 0.800, 0.0])
T1 = np.array([0, 0.930, -0.022]); T2 = np.array([0, 1.070, -0.048]); T3 = np.array([0, 1.200, -0.078])


def bone_xf(name, x):
    s = name[-1]
    b = name[:-1]
    mh = '.L' if s == 'R' else '.R'
    if name == 'Pelvis':
        return seg(x, HIP_S, S1, HIP_T, T1, 0.090, 0.092)
    if name == 'Spine':
        return seg(x, HIP_S, S1, HIP_T, T1, 0.086, 0.090)
    if name == 'Torso2':
        return seg(x, S1, S2, T1, T2, 0.088, 0.092)
    if name == 'Chest':
        return seg(x, S2, S3, T2, T3, 0.089, 0.090)
    if name == 'Head':
        return head_xf(x)
    if b == 'Clavicle':
        return seg(x, B['clavicle' + mh][0], B['upperarm01' + mh][0], JT['Clavicle' + s], JT['UpperArm' + s], 0.090)
    if b == 'UpperArm':
        return seg(x, B['upperarm01' + mh][0], B['lowerarm01' + mh][0], JT['UpperArm' + s], JT['Forearm' + s], 0.091)
    if b in ('Forearm', 'ForearmTw'):
        return seg(x, B['lowerarm01' + mh][0], B['wrist' + mh][0], JT['Forearm' + s], JT['Hand' + s], 0.091)
    if b == 'Hand':
        a = B['wrist' + mh][0]; t = B['finger3-3' + mh][1]
        d = nz(JT['Hand' + s] - JT['Forearm' + s])
        return seg(x, a, t, JT['Hand' + s], JT['Hand' + s] + d * 0.13, 0.085)
    if b == 'Thigh':
        return seg(x, B['upperleg01' + mh][0], B['lowerleg01' + mh][0], JT['Thigh' + s], JT['Shin' + s], 0.084)
    if b == 'Shin':
        return seg(x, B['lowerleg01' + mh][0], B['foot' + mh][0], JT['Shin' + s], JT['Foot' + s], 0.084)
    if b == 'Foot':
        return seg(x, B['foot' + mh][0], B['toe3-3' + mh][1], JT['Foot' + s], JT['Foot' + s] + np.array([0, -0.07, -0.13]), 0.085)
    raise KeyError(name)


P = np.zeros((NV, 3))
for n, i in BI.items():
    m = WT[:, i] > 1e-6
    if m.any():
        P[m] += WT[m, i, None] * bone_xf(n, V[m])
# ojos, pestañas y otras piezas auxiliares de la cara no tienen peso: van con la cabeza
for k, faces in G.items():
    if k.startswith('helper-') and ('eye' in k):
        ids = np.unique(np.concatenate([np.array(f) for f in faces]))
        P[ids] = head_xf(V[ids]); WT[ids] = 0; WT[ids, BI['Head']] = 1


# ---------------------------------------------------------------- utilidades de malla
def tris_of(faces):
    T = []
    for f in faces:
        for i in range(1, len(f) - 1):
            T.append((f[0], f[i], f[i + 1]))
    return np.array(T, int)


class Mesh:
    def __init__(self, P, T, W, attr=None):
        self.P, self.T, self.W = P, T, W

    def compact(self):
        u, inv = np.unique(self.T, return_inverse=True)
        return Mesh(self.P[u].copy(), inv.reshape(-1, 3), self.W[u].copy())

    def normals(self):
        a, b, c = (self.P[self.T[:, i]] for i in range(3))
        fn = np.cross(b - a, c - a)
        N = np.zeros_like(self.P)
        for i in range(3):
            np.add.at(N, self.T[:, i], fn)
        return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

    def smooth(self, iters, f=0.5, w=None):
        E = np.concatenate([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]])
        E = np.unique(np.sort(E, 1), axis=0)
        # borde abierto quieto
        ec = {}
        for t in self.T:
            for i in range(3):
                k = tuple(sorted((int(t[i]), int(t[(i + 1) % 3]))))
                ec[k] = ec.get(k, 0) + 1
        fix = np.zeros(len(self.P), bool)
        for k, c in ec.items():
            if c == 1:
                fix[list(k)] = True
        wt = np.where(fix, 0.0, f) * (1 if w is None else w)
        for _ in range(iters):
            S = np.zeros_like(self.P); C = np.zeros(len(self.P))
            for a, b in ((0, 1), (1, 0)):
                np.add.at(S, E[:, a], self.P[E[:, b]]); np.add.at(C, E[:, a], 1)
            self.P += (S / np.maximum(C, 1)[:, None] - self.P) * wt[:, None]
        return self

    def clip(self, field):
        """parte la malla por field(P, W) = 0 -> (lado positivo, lado negativo) con bordes limpios"""
        d = field(self.P, self.W)
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        P, W = list(self.P), list(self.W)
        cache = {}

        def cut(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                a, b = k
                t = d[a] / (d[a] - d[b])
                t = min(max(t, 0.001), 0.999)
                cache[k] = len(P)
                P.append(self.P[a] + (self.P[b] - self.P[a]) * t)
                W.append(self.W[a] + (self.W[b] - self.W[a]) * t)
            return cache[k]

        pos, neg = [], []
        for tri in self.T:
            s = [d[i] > 0 for i in tri]
            if all(s):
                pos.append(tri); continue
            if not any(s):
                neg.append(tri); continue
            k = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3])
            a, b, c = tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]
            ab, ac = cut(a, b), cut(a, c)
            one, two = (pos, neg) if s[k] else (neg, pos)
            one.append((a, ab, ac))
            two.append((ab, b, c)); two.append((ab, c, ac))
        P, W = np.array(P), np.array(W)
        mk = lambda T: Mesh(P, np.array(T, int).reshape(-1, 3), W).compact() if T else None
        return mk(pos), mk(neg)


def subsurf(P, faces, W, level=1):
    """Catmull-Clark con los pesos interpolados (Blender)"""
    ids = np.unique(np.concatenate([np.array(f) for f in faces]))
    rem = -np.ones(len(P), int); rem[ids] = np.arange(len(ids))
    me = bpy.data.meshes.new('tmp')
    me.from_pydata([tuple(p) for p in P[ids]], [], [[int(rem[i]) for i in f] for f in faces])
    ob = bpy.data.objects.new('tmp', me); bpy.context.collection.objects.link(ob)
    used = []
    for i in range(W.shape[1]):
        col = W[ids, i]
        nzv = np.nonzero(col > 0)[0]
        if len(nzv):
            vg = ob.vertex_groups.new(name=str(i)); used.append(i)
            for v in nzv:
                vg.add([int(v)], float(col[v]), 'REPLACE')
    md = ob.modifiers.new('s', 'SUBSURF'); md.levels = level; md.render_levels = level
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg); m2 = ev.to_mesh()
    n = len(m2.vertices)
    P2 = np.empty(n * 3); m2.vertices.foreach_get('co', P2); P2 = P2.reshape(-1, 3)
    W2 = np.zeros((n, W.shape[1]))
    for v in m2.vertices:
        for g in v.groups:
            W2[v.index, int(ob.vertex_groups[g.group].name)] = g.weight
    W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-9)
    m2.calc_loop_triangles()
    T = np.array([t.vertices[:] for t in m2.loop_triangles], int)
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True)
    return Mesh(P2, T, W2)


def wsum(W, names):
    return sum((W[:, BI[n]] for n in names if n in BI), np.zeros(len(W)))


ARMS = ['UpperArmL', 'UpperArmR', 'ForearmL', 'ForearmR', 'ForearmTwL', 'ForearmTwR', 'HandL', 'HandR']
LEGS = ['ThighL', 'ThighR', 'ShinL', 'ShinR', 'FootL', 'FootR']



def arm_t(P, s):
    a, b = JT['Forearm' + s], JT['Hand' + s]
    u = b - a
    return (P - a) @ u / (u @ u)


def offset_layer(m, off, smooth_it, keep=0.75, w=None):
    n = m.normals()
    base = m.P.copy()
    m.P = base + n * off[:, None]
    m.smooth(smooth_it, 0.5, w)
    d = ((m.P - base) * n).sum(1)
    low = np.maximum(off * keep - d, 0)
    m.P += n * low[:, None]
    return m


def fill_back(m, y0, y1, half):
    """lleva la espalda baja / cola hasta su envolvente convexa en cada corte horizontal: la tela puentea el surco"""
    P = m.P
    sel = np.nonzero((P[:, 2] > 0) & (P[:, 1] > y0 - 0.03) & (P[:, 1] < y1 + 0.03) & (np.abs(P[:, 0]) < half))[0]
    z = P[:, 2].copy()
    for i in sel:
        band = sel[np.abs(P[sel, 1] - P[i, 1]) < 0.014]
        hull = []
        for x, zz in sorted(zip(P[band, 0], P[band, 2])):
            while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (zz - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (x - hull[-2][0]) >= 0:
                hull.pop()
            hull.append((x, zz))
        h = np.array(hull)
        fade = min(1.0, max(0.0, (P[i, 1] - y0 + 0.03) / 0.03)) * min(1.0, max(0.0, (y1 + 0.03 - P[i, 1]) / 0.03))
        z[i] += max(0.0, np.interp(P[i, 0], h[:, 0], h[:, 1]) - P[i, 2]) * fade
    P[:, 2] = z
    # deshace los pliegues que quedan al juntar las dos caras del surco (se veían manchas grises)
    w = np.clip((0.085 - np.abs(P[:, 0])) / 0.035, 0, 1) * np.clip((P[:, 2] + 0.0) / 0.03, 0, 1) * np.clip((P[:, 1] - y0 + 0.02) / 0.03, 0, 1) * np.clip((y1 + 0.02 - P[:, 1]) / 0.03, 0, 1)
    m.smooth(60, 0.5, w)


def wrinkles(m, centers, amp, freq):
    n = m.normals()
    a = np.zeros(len(m.P))
    for c, r, axis in centers:
        d = m.P - c
        dist = np.linalg.norm(d, axis=1)
        fall = np.clip(1 - dist / r, 0, 1)
        t = d @ nz(axis)
        ph = t * freq + np.sin(d[:, 0] * 55 + d[:, 2] * 40) * 1.7
        a += fall * np.sin(ph) * amp
    m.P += n * a[:, None]


def concat(ms):
    ms = [m for m in ms if m is not None and len(m.T)]
    if not ms:
        return None
    off_ = np.cumsum([0] + [len(m.P) for m in ms])
    return Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.T + off_[i] for i, m in enumerate(ms)]),
                np.concatenate([m.W for m in ms]))


def ring_tube(path, rad, ns=8, closed=False, taper=None):
    path = np.array(path); n = len(path)
    T_ = np.gradient(path, axis=0)
    if closed:
        T_ = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-12
    up = np.array([0, 0, 1.0])
    verts, faces = [], []
    prev = None
    for i in range(n):
        t = T_[i]
        a = np.cross(t, up) if prev is None else prev - t * (prev @ t)
        if np.linalg.norm(a) < 1e-4:
            a = np.cross(t, np.array([1.0, 0, 0]))
        a = nz(a); b = np.cross(t, a); prev = a
        r = rad(i / max(n - 1, 1)) if callable(rad) else rad
        for k in range(ns):
            an = 2 * math.pi * k / ns
            verts.append(path[i] + (a * math.cos(an) + b * math.sin(an)) * r)
    m = n if closed else n - 1
    for i in range(m):
        j = (i + 1) % n
        for k in range(ns):
            a, b_, c, d = i * ns + k, i * ns + (k + 1) % ns, j * ns + (k + 1) % ns, j * ns + k
            faces += [(a, b_, c), (a, c, d)]
    if not closed:
        for end, flip in ((0, True), (n - 1, False)):
            c = len(verts); verts.append(path[end])
            for k in range(ns):
                a, b_ = end * ns + k, end * ns + (k + 1) % ns
                faces.append((c, b_, a) if flip else (c, a, b_))
    return np.array(verts), np.array(faces, int)


def weights_of(n, **kw):
    W = np.zeros((n, len(BONES)))
    for k, v in kw.items():
        W[:, BI[k]] = v
    return W


def src_mesh(o):
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = b2g(co.reshape(-1, 3))
    W_ = np.zeros((n, len(BONES)))
    names = [g.name for g in o.vertex_groups]
    for v in me.vertices:
        for g in v.groups:
            nm = names[g.group]
            if nm not in BI:
                nm = FALLBACK.get(nm, nm)
            if nm in BI:
                W_[v.index, BI[nm]] += g.weight
    W_ /= np.maximum(W_.sum(1, keepdims=True), 1e-9)
    me.calc_loop_triangles()
    T_ = np.array([t.vertices[:] for t in me.loop_triangles], int)
    return Mesh(co, T_, W_)


def pick(m, f):
    ok = f(m.P)
    T_ = m.T[ok[m.T].all(1)]
    return Mesh(m.P, T_, m.W).compact() if len(T_) else None


def decim(ob, ratio):
    md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_move_to_index(modifier='dec', index=0)
        bpy.ops.object.modifier_apply(modifier='dec')



# ================================================================ piezas: se juntan aquí y al final salen en una sola malla
NBN = len(BONES)
PIECES = []


def with_normals(m):
    """guarda las normales suaves junto a los pesos: así un corte de color no deja costura en la luz"""
    m.W = np.c_[m.W[:, :NBN], m.normals()]
    return m


def emit(name, mat, m, color=None, noao=False):
    if m is None or not len(m.T):
        return
    m = m.compact()
    N_ = m.W[:, NBN:NBN + 3] if m.W.shape[1] >= NBN + 3 else m.normals()
    N_ = N_ / (np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9)
    h, r, me, ty = MAT[mat]
    C = np.tile(np.array(lin(h)[:3]), (len(m.P), 1)) if color is None else color(m.P)
    PIECES.append(dict(name=name, mat=mat, P=m.P, T=m.T, W=m.W[:, :NBN], N=N_, C=C, r=r, me=me, ty=ty, noao=noao))


def weld(m, q=2e-5):
    k = np.round(m.P / q).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    T_ = inv.reshape(-1)[m.T]
    ok = (T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 0] != T_[:, 2])
    return Mesh(m.P[first], T_[ok], m.W[first])


def outward(m, ref):
    """orienta las caras: ref = direcciones hacia afuera por vértice"""
    a, b, c = (m.P[m.T[:, i]] for i in range(3))
    if (np.cross(b - a, c - a) * ref[m.T[:, 0]]).sum() < 0:
        m.T = m.T[:, [0, 2, 1]]
    return m


def closed_out(m):
    a, b, c = (m.P[m.T[:, i]] - m.P.mean(0) for i in range(3))
    if (np.cross(a, b) * c).sum() < 0:
        m.T = m.T[:, [0, 2, 1]]
    return m


def boundary(T_):
    d = {}
    for t in T_:
        for i in range(3):
            a, b = int(t[i]), int(t[(i + 1) % 3])
            if (b, a) in d:
                del d[(b, a)]
            else:
                d[(a, b)] = 1
    return list(d)


def loops(edges):
    nxt = {a: b for a, b in edges}
    out = []
    while nxt:
        a, b = next(iter(nxt.items())); L = [a]; del nxt[a]
        while b in nxt:
            L.append(b); b = nxt.pop(b)
        out.append(L)
    return out


class Surf:
    """superficie sobre la que se apoyan piezas: rayos desde afuera y pesos del punto más cercano"""
    def __init__(self, *ms):
        m = concat([Mesh(x.P, x.T, x.W[:, :NBN]) for x in ms])
        self.m = m
        self.b = BVHTree.FromPolygons([tuple(p) for p in m.P], [tuple(int(i) for i in t) for t in m.T])
        self.kd = KDTree(len(m.P))
        for i, p in enumerate(m.P):
            self.kd.insert(Vector(p.tolist()), i)
        self.kd.balance()

    def r(self, O, D, far=0.6):
        out = np.full(len(O), np.nan)
        for i, (o, d) in enumerate(zip(O, D)):
            h = self.b.ray_cast(Vector((o + d * far).tolist()), Vector((-d).tolist()), far)
            if h[0] is not None:
                out[i] = far - h[3]
        bad = np.isnan(out)
        if bad.any() and (~bad).any():      # rayo perdido: el valor del vecino
            gi = np.nonzero(~bad)[0]
            X = O + D * 0.1
            for i in np.nonzero(bad)[0]:
                out[i] = out[gi[np.argmin(((X[gi] - X[i]) ** 2).sum(1))]]
        return out

    def w(self, P_):
        out = np.zeros((len(P_), NBN))
        for i, p in enumerate(P_):
            nn = self.kd.find_n(Vector(p.tolist()), 6)
            for _, j, d in nn:
                k = 1 / (d + 0.002)
                out[i] += self.m.W[j] * k
        return out / out.sum(1, keepdims=True)

    def normal(self, p):
        return np.array(self.b.find_nearest(Vector(p.tolist()))[1])


# ---------------------------------------------------------------- cartas: (u, v) en metros -> origen y dirección del rayo
def flat_chart(back):
    z = 1.0 if back else -1.0
    return lambda q: (np.c_[q[:, 0], q[:, 1], np.full(len(q), -0.05)], np.tile([0.0, 0.0, z], (len(q), 1)))


def cyl_chart(a, b, front, R):
    ax = nz(b - a); e1 = nz(front - ax * (front @ ax)); e2 = np.cross(ax, e1)
    return lambda q: (a + ax * q[:, 1, None], e1 * np.cos(q[:, 0] / R)[:, None] + e2 * np.sin(q[:, 0] / R)[:, None])


def sph_chart(c, out, eu, R):
    out = nz(out); eu = nz(eu - out * (eu @ out)); ev = np.cross(out, eu)
    if ev[1] > 0:
        ev = -ev                                    # v crece hacia abajo
    return lambda q: (np.tile(c, (len(q), 1)), out * (np.cos(q[:, 0] / R) * np.cos(q[:, 1] / R))[:, None] + eu * np.sin(q[:, 0] / R)[:, None] + ev * (np.cos(q[:, 0] / R) * np.sin(q[:, 1] / R))[:, None])


# ---------------------------------------------------------------- contornos: distancia con signo (positivo adentro)
def seg_d(q, a, b):
    a, b = np.array(a, float), np.array(b, float); d = b - a
    t = np.clip(((q - a) @ d) / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(q - a - t[:, None] * d, axis=1)


def poly(pts, r=0.0):
    pts = np.array(pts, float)
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area < 0:
        pts = pts[::-1]
    n = len(pts)
    if r:                                           # esquinas redondeadas: se achica el polígono y se vuelve a inflar
        new = []
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            n1 = nz(np.array([-(b - a)[1], (b - a)[0]])); n2 = nz(np.array([-(c - b)[1], (c - b)[0]]))
            m = nz(n1 + n2); new.append(b + m * r / max(m @ n1, 0.35))
        pts = np.array(new)

    def sd(q):
        d = np.min([seg_d(q, pts[i], pts[(i + 1) % n]) for i in range(n)], axis=0)
        ins = np.zeros(len(q), bool)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            c = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
            x = (b[0] - a[0]) * (q[:, 1] - a[1]) / ((b[1] - a[1]) or 1e-12) + a[0]
            ins ^= c & (q[:, 0] < x)
        return np.where(ins, d, -d) + r
    sd.box = (pts.min(0) - r - 0.004, pts.max(0) + r + 0.004)
    return sd


def fit_base(S, chart, sd, t=0.0, order=(4, 3), res=0.006):
    """apoyo liso de una pieza dura: polinomio que copia la forma general del cuerpo sin sus bultos"""
    lo, hi = sd.box
    g = np.stack(np.meshgrid(np.arange(lo[0], hi[0] + res, res), np.arange(lo[1], hi[1] + res, res)), -1).reshape(-1, 2)
    g = g[sd(g) > -0.002]
    raw = S.r(*chart(g))
    c = (lo + hi) / 2; s = (hi - lo) / 2
    B_ = lambda q: np.stack([((q[:, 0] - c[0]) / s[0]) ** i * ((q[:, 1] - c[1]) / s[1]) ** j for i in range(order[0] + 1) for j in range(order[1] + 1)], 1)
    k, *_ = np.linalg.lstsq(B_(g), raw, rcond=1e-5)
    lift = max(0.0, np.percentile(raw - B_(g) @ k, 98) - 0.4 * t)
    f = lambda q: B_(np.clip(q, lo, hi)) @ k + lift
    f.raw = lambda q: S.r(*chart(q))
    return f


def bone_w(n, d):
    return weights_of(n, **{k: v / sum(d.values()) for k, v in d.items()})


def plate(name, mat, S, chart, sd, t, W=None, bevel=0.004, res=0.006, base=None, wall=0.35, extra=None, sink=0.006, order=(4, 3), paints=(), color=None):
    """pieza dura: contorno plano -> placa con canto vertical, bisel redondeado y cara lisa. Devuelve su apoyo + grosor (para poner cosas encima)"""
    base = base or fit_base(S, chart, sd, t, order)
    lo, hi = sd.box
    us, vs = np.linspace(lo[0], hi[0], max(3, int((hi[0] - lo[0]) / res) + 1)), np.linspace(lo[1], hi[1], max(3, int((hi[1] - lo[1]) / res) + 1))
    q = np.stack(np.meshgrid(us, vs), -1).reshape(-1, 2); nu = len(us)
    F = [f for j in range(len(vs) - 1) for i in range(nu - 1) for f in ((j * nu + i, j * nu + i + 1, j * nu + nu + i + 1), (j * nu + i, j * nu + nu + i + 1, j * nu + nu + i))]
    m = Mesh(np.c_[q, np.zeros(len(q))], np.array(F), np.zeros((len(q), NBN)))
    m, _ = m.clip(lambda P, W: sd(P[:, :2]))
    for k in (0.12, 0.4, 1.0):                      # anillos del bisel, para que el canto se lea nítido
        a, b = m.clip(lambda P, W: sd(P[:, :2]) - bevel * k)
        m = weld(concat([a, b]))
    uv = m.P[:, :2]
    d = np.clip(sd(uv), 0, None)
    prof = lambda d: t * (wall + (1 - wall) * np.sqrt(np.clip(1 - (1 - np.minimum(d / bevel, 1)) ** 2, 0, 1)))
    ex = extra or (lambda q: 0.0)
    O, D = chart(uv)
    top = Mesh(O + D * (base(uv) + prof(d) + ex(uv))[:, None], m.T, np.zeros((len(uv), NBN)))
    outward(top, D)
    mid = ((lo + hi) / 2)[None]
    wts = (lambda P_: np.tile(S.w((lambda o: o[0] + o[1] * base(mid)[:, None])(chart(mid)))[0], (len(P_), 1))) if W is None else (lambda P_: S.w(P_)) if W == 'cada' else (lambda P_: W(P_) if callable(W) else bone_w(len(P_), W))
    top.W = wts(top.P)
    # canto
    ed = np.array(boundary(top.T)); a, b = ed[:, 0], ed[:, 1]
    raw = base.raw(uv) if hasattr(base, 'raw') else base(uv)
    low = O + D * (np.minimum(raw, base(uv)) - sink)[:, None]
    n = len(ed); V_ = np.concatenate([top.P[a], top.P[b], low[b], low[a]]); i = np.arange(n)
    side_ = weld(Mesh(V_, np.concatenate([np.c_[i + n, i, i + 3 * n], np.c_[i + n, i + 3 * n, i + 2 * n]]), np.concatenate([top.W[a], top.W[b], top.W[b], top.W[a]])))
    emit(name + '_canto', mat, side_)
    with_normals(top)
    top.uv = uv
    if paints:
        rest = Mesh(top.P, top.T, np.c_[top.W, uv])
        for pm, f in paints:
            ins, rest = rest.clip(lambda P, W: f(W[:, -2:]))
            emit(f'{name}_{pm}', pm, ins)
        emit(name, mat, rest)
    else:
        emit(name, mat, top, color)
    out = lambda q: base(q) + t + ex(q)
    return out


def ribbon(name, mat, S, chart, path, w, lift, base=None, W=None, h=0.0012, n=None, closed=False):
    """línea en relieve: tira angosta con bordes caídos que sigue un camino (u, v)"""
    path = np.array(path, float)
    if n:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        x = np.linspace(0, s[-1], n); path = np.c_[np.interp(x, s, path[:, 0]), np.interp(x, s, path[:, 1])]
    tg = np.gradient(path, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nn = np.c_[-tg[:, 1], tg[:, 0]]
    K = ((-0.5, -h - 0.002), (-0.46, -h * 0.2), (-0.3, 0), (0.3, 0), (0.46, -h * 0.2), (0.5, -h - 0.002))
    V_, D_ = [], []
    bf = base or (lambda q: S.r(*chart(q)))
    r0 = bf(path)
    if base is None:                                 # sobre tela: suaviza el rayo a lo largo
        for _ in range(2):
            r0[1:-1] = (r0[:-2] + 2 * r0[1:-1] + r0[2:]) / 4
    for x, dz in K:
        q = path + nn * (w * x)
        O, D = chart(q)
        V_.append(O + D * ((r0 if base is None else bf(q)) + lift + dz)[:, None]); D_.append(D)
    m_, k = len(path), len(K)
    V_, D_ = np.stack(V_, 1).reshape(-1, 3), np.stack(D_, 1).reshape(-1, 3)
    F = [f for i in range(m_ - 1) for j in range(k - 1) for f in ((i * k + j, i * k + j + 1, i * k + k + j + 1), (i * k + j, i * k + k + j + 1, i * k + k + j))]
    m = outward(Mesh(V_, np.array(F), np.zeros((len(V_), NBN))), D_)
    m.W = S.w(V_) if W is None else W(V_) if callable(W) else bone_w(len(V_), W)
    emit(name, mat, m)


def dome(name, mat, S, chart, c, r, h, base, W=None, seg=12):
    """remache"""
    q, H = [c], [h]
    for k, hh in ((0.55, 0.85), (0.85, 0.5), (1.0, -0.001 / h)):
        for i in range(seg):
            a = 2 * math.pi * i / seg; q.append((c[0] + math.cos(a) * r * k, c[1] + math.sin(a) * r * k)); H.append(h * hh)
    q = np.array(q); O, D = chart(q); V_ = O + D * (base(np.tile(np.array(c, float), (len(q), 1))) + np.array(H))[:, None]
    F = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for j in range(2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        F += [f for i in range(seg) for f in ((a + i, b + i, b + (i + 1) % seg), (a + i, b + (i + 1) % seg, a + (i + 1) % seg))]
    m = outward(Mesh(V_, np.array(F), np.zeros((len(V_), NBN))), D)
    m.W = S.w(V_) if W is None else W(V_) if callable(W) else bone_w(len(V_), W)
    emit(name, mat, m)


def loop_strap(name, mat, S, c, axis, front, w, t, gap=0.0, W=None, n=56, tilt=0.0, arc=None, soft=3, y_of=None, far=0.3):
    """correa que rodea el cuerpo (o un arco de él): sección rectangular con cantos redondeados"""
    ax = nz(np.array(axis, float)); e1 = nz(np.array(front, float) - ax * (np.array(front, float) @ ax)); e2 = np.cross(ax, e1)
    closed = arc is None
    A = np.linspace(0, 2 * math.pi, n, endpoint=False) if closed else np.linspace(arc[0], arc[1], n)
    D = e1 * np.cos(A)[:, None] + e2 * np.sin(A)[:, None]
    off = np.array([(y_of(a) if y_of else 0.0) + tilt * math.cos(a) for a in A])
    R_ = []
    for x in (-0.45, 0.0, 0.45):
        O = c + ax * (off + x * w)[:, None]
        R_.append(S.r(O, D, far))
    R_ = np.max(R_, 0)
    base = R_.copy()
    for _ in range(soft * 6):
        sm = (np.roll(R_, 1) + np.roll(R_, -1)) / 2 if closed else np.r_[R_[0], (R_[:-2] + R_[2:]) / 2, R_[-1]]
        R_ = np.maximum(sm, base)
    K = ((-0.5, -0.004), (-0.5, 0.55), (-0.42, 1.0), (0.42, 1.0), (0.5, 0.55), (0.5, -0.004))
    V_ = np.stack([c + ax * (off + x * w)[:, None] + D * (R_ + gap + (h * t if h > 0 else h))[:, None] for x, h in K], 1).reshape(-1, 3)
    k = len(K); F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        F += [f for q in range(k - 1) for f in ((i * k + q, i * k + q + 1, j * k + q + 1), (i * k + q, j * k + q + 1, j * k + q))]
    m = outward(Mesh(V_, np.array(F), np.zeros((len(V_), NBN))), np.repeat(D, k, 0))
    m.W = S.w(V_) if W is None else W(V_) if callable(W) else bone_w(len(V_), W)
    # aristas vivas: la cara de arriba y los cantos no comparten normal
    top = np.isin(np.arange(k), (2, 3))
    fl = np.array([all(top[i % k] for i in f) for f in m.T])
    emit(name, mat, Mesh(m.P, m.T[fl], m.W)); emit(name + '_c', mat, Mesh(m.P, m.T[~fl], m.W))
    return lambda a: np.interp(a % (2 * math.pi) if closed else a, A, R_ + gap + t, period=2 * math.pi if closed else None)


def tube(name, mat, path, rad, W, ns=8, closed=False, cap=None):
    vv, ff = ring_tube(path, rad, ns, closed)
    m = closed_out(Mesh(vv, ff, np.zeros((len(vv), NBN))))
    m.W = W(vv) if callable(W) else bone_w(len(vv), W)
    emit(name, mat, m)


# ================================================================ mono: una sola superficie, ajustada
# silueta en V: cintura angosta y cadera más fina (como el boceto); solo el tronco, los brazos no se tocan
trk = wsum(WT, ['Pelvis', 'Spine', 'Torso2', 'Chest']) + 0.6 * wsum(WT, ['ThighL', 'ThighR'])
kx = np.interp(P[:, 1], [0.70, 0.79, 0.86, 0.94, 1.02, 1.10], [1.0, 0.92, 0.86, 0.80, 0.90, 1.0])
kz = np.interp(P[:, 1], [0.70, 0.79, 0.86, 0.94, 1.02, 1.10], [1.0, 0.95, 0.88, 0.84, 0.93, 1.0])
P[:, 0] *= 1 + (kx - 1) * np.clip(trk, 0, 1)
P[:, 2] = -0.025 + (P[:, 2] + 0.025) * (1 + (kz - 1) * np.clip(trk, 0, 1))
# hombros y trapecio más bajos: el casco queda separado del cuerpo y se ve el cuellito
e_n = np.hypot(P[:, 0] / 0.070, (P[:, 2] + 0.088) / 0.066)
up = np.clip(P[:, 1] - 1.150, 0, None) * np.clip((e_n - 0.75) / 0.25, 0, 1) * np.sqrt(1 - np.clip(WT[:, BI['Head']], 0, 1))
P[:, 1] -= up * 0.58
body = subsurf(P, G['body'], WT, 1)
body.smooth(1, 0.3)
full = Mesh(body.P.copy(), body.T.copy(), body.W.copy())
# en el medio del cuerpo los dos muslos pesan parejo: si no, agachado se abre un surco por detrás
tl_, tr_ = BONES.index('ThighL'), BONES.index('ThighR')
sh_ = full.W[:, tl_] + full.W[:, tr_]
k_ = np.clip(full.P[:, 0] * (1 if JT['ThighL'][0] > 0 else -1) / 0.07, -1, 1) * 0.5 + 0.5
c_ = np.abs(full.P[:, 0]) < 0.07
full.W[c_, tl_] = (sh_ * k_)[c_]; full.W[c_, tr_] = (sh_ * (1 - k_))[c_]


NC = (0.0, -0.088)                                    # eje del cuello (x, z) y óvalo donde se abre el mono
neck_e = lambda P: np.hypot(P[:, 0] / 0.070, (P[:, 2] - NC[1]) / 0.066)


def under_glove(P, W):
    out = np.full(len(P), 1.0)
    for s in 'LR':
        m = wsum(W, ['Forearm' + s, 'ForearmTw' + s, 'Hand' + s]) > 0.5
        out[m] = np.minimum(out[m], 0.90 - arm_t(P[m], s))
    return out


suit, _ = full.clip(lambda P, W: np.where(P[:, 1] > 1.15, np.minimum((neck_e(P) - 1.10) * 0.07, (0.42 - W[:, BI['Head']]) * 0.1), 0.05))
suit, _ = suit.clip(lambda P, W: 1.236 - P[:, 1])
suit, _ = suit.clip(under_glove)
suit, _ = suit.clip(lambda P, W: np.where(wsum(W, ARMS) > 0.4, 1.0, P[:, 1] - 0.185))
armw = wsum(suit.W, ARMS)
offs = np.where(armw > 0.5, 0.008, 0.009)
offset_layer(suit, offs, 7, 0.85, np.where(armw > 0.5, 0.5, 0.9))
fill_back(suit, 0.73, 0.86, 0.11)
suit.smooth(2, 0.4)
wrinkles(suit, [(JT['Forearm' + s], 0.07, JT['Hand' + s] - JT['UpperArm' + s]) for s in 'LR'] +
         [(JT['Shin' + s] + np.array([0, 0.0, 0.05]), 0.075, np.array([0, 1.0, 0.1])) for s in 'LR'] +
         [(JT['Thigh' + s] + np.array([0, -0.02, -0.07]), 0.075, np.array([0.3, 1.0, 0])) for s in 'LR'] +
         [(np.array([0, 0.915, 0.0]), 0.15, np.array([0, 1.0, 0.2]))], 0.0016, 230)
with_normals(suit)
S0 = Surf(suit)


def concat_fields(ms):
    return concat(ms)


def paint(m, mat, rules, prefix):
    """rules: [(material, [campo, ...])]: cada campo recorta por separado (bordes rectos); lo que queda es `mat`"""
    rest = m
    for i, (mm, fs) in enumerate(rules):
        inside, out = rest, []
        for f in fs if isinstance(fs, (list, tuple)) else [fs]:
            if inside is None:
                break
            inside, o = inside.clip(f)
            out.append(o)
        emit(f'{prefix}_{mm}_{i}', mm, inside)
        rest = concat(out)
        if rest is None:
            return
    emit(f'{prefix}_base', mat, rest)


not_arm = lambda P, W: 0.5 - wsum(W, ARMS)
YB = 0.872                                                                         # cinturón
yoke_f = lambda P: 1.050 + 0.62 * np.abs(P[:, 0])                                  # canesú azul en V por delante
yoke_b = lambda P: 1.105 - 0.9 * P[:, 0] ** 2 + 0.0
yoke = lambda P: np.where(P[:, 2] < -0.05, yoke_f(P), yoke_b(P) + 0.0)
is_yoke = lambda P, W: P[:, 1] - np.interp(np.clip(P[:, 2], -0.09, -0.02), [-0.09, -0.02], [0, 1]) * (yoke_b(P) - yoke_f(P)) - yoke_f(P)


bs_f = lambda P, W: np.abs(P[:, 0]) - 0.062 - (P[:, 1] - 0.88) * 0.24
back_side = lambda P, W: P[:, 2] + 0.02


def edge(f, w=0.0011):                               # línea a lo largo de f = 0: dos cortes rectos (no |f|, que sale dentado)
    return [lambda P, W: w - f(P, W), lambda P, W: w + f(P, W)]


pants = lambda P, W: np.where(wsum(W, ARMS) > 0.5, -1.0, YB - P[:, 1])
sleeve = lambda P, W: wsum(W, ARMS) - 0.5
paint(suit, 'Naranja', [('Azul', [pants]),
                        ('Costura', [not_arm] + edge(is_yoke)), ('Azul', [not_arm, is_yoke]),
                        ('Costura', [lambda P, W: np.abs(P[:, 0]) - 0.105] + edge(sleeve, 0.02)),
                        ('Azul', [not_arm, back_side] + edge(bs_f, 0.0060)),
                        ('Panal', [not_arm, lambda P, W: np.abs(P[:, 0]) - 0.046])], 'Mono')

# ================================================================ guantes y botas (del esquiador v5) 
src = {o.name[3:]: o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('V3_')}


def pick(m, f):
    ok = f(m.P); T_ = m.T[ok[m.T].all(1)]
    return Mesh(m.P, T_, m.W).compact() if len(T_) else None


def decim(m, ratio):
    me = bpy.data.meshes.new('d'); me.from_pydata([tuple(p) for p in m.P], [], [tuple(int(i) for i in t) for t in m.T])
    ob = bpy.data.objects.new('d', me); bpy.context.collection.objects.link(ob)
    md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh(); m2.calc_loop_triangles()
    P2 = np.array([v.co[:] for v in m2.vertices]); T2 = np.array([t.vertices[:] for t in m2.loop_triangles], int)
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True)
    kd = KDTree(len(m.P))
    for i, p in enumerate(m.P):
        kd.insert(Vector(p.tolist()), i)
    kd.balance()
    return Mesh(P2, T2, np.array([m.W[kd.find(Vector(p.tolist()))[1]] for p in P2]))


BOOT = []


def bota_corta(m):
    """la bota del v5 llegaba a media pierna: caña más baja y todo un 12 % más angosto. La suela no cambia de largo ni de altura, así calza en la fijación"""
    P_ = m.P.copy(); y0 = 0.120
    for s, k in ((1, 'L'), (-1, 'R')):
        i = P_[:, 0] * s > 0; p = P_[i]; K_, F_ = JT['Shin' + k], JT['Foot' + k]
        eje = lambda y: F_[None] + (K_ - F_)[None] * ((y - F_[1]) / (K_[1] - F_[1]))[:, None]      # centro de la pierna a esa altura
        t = np.clip((p[:, 1] - y0) / 0.06, 0, 1); t = t * t * (3 - 2 * t)
        y1 = np.where(p[:, 1] > y0, y0 + (p[:, 1] - y0) * 0.62, p[:, 1])
        c0, c1 = eje(np.maximum(p[:, 1], y0)), eje(np.maximum(y1, y0))
        P_[i] = np.c_[c1[:, 0] + (p[:, 0] - c0[:, 0]) * 0.88, y1, c1[:, 2] + (p[:, 2] - c0[:, 2]) * (1 - 0.10 * t)]
    return Mesh(P_, m.T, m.W)


near_hand = lambda p: (np.linalg.norm(p - JT['HandL'], axis=1) < 0.125) | (np.linalg.norm(p - JT['HandR'], axis=1) < 0.125)
for nm, mat, rt in (('Gloves', 'Guante', 0.8), ('GloveSeam', 'GuanteN', 0.6)):
    m = pick(weld(src_mesh(src[nm])), near_hand)
    if m:
        emit('g_' + nm, mat, decim(m, rt))
for nm, mat, rt in (('Boots', 'Bota', 0.7), ('BootSole', 'Suela', 0.3), ('BootStrap', 'BotaN', 0.75), ('Metal', 'Metal', 0.7)):
    m = pick(weld(src_mesh(src[nm])), lambda p: p[:, 1] < 0.42)
    if m:
        m = bota_corta(decim(m, rt)); BOOT.append(m)
        emit('b_' + nm, mat, m)
S1 = Surf(suit, BOOT[0])                              # mono + caña de la bota: la canillera monta por encima
S_T = Surf(suit.clip(lambda P, W: 0.5 - wsum(W, ARMS))[0])      # tronco sin brazos

# ================================================================ protecciones
A3 = lambda *x: np.array(x, float)
Q2 = lambda *x: np.array([x], float)
FR, BK = flat_chart(False), flat_chart(True)

# ---- costuras y cierre
ribbon('cierre_b', 'Negro', S0, FR, [(0, 1.05), (0, YB)], 0.0105, 0.0022, n=36)
ribbon('cierre', 'Cierre', S0, FR, [(0, 1.05), (0, YB)], 0.0042, 0.0036, n=36)


def dashes(name, chart, path, S=S0, lift=0.0012, dash=0.0075, gap=0.0065, w=0.0017):
    path = np.array(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    at = lambda x: np.array([np.interp(x, s, path[:, 0]), np.interp(x, s, path[:, 1])])
    V_, F, D_ = [], [], []
    x = gap
    while x + dash < s[-1]:
        a, b = at(x), at(x + dash); t = nz(b - a); q = np.array([-t[1], t[0]]) * w / 2
        i = len(V_); V_ += [a - q, b - q, b + q, a + q]; F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]; x += dash + gap
    V_ = np.array(V_); O, D = chart(V_); P_ = O + D * (S.r(O, D) + lift)[:, None]
    m = outward(Mesh(P_, np.array(F), S.w(P_)), D)
    emit(name, 'Hilo', m, noao=True)


dashes('hilo_v1', FR, [(-0.120, 1.112), (-0.06, 1.076), (0, 1.038), (0.06, 1.076), (0.120, 1.112)])
for s in (1, -1):
    dashes(f'hilo_c{s}', FR, [(s * 0.094, 0.985), (s * 0.062, 0.945), (s * 0.044, 0.90), (s * 0.040, YB + 0.012)])
    dashes(f'hilo_b{s}', BK, [(s * 0.056, 1.085), (s * 0.049, 0.98), (s * 0.048, YB + 0.012)])

LIMB = {}
for s, k in ((1, 'L'), (-1, 'R')):
    # ---- hombreras: domo grande con arco naranjo y faldón por debajo
    sc = A3(s * 0.146, 1.122, -0.062)
    ch = sph_chart(sc, A3(s * 0.74, 0.67, -0.03), A3(0, 0, -1), 0.088)
    fl_sd = poly([(-0.068, 0.020), (0.068, 0.020), (0.075, 0.090), (0.036, 0.121), (-0.036, 0.121), (-0.075, 0.090)], 0.012)
    plate(f'faldon{k}', 'CarbonoB', S0, ch, fl_sd, 0.0085, {'UpperArm' + k: 0.85, 'Chest': 0.15}, bevel=0.005, order=(4, 3))
    def W_h(P_, k=k):                                 # el borde de adentro va pegado al pecho y solo el de afuera sigue al brazo: no se levanta al adelantarlo
        a = np.interp(np.abs(P_[:, 0]), [0.095, 0.205], [0.0, 0.42]); W_ = np.zeros((len(P_), NBN)); W_[:, BI['UpperArm' + k]] = a; W_[:, BI['Chest']] = 1 - a
        return W_
    cap_sd = poly([(-0.062, -0.078), (0.062, -0.078), (0.093, -0.016), (0.088, 0.066), (-0.088, 0.066), (-0.093, -0.016)], 0.020)
    cb = fit_base(S0, ch, cap_sd, 0.0)
    cbase = lambda q, cb=cb: cb(q) + 0.010
    cbase.raw = cb.raw
    ct = plate(f'hombrera{k}', 'Carbono', S0, ch, cap_sd, 0.017, W_h, bevel=0.009, base=cbase, extra=lambda q: 0.008 * np.clip(1 - (q[:, 0] / 0.095) ** 2, 0, 1) * np.clip(1 - (q[:, 1] / 0.095) ** 2, 0, 1), sink=0.004)
    a_ = np.linspace(-1, 1, 25)
    for f_ in (1, -1):                                # arco naranjo que sube por el lomo: uno se ve de frente y otro de atrás
        ribbon(f'arco{k}', 'PNaranja', S0, ch, np.c_[f_ * (0.034 + 0.022 * (1 - a_ ** 2)), a_ * 0.056 - 0.010], 0.0100, 0.0016, base=ct, W=W_h)

    # ---- antebrazo: placa por fuera con línea naranja y dos remaches
    E_, H_ = JT['Forearm' + k], JT['Hand' + k]
    ln = np.linalg.norm(H_ - E_)
    cf = cyl_chart(E_, H_, A3(s * 1.0, 0.45, 0.05), 0.045)
    v0, v1 = 0.13 * ln, 0.76 * ln
    g_sd = poly([(-0.030, v0 + 0.012), (0.0, v0 - 0.010), (0.030, v0 + 0.012), (0.036, v0 + 0.05), (0.029, v1), (-0.029, v1), (-0.036, v0 + 0.05)], 0.008)
    gt = plate(f'antebrazo{k}', 'Carbono', S0, cf, g_sd, 0.0095, {'Forearm' + k: 1}, bevel=0.0045, extra=lambda q: 0.0035 * np.clip(1 - (q[:, 0] / 0.034) ** 2, 0, 1))
    ribbon(f'antebrazo_l{k}', 'PNaranja', S0, cf, [(0, v0 + 0.018), (0, v1 - 0.018)], 0.0075, 0.0014, base=gt, W={'Forearm' + k: 1}, n=16)
    for v in (v0 + 0.008, v1 - 0.008):
        dome(f'remache{k}', 'Acero', S0, cf, (0, v), 0.0042, 0.0026, gt, {'Forearm' + k: 1})
    loop_strap(f'puno{k}', 'PNaranja', S0, E_ + (H_ - E_) * 0.835, H_ - E_, A3(s, 0, 0), 0.019, 0.0035, n=40, far=0.09)
    dashes(f'hilo_m{k}', cyl_chart(JT['UpperArm' + k], E_, A3(s * 0.3, 0.1, -1), 0.05), [(0, 0.05), (0, 0.175)])
    dashes(f'hilo_n{k}', cyl_chart(JT['UpperArm' + k], E_, A3(s * 0.3, 0.1, 1), 0.05), [(0, 0.05), (0, 0.175)])

    # ---- canillera con filo de acero, y rodillera naranja con marco
    K_, F_ = JT['Shin' + k], JT['Foot' + k]
    cs = cyl_chart(K_, F_, A3(s * 0.10, 0.0, -1), 0.055)
    s_sd = poly([(-0.036, 0.012), (0.036, 0.012), (0.041, 0.060), (0.034, 0.195), (0.025, 0.228), (-0.025, 0.228), (-0.034, 0.195), (-0.041, 0.060)], 0.010)
    st = plate(f'canillera{k}', 'Carbono', S1, cs, s_sd, 0.013, {'Shin' + k: 1}, bevel=0.005, order=(4, 4), extra=lambda q: 0.007 * np.clip(1 - np.abs(q[:, 0]) / 0.034, 0, 1))
    ribbon(f'canillera_l{k}', 'Acero', S1, cs, [(0, 0.056), (0, 0.214)], 0.0055, 0.0012, base=st, W={'Shin' + k: 1}, n=20)
    ck = sph_chart(K_ + A3(0, 0.0, 0.03), A3(s * 0.08, 0.10, -1), A3(1, 0, 0), 0.075)
    kw = {'Shin' + k: 0.6, 'Thigh' + k: 0.4}
    k_sd = poly([(-0.034, -0.056), (0.034, -0.056), (0.047, -0.030), (0.044, 0.030), (0.028, 0.050), (-0.028, 0.050), (-0.044, 0.030), (-0.047, -0.030)], 0.010)
    kt = plate(f'rodilla{k}', 'CarbonoB', S0, ck, k_sd, 0.015, kw, bevel=0.006, order=(4, 4))
    o_sd = poly([(-0.022, -0.042), (0.022, -0.042), (0.033, -0.024), (0.029, 0.022), (0.017, 0.036), (-0.017, 0.036), (-0.029, 0.022), (-0.033, -0.024)], 0.007)
    plate(f'rodilla_n{k}', 'PNaranja', S0, ck, o_sd, 0.0042, kw, bevel=0.0032, base=kt, sink=0.002)
    # correas de la canillera
    for i_, v in enumerate((0.070, 0.150)):
        loop_strap(f'correa{k}{i_}', 'Correa', S0, K_ + nz(F_ - K_) * v, F_ - K_, A3(s * 0.1, 0, -1), 0.0125, 0.0035, arc=(0.62, 2 * math.pi - 0.62), n=40, far=0.12, W={'Shin' + k: 1} if i_ else None)
    cb2 = cyl_chart(K_, F_, A3(s * 0.75, 0.0, 0.65), 0.055)
    plate(f'hebilla{k}', 'Acero', S0, cb2, poly([(-0.008, 0.062), (0.008, 0.062), (0.008, 0.078), (-0.008, 0.078)], 0.002), 0.0065, bevel=0.002, res=0.004)
    # costura lateral del pantalón
    dashes(f'hilo_p{k}', cyl_chart(JT['Thigh' + k], K_, A3(s, 0, 0.1), 0.08), [(0, 0.03), (0, 0.30)])

# ---- peto
p_sd = poly([(-0.086, 1.152), (-0.052, 1.166), (0.052, 1.166), (0.086, 1.152), (0.082, 1.10), (0.066, 1.032), (0.036, 1.012), (-0.036, 1.012), (-0.066, 1.032), (-0.082, 1.10)], 0.007)
pt = plate('peto', 'Carbono', S0, FR, p_sd, 0.0125, {'Chest': 1}, bevel=0.0055, order=(4, 3), extra=lambda q: 0.005 * np.clip(1 - np.abs(q[:, 0]) / 0.075, 0, 1))
plate('peto_t', 'PNaranja', S0, FR, poly([(-0.0255, 1.127), (0.0255, 1.127), (0.0, 1.060)], 0.003), 0.0032, {'Chest': 1}, bevel=0.0022, base=pt, sink=0.003, res=0.004)
for s in (1, -1):                                     # dos cortes que marcan los pectorales
    ribbon(f'peto_c{s}', 'Negro', S0, FR, [(s * 0.066, 1.128), (s * 0.050, 1.082), (s * 0.040, 1.036)], 0.0026, 0.0004, base=pt, W={'Chest': 1}, n=16)

# ---- cinturón y hebilla
cc = A3(0, YB, -0.02)
loop_strap('cinturon', 'Negro', S_T, cc, A3(0, 1, 0), A3(0, 0, -1), 0.026, 0.0045, n=72)
hz = lambda q, z=float(np.max(S_T.r(*FR(Q2(0, YB)))) ) + 0.0045: np.full(len(q), z)
plate('hebilla', 'Acero', S0, FR, poly([(-0.0215, YB - 0.018), (0.0215, YB - 0.018), (0.0215, YB + 0.018), (-0.0215, YB + 0.018)], 0.004), 0.0060, bevel=0.0025, base=hz, sink=0.012, res=0.006)
plate('hebilla2', 'Marco', S0, FR, poly([(-0.0135, YB - 0.010), (0.0135, YB - 0.010), (0.0135, YB + 0.010), (-0.0135, YB + 0.010)], 0.002), 0.0072, bevel=0.0012, base=hz, res=0.005)

# ---- espaldar: placa con el número y cinco vértebras que se montan como escamas
b_sd = poly([(-0.056, 1.166), (-0.028, 1.176), (0.028, 1.176), (0.056, 1.166), (0.046, 1.062), (-0.046, 1.062)], 0.007)
all_sd = poly([(-0.056, 1.176), (0.056, 1.176), (0.040, 0.866), (-0.040, 0.866)])
bb = fit_base(S0, BK, all_sd, 0.0, order=(2, 5), res=0.009)
hump = lambda q: 0.004 * np.clip(1 - (q[:, 0] / 0.05) ** 2, 0, 1)
bt = plate('espaldar', 'Carbono', S0, BK, b_sd, 0.014, {'Chest': 1}, bevel=0.0055, base=bb, extra=hump)
n_sd = poly([(-0.0345, 1.158), (0.0345, 1.158), (0.0345, 1.092), (-0.0345, 1.092)], 0.007)
nt = plate('dorsal', 'Blanco', S0, BK, n_sd, 0.0026, {'Chest': 1}, bevel=0.0018, base=bt, sink=0.003)
# (visto desde atrás la derecha es +x)
one = [(-0.0105, 1.1025), (0.0085, 1.1025), (0.0165, 1.1480), (0.0070, 1.1480), (-0.0130, 1.1395), (-0.0115, 1.1310), (0.0035, 1.1355)]
one = [(-0.0065, 1.1015), (0.0055, 1.1015), (0.0140, 1.1490), (0.0045, 1.1490), (-0.0150, 1.1370), (-0.0132, 1.1268), (0.0002, 1.1345)]
plate('uno', 'Tinta', S0, BK, poly(one, 0.0), 0.0014, {'Chest': 1}, bevel=0.0008, base=nt, sink=0.002, res=0.004)
SEG = 5
y1 = 1.066
for i in range(SEG):
    hh = 0.0415; y0 = y1 - hh; w1, w0 = 0.0455 - i * 0.0030, 0.0425 - i * 0.0032
    sd_ = poly([(-w1, y1), (w1, y1), (w0, y0 + 0.004), (w0 - 0.014, y0 - 0.004), (-w0 + 0.014, y0 - 0.004), (-w0, y0 + 0.004)], 0.005)
    ex = lambda q, y0=y0, y1=y1: hump(q) + 0.0065 * np.clip((y1 - q[:, 1]) / (y1 - y0), 0, 1.1)       # el borde de abajo se levanta sobre la siguiente
    wt = S0.w(A3(0, (y0 + y1) / 2, 0.05)[None])[0]
    wd = {BONES[j]: v for j, v in enumerate(wt) if v > 0.02}
    vt = plate(f'vertebra{i}', 'CarbonoB' if i % 2 == 0 else 'Carbono', S0, BK, sd_, 0.0085, wd, bevel=0.004, base=bb, extra=ex)
    x_ = np.linspace(-1, 1, 13)
    ribbon(f'vertebra_l{i}', 'PNaranja', S0, BK, np.c_[x_ * (w0 - 0.011), y0 + 0.0155 + 0.004 * (1 - x_ ** 2)], 0.0048, 0.0012, base=vt, W=wd)
    y1 = y0 + 0.0015
for s in (1, -1):                                     # correas del espaldar a las hombreras
    ribbon(f'tirante{s}', 'Correa', S0, BK, [(s * 0.044, 1.142), (s * 0.080, 1.166), (s * 0.118, 1.184)], 0.0135, 0.0045, n=14, h=0.003)

# ================================================================ cabeza: solo la parte que se ve bajo las antiparras
eyeT = [head_xf(eyeR_c), head_xf(eyeL_c)]
MOUTH = head_xf((B['oris01'][1] + B['oris05'][1]) / 2)
hb = (P[:, 1] > 1.15)
hq = [f for f in G['body'] if all(hb[i] and WT[i, BI['Head']] > 0.5 for i in f)]
hd = subsurf(P, hq, WT, 1)
HEAD = Mesh(hd.P.copy(), hd.T.copy(), hd.W.copy())
hd.W[:] = 0; hd.W[:, BI['Head']] = 1
with_normals(hd)
hd, _ = hd.clip(lambda P, W: -0.135 - P[:, 2])
hd, _ = hd.clip(lambda P, W: np.minimum(np.minimum(P[:, 1] - 1.249, 1.375 - P[:, 1]), 0.070 - np.abs(P[:, 0])))


def lip_curve(x):
    return MOUTH[1] - 0.0008 + 0.0030 * (x / 0.023) ** 2        # comisuras apenas arriba


def lips(P, W):
    dx = P[:, 0] / 0.0245; dy = P[:, 1] - lip_curve(P[:, 0])
    bow = 0.0016 * np.cos(np.clip(P[:, 0] / 0.0085, -1, 1) * math.pi)
    v = np.minimum(0.0052 * (1 - dx ** 2) - bow * 0.8 - dy, dy + 0.0075 * (1 - dx ** 2))
    return np.where(P[:, 2] < MOUTH[2] + 0.028, np.minimum(v, (1 - np.abs(dx)) * 0.02), -0.01)


def mouth_line(P, W):
    dx = P[:, 0] / 0.0225
    return np.where(P[:, 2] < MOUTH[2] + 0.02, np.minimum(0.0008 - np.abs(P[:, 1] - lip_curve(P[:, 0])), (1 - np.abs(dx)) * 0.02), -0.01)


def skin_color(base, k=1.0):
    base = np.array(lin(base)[:3])

    def f(P_):
        x, y, z = np.abs(P_[:, 0]), P_[:, 1], P_[:, 2]
        g = lambda cx, cy, r: np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / r ** 2)
        blush = 0.55 * g(0.045, 1.318, 0.020) + 0.6 * g(0.0, 1.325, 0.014)
        beard = 0.5 * np.clip((1.300 - y) / 0.018, 0, 1) + 0.35 * g(0.0, 1.300, 0.018)
        C = np.tile(base, (len(P_), 1))
        C = C * (1 - blush[:, None] * k * (1 - np.array([1.08, 0.72, 0.68])))
        return C * (1 - beard[:, None] * k * (1 - np.array([0.62, 0.62, 0.66])))
    return f


for nm, f in (('Boca', mouth_line), ('Labio', lips)):
    ins, hd = hd.clip(f)
    emit('cara_' + nm, nm, ins)
emit('cara', 'Piel', hd, skin_color(MAT['Piel'][0]))

# ================================================================ casco
HC = A3(0, 1.372, -0.108)
ELL = ((A3(0, 1.387, -0.104), A3(0.1045, 0.126, 0.136)), (A3(0, 1.292, -0.138), A3(0.0835, 0.070, 0.115)))


def helm_F(p, grow=0.0):
    f = [(np.linalg.norm((p - c) / (r + grow), axis=1) - 1) * (r.min() + grow) for c, r in ELL]
    k = 0.045; h = np.clip(0.5 + 0.5 * (f[1] - f[0]) / k, 0, 1)
    return f[1] * (1 - h) + f[0] * h - k * h * (1 - h)


def helm_r(D, grow=0.0):
    a, b = np.full(len(D), 0.02), np.full(len(D), 0.3)
    for _ in range(26):
        m = (a + b) / 2; ins = helm_F(HC + D * m[:, None], grow) < 0
        a = np.where(ins, m, a); b = np.where(ins, b, m)
    return a


def sphere(na, ne, grow=0.0):
    A = np.linspace(0, 2 * math.pi, na, endpoint=False); E = np.linspace(-math.pi / 2, math.pi / 2, ne + 1)[1:-1]
    D = np.array([[math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)] for e in E for a in A] + [[0, 1.0, 0]])
    F = [f for j in range(len(E) - 1) for i in range(na) for f in ((j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na), (j * na + i, (j + 1) * na + (i + 1) % na, (j + 1) * na + i))]
    F += [((len(E) - 1) * na + i, (len(E) - 1) * na + (i + 1) % na, len(D) - 1) for i in range(na)]
    V_ = HC + D * helm_r(D, grow)[:, None]
    return outward(Mesh(V_, np.array(F), bone_w(len(V_), {'Head': 1})), D)


win = poly([(-0.066, 1.420), (0.066, 1.420), (0.068, 1.345), (0.061, 1.285), (0.037, 1.2565), (-0.037, 1.2565), (-0.061, 1.285), (-0.068, 1.345)], 0.016)
window = lambda P, W: np.where(P[:, 2] < -0.115, win(P[:, :2]), -0.02)
rim_y = lambda P: 1.2290 + np.interp(P[:, 2], [-0.24, -0.16, -0.06, 0.0], [0.0, 0.004, 0.028, 0.034])      # borde de abajo: sube hacia la nuca
above = lambda P, W: P[:, 1] - rim_y(P)
shell = with_normals(sphere(112, 76))
_, shell = shell.clip(window)
shell, _ = shell.clip(above)
SH = Surf(shell)
fullshell = sphere(90, 60)
SHF = Surf(fullshell)
stripe_w = lambda P: np.interp(P[:, 2], [-0.24, -0.10, 0.03], [0.0165, 0.0175, 0.0215])
up_ = lambda P, W: np.maximum(P[:, 1] - 1.32, P[:, 2] + 0.08)
st_ = lambda g, d: [up_, lambda P, W: stripe_w(P) + d - P[:, 0], lambda P, W: stripe_w(P) + d + P[:, 0]]
jawseam = lambda P, W: P[:, 1] - np.interp(P[:, 2], [-0.20, -0.11, -0.03, 0.03], [1.352, 1.338, 1.300, 1.215])      # sale por el borde de abajo, sin cortarse
paint(shell, 'Casco', [('CascoN', st_(0, 0)), ('Goma', st_(0, 0.0022)), ('Goma', edge(jawseam, 0.0011))], 'casco')
# forro oscuro por dentro y goma en los bordes
inner = sphere(48, 34, -0.011)
_, inner = inner.clip(window); inner, _ = inner.clip(above)
inner.T = inner.T[:, [0, 2, 1]]
emit('forro', 'Forro', inner, noao=True)
for i_, L in enumerate(loops(boundary(weld(Mesh(shell.P, shell.T, shell.W[:, :NBN])).T))):
    pp = weld(Mesh(shell.P, shell.T, shell.W[:, :NBN])).P[L]
    if len(L) < 40:
        continue
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[pp, pp[:1]], axis=0), axis=1))]
    x = np.linspace(0, s_[-1], 110, endpoint=False); q = np.r_[pp, pp[:1]]
    pp = np.stack([np.interp(x, s_, q[:, i]) for i in range(3)], 1)
    for _ in range(2):
        pp = (np.roll(pp, 1, 0) + 2 * pp + np.roll(pp, -1, 0)) / 4
    c = pp.mean(0); pp = pp + (HC - pp) / np.linalg.norm(HC - pp, axis=1, keepdims=True) * 0.0035
    tube(f'burlete{i_}', 'Goma', pp, 0.0048, {'Head': 1}, 8, closed=True)
HW = {'Head': 1}
FC = flat_chart(False)
hbase = lambda q: SHF.r(*FC(q)); hbase.raw = hbase
plate('chapa', 'Acero', SHF, FC, poly([(-0.016, 1.2420), (0.016, 1.2420), (0.016, 1.2455), (-0.016, 1.2455)], 0.0015), 0.0012, HW, bevel=0.001, base=hbase, res=0.004, sink=0.002)
# aleta de carbono: nace arriba y baja por la nuca
ang = lambda q: q
fin_ch = lambda q: (np.tile(HC, (len(q), 1)), np.c_[np.sin(q[:, 0] / 0.12), np.cos(q[:, 0] / 0.12) * np.cos(q[:, 1] / 0.12), np.cos(q[:, 0] / 0.12) * np.sin(q[:, 1] / 0.12)])
fb = lambda q: SHF.r(*fin_ch(q)); fb.raw = fb
v_ = np.linspace(0, 1, 9)
hw = np.interp(v_, [0, 0.15, 0.5, 0.85, 1], [0.0035, 0.0085, 0.0115, 0.0085, 0.003])
vv = 0.012 + v_ * 0.232
fin_sd = poly(list(zip(hw, vv)) + list(zip(-hw[::-1], vv[::-1])), 0.002)
plate('aleta', 'Carbono', SHF, fin_ch, fin_sd, 0.0075, HW, bevel=0.0035, base=fb, res=0.004, extra=lambda q: 0.0125 * np.clip(1 - np.abs(q[:, 0]) / 0.0125, 0, 1) * np.interp(q[:, 1], [0.012, 0.06, 0.19, 0.245], [0, 0.7, 1, 0.15]))

# ---- antiparras: lente curva con muesca para la nariz, marco grueso y correa por fuera del casco
gy = float(eyeT[0][1]) + 0.010
faceS = Surf(Mesh(HEAD.P, HEAD.T, HEAD.W), Mesh(shell.P, shell.T, shell.W[:, :NBN]))
A_MAX, NA, NY = math.radians(60), 60, 14
angs = np.linspace(-A_MAX, A_MAX, NA); e_ = np.abs(angs) / A_MAX
yt = gy + 0.044 - 0.010 * e_ ** 4
yb = gy - 0.037 + 0.014 * e_ ** 5 + 0.021 * np.exp(-(angs / 0.15) ** 2)
GC = A3(0, 0, -0.105)
gd = lambda a: A3(math.sin(a), 0, -math.cos(a))


def rad_at(a, y):
    return float(faceS.r((GC + [0, y, 0])[None], gd(a)[None], 0.3)[0])


need = np.array([max(rad_at(a, y) for y in np.linspace(b, t, 7)) for a, b, t in zip(angs, yb, yt)]) + 0.0065
R_ = need.copy()
for _ in range(120):
    R_[1:-1] = np.maximum((R_[:-2] + R_[2:]) / 2, need[1:-1])


def gog_pt(i, t, lift=0.0):
    r = R_[i] + lift + 0.006 * math.sin(math.pi * t)
    return GC + gd(angs[i]) * r + [0, yb[i] + (yt[i] - yb[i]) * t, 0]


lv = np.array([gog_pt(i, k / NY) for i in range(NA) for k in range(NY + 1)])
lf = [f for i in range(NA - 1) for k in range(NY) for f in ((i * (NY + 1) + k, (i + 1) * (NY + 1) + k, (i + 1) * (NY + 1) + k + 1), (i * (NY + 1) + k, (i + 1) * (NY + 1) + k + 1, i * (NY + 1) + k + 1))]


def lens_color(P_):
    t = np.clip((P_[:, 1] - (gy - 0.04)) / 0.084 + P_[:, 0] * 1.2, 0, 1)
    c = np.array([lin(h)[:3] for h in (0xd8245f, 0xff5a2a, 0xffc23a)])
    return np.stack([np.interp(t, [0.05, 0.5, 0.95], c[:, i]) for i in range(3)], 1)


emit('lente', 'Lente', outward(Mesh(lv, np.array(lf), bone_w(len(lv), HW)), lv - GC), lens_color, noao=True)
outl = ([gog_pt(i, 1.0) for i in range(NA)] + [gog_pt(NA - 1, t) for t in np.linspace(1, 0, 8)[1:-1]] +
        [gog_pt(i, 0.0) for i in range(NA - 1, -1, -1)] + [gog_pt(0, t) for t in np.linspace(0, 1, 8)[1:-1]])
outl = np.array(outl)
for _ in range(2):
    outl = (np.roll(outl, 1, 0) + 2 * outl + np.roll(outl, -1, 0)) / 4
tube('marco', 'Marco', outl, 0.0064, HW, 10, closed=True)
tube('marco2', 'Goma', outl + (GC + [0, gy, 0] - outl) * [0.05, 0, 0.05], 0.0085, HW, 8, closed=True)
strapR = loop_strap('correa_g', 'Correa', SHF, A3(0, gy + 0.004, -0.105), A3(0, 1, 0), A3(0, 0, -1), 0.024, 0.0035, arc=(A_MAX - 0.02, 2 * math.pi - A_MAX + 0.02), n=64, W=HW, far=0.3)
for s in (1, -1):                                     # herraje a cada lado, donde la correa toma el marco
    ch = cyl_chart(A3(0, gy + 0.004, -0.105), A3(0, gy + 1.0, -0.105), gd(s * (A_MAX + 0.07)), 0.12)
    gb = lambda q, ch=ch: SHF.r(*ch(q)); gb.raw = gb
    plate(f'herraje{s}', 'Marco', SHF, ch, poly([(-0.013, -0.016), (0.013, -0.016), (0.013, 0.016), (-0.013, 0.016)], 0.004), 0.0095, HW, bevel=0.003, base=gb)

# ================================================================ cuellito de tela: del mono al casco, con pliegues suaves y pespunte
NS, NR = 56, 24
rows, dirs = [], []
yl = np.linspace(0, 1, NR)
BY = []                                               # altura del mono alrededor del cuello, suavizada
for i in range(NS):
    a = 2 * math.pi * i / NS
    hit = S0.b.ray_cast(Vector((math.sin(a) * 0.070 * 1.34, 1.236, NC[1] - math.cos(a) * 0.066 * 1.34)), Vector((0, -1, 0)), 0.09)[0]
    BY.append(hit[1] if hit is not None else np.nan)
BY = np.array(BY); ok_ = ~np.isnan(BY); BY = np.interp(np.arange(NS), np.nonzero(ok_)[0], BY[ok_], period=NS)
BY0 = BY.copy()
for _ in range(3):
    BY0 = (np.roll(BY0, 1) + 2 * BY0 + np.roll(BY0, -1)) / 4
BY = np.min([BY, np.roll(BY, 1), np.roll(BY, -1)], 0)
for _ in range(4):
    BY = (np.roll(BY, 1) + 2 * BY + np.roll(BY, -1)) / 4
print('CUELLO', BY[::7].round(3).tolist(), flush=True)
for j, t in enumerate(yl):
    ring = []
    for i in range(NS):
        a = 2 * math.pi * i / NS; d = A3(math.sin(a), 0, -math.cos(a))
        q0 = A3(d[0] * 0.070 * 1.34, 1.232, NC[1] + d[2] * 0.066 * 1.34)
        p0 = A3(q0[0], BY[i] - 0.0030, q0[2])                                                       # apoya sobre el mono
        p1 = A3(d[0] * 0.0665, 1.250 + 0.014 * d[2], -0.108 + d[2] * 0.071)                        # entra bajo el casco
        k = t ** 0.42                                                                            # sale abierto y sube derecho
        p = np.array([p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * k])
        p += d * (0.0020 * math.sin(t * 19 + 1.2 * math.sin(a * 2)) * math.sin(math.pi * t) ** 0.7 + 0.0035 * math.exp(-((t - 0.04) / 0.05) ** 2))
        ring.append(p); dirs.append(d)
    rows.append(ring)
cu = np.array(rows).reshape(-1, 3)
cf_ = [f for j in range(NR - 1) for i in range(NS) for f in ((j * NS + i, j * NS + (i + 1) % NS, (j + 1) * NS + (i + 1) % NS), (j * NS + i, (j + 1) * NS + (i + 1) % NS, (j + 1) * NS + i))]
cm = outward(Mesh(cu, np.array(cf_), np.zeros((len(cu), NBN))), np.array(dirs))
cm.smooth(2, 0.35)
tk = np.repeat(yl, NS); cm.W[:, BI['Head']] = 0.75 * tk ** 1.3; cm.W[:, BI['Chest']] = 1 - 0.75 * tk ** 1.3
emit('cuello', 'Cuello', cm)
tube('cuello_borde', 'Correa', np.array([(math.sin(2 * math.pi * i / NS) * 0.070 * 1.36, BY0[i] + 0.0012, NC[1] - math.cos(2 * math.pi * i / NS) * 0.066 * 1.36) for i in range(NS)]), 0.0034, {'Chest': 1}, ns=8, closed=True)   # ribete donde el cuello nace del mono
CS = Surf(cm)
cych = cyl_chart(A3(0, 1.20, -0.098), A3(0, 1.30, -0.098), A3(0, 0, -1), 0.075)
for v in (0.014, 0.030):
    dashes(f'hilo_cu{v}', cych, [(x, v - 0.006 * math.cos(x / 0.075)) for x in np.linspace(-0.235, 0.235, 40)], S=CS)

for s, k in ((1, 'L'), (-1, 'R')):                   # bastones: mismo mango y misma punta que los del juego, curvados como los de velocidad
    q = POLE_P[POLE_P[:, 0] * s > 0]
    top, bot = q[q[:, 1] > q[:, 1].max() - 0.02].mean(0), q[q[:, 1] < q[:, 1].min() + 0.02].mean(0)
    g = GRIP_P[GRIP_P[:, 0] * s > 0].mean(0)
    print('BASTON', k, top.round(3).tolist(), bot.round(3).tolist(), 'mango', g.round(3).tolist(), flush=True)
    g = top + nz(top - bot) * 0.05
    d = bot - g
    out = nz(A3(s, 0, 0.55))
    t = np.linspace(0, 1, 40)
    bow = 0.050 * np.sin(math.pi * np.clip(t, 0, 1) ** 0.62) ** 1.2
    path = g + d * t[:, None] + out * bow[:, None]
    tube(f'baston{k}', 'Palo', path, lambda u: 0.0088 - 0.0030 * u, {'Hand' + k: 1}, 10)
    i0 = 5
    tube(f'baston_n{k}', 'PNaranja', path[i0:i0 + 5], 0.0096, {'Hand' + k: 1}, 10)
    c = path[-4]; ax = nz(path[-1] - path[-6]); e1 = nz(np.cross(ax, A3(0, 0, 1))); e2 = np.cross(ax, e1)
    V_, n = [], 20                                    # rodela cónica
    for r, h in ((0.006, -0.012), (0.030, 0.002), (0.031, 0.006), (0.006, 0.004)):
        V_ += [c + ax * h + (e1 * math.cos(a) + e2 * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    F = [f for j in range(3) for i in range(n) for f in ((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n), (j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))]
    m = closed_out(Mesh(np.array(V_), np.array(F), np.zeros((len(V_), NBN)))); m.W = bone_w(len(V_), {'Hand' + k: 1})
    emit(f'rodela{k}', 'PNaranja', m)

# ================================================================ sombra de contacto (oclusión) por vértice
allP = np.concatenate([p['P'] for p in PIECES]); allN = np.concatenate([p['N'] for p in PIECES])
o_ = np.cumsum([0] + [len(p['P']) for p in PIECES])
allT = np.concatenate([p['T'] + o_[i] for i, p in enumerate(PIECES)])
ar_ = np.linalg.norm(np.cross(allP[allT[:, 1]] - allP[allT[:, 0]], allP[allT[:, 2]] - allP[allT[:, 0]]), axis=1)
allT = allT[(ar_ > 1e-10) & (allT[:, 0] != allT[:, 1]) & (allT[:, 1] != allT[:, 2]) & (allT[:, 0] != allT[:, 2])]
allT = allT[np.unique(np.sort(allT, 1), axis=0, return_index=True)[1]]
allW = np.concatenate([p['W'] for p in PIECES]); allC = np.concatenate([p['C'] for p in PIECES])
bvh = BVHTree.FromPolygons([tuple(p) for p in allP], [tuple(int(i) for i in t) for t in allT], all_triangles=True)
rng = np.random.default_rng(3)
NRAY = int(os.environ.get('RAYOS', '20'))
g_ = (1 + 5 ** 0.5) / 2; i_ = np.arange(NRAY) + 0.5
HEMI = np.stack([np.cos(2 * math.pi * i_ / g_) * np.sqrt(i_ / max(NRAY, 1)), np.sin(2 * math.pi * i_ / g_) * np.sqrt(i_ / max(NRAY, 1)), np.sqrt(1 - i_ / max(NRAY, 1))], 1)
AOD = 0.11
ao = np.ones(len(allP))
rc = bvh.ray_cast
skip = np.concatenate([np.full(len(p['P']), p['noao']) for p in PIECES])
skin_v = np.concatenate([np.full(len(p['P']), p['ty'] == PIEL) for p in PIECES])


def ao_part(ids):
    out = np.ones(len(ids))
    for j, i in enumerate(ids):
        n = allN[i]; a = nz(np.cross(n, [0.3, 0.9, 0.2])); b = np.cross(n, a)
        o = Vector((allP[i] + n * 0.0012).tolist()); s = 0.0
        for d in (HEMI[:, :1] * a + HEMI[:, 1:2] * b + HEMI[:, 2:] * n).tolist():
            h = rc(o, d, AOD)[3]
            if h is not None:
                s += 1 - 0.75 * h / AOD
        out[j] = 1 - s / NRAY
    return out


import multiprocessing as mp
ids_ = np.array_split(rng.permutation(np.nonzero(~skip)[0]), 16)
if NRAY:
    with mp.get_context('fork').Pool(4) as pool:
        for q, v in zip(ids_, pool.map(ao_part, ids_, chunksize=1)):
            ao[q] = v
ao = 0.30 + 0.70 * np.clip(ao, 0, 1) ** 1.15
ao = np.where(skin_v, 0.45 + 0.55 * ao, ao)            # la cara va dentro del casco: que no quede a oscuras
allC = np.clip(allC * ao[:, None], 0, 1)
UV = np.concatenate([np.tile([p['ty'] + p['r'] * 0.98, p['me']], (len(p['P']), 1)) for p in PIECES])
tris = {}
for p in PIECES:
    tris[p['name'].rstrip('LR0123456789-.')] = tris.get(p['name'].rstrip('LR0123456789-.'), 0) + len(p['T'])
print('TRIS', len(allT), 'verts', len(allP), sorted(tris.items(), key=lambda x: -x[1])[:16], flush=True)

# ================================================================ malla final
for o in list(bpy.data.objects):
    if o.type == 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
me = bpy.data.meshes.new('Pro')
me.from_pydata([tuple(p) for p in g2b(allP)], [], [tuple(int(i) for i in t) for t in allT])
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
at.data.foreach_set('color', np.c_[allC, np.ones(len(allC))].ravel().astype(np.float32))
me.color_attributes.active_color = at
uvl = me.uv_layers.new(name='pm')
li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
uv_ = UV[li].copy(); uv_[:, 1] = 1 - uv_[:, 1]        # el exportador da vuelta la V
uvl.data.foreach_set('uv', uv_.ravel().astype(np.float32))
me.normals_split_custom_set_from_vertices([tuple(n) for n in g2b(allN)])
ob = bpy.data.objects.new('Pro', me); bpy.context.collection.objects.link(ob)
mt = bpy.data.materials.new('Pro'); mt.use_nodes = True; mt.use_backface_culling = True
nt = mt.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
va = nt.nodes.new('ShaderNodeVertexColor'); va.layer_name = 'Col'; nt.links.new(va.outputs['Color'], bs.inputs['Base Color'])
if RENDER:                                            # solo para el render de revisión
    um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'pm'; sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(um.outputs['UV'], sp.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(sp.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], bs.inputs['Roughness'])
    iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; nt.links.new(sp.outputs[1], iv.inputs[1]); nt.links.new(iv.outputs[0], bs.inputs['Metallic'])
me.materials.append(mt)
for i, n in enumerate(BONES):
    col = allW[:, i]; q = np.round(col, 2)
    if (q > 0).any():
        vg = ob.vertex_groups.new(name=n)
        for v in np.unique(q[q > 0]):
            vg.add(np.nonzero(q == v)[0].tolist(), float(v), 'REPLACE')
md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = RIG; ob.parent = RIG

if RENDER:
    os.makedirs(RENDER, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('MUESTRAS', '20')); sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.80, 0.87, 1.0, 1); bg.inputs[1].default_value = 0.65
    for rot, e in (((50, 0, 145), 2.4), ((60, 0, -40), 1.5)):
        L = bpy.data.lights.new('s', 'SUN'); L.energy = e; L.angle = 0.1
        lo_ = bpy.data.objects.new('s', L); sc.collection.objects.link(lo_); lo_.rotation_euler = [math.radians(a) for a in rot]
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
    cam.type = 'ORTHO'

    def shot(name, ang, center, scale, w, h, up=0.12):
        sc.render.resolution_x, sc.render.resolution_y = w, h
        cam.ortho_scale = scale
        c = Vector(g2b(np.array(center)).tolist()); a = math.radians(ang)
        d = Vector((math.sin(a), math.cos(a), up)).normalized()
        co_.location = c + d * 4; co_.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(RENDER, name + '.png')
        bpy.ops.render.render(write_still=True)

    want = os.environ.get('VISTAS', 'frente,lado,espalda,cara').split(',')
    for n, a in (('frente', 0), ('tres', 35), ('lado', 90), ('espalda', 180), ('atras3', 145)):
        if n in want:
            shot(n, a, [0, 0.77, -0.03], 1.62, 620, 820)
    for n, a in (('cara', 0), ('cara3', 40), ('caralado', 90), ('nuca', 165)):
        if n in want:
            shot(n, a, [0, 1.37, -0.10], 0.36, 620, 620)
    for n, a in (('torso', 0), ('torso3', 40), ('torsoe', 180), ('torsoe3', 140)):
        if n in want:
            shot(n, a, [0, 1.03, -0.05], 0.60, 760, 680)
    for n, a in (('piernas', 0), ('piernas3', 40), ('piernase', 180)):
        if n in want:
            shot(n, a, [0, 0.42, -0.08], 0.80, 620, 760)

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False, export_apply=False,
                          export_yup=True, export_texcoords=True, export_normals=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
print('EXPORTADO', OUT, os.path.getsize(OUT), flush=True)
