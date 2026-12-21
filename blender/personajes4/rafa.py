"""Rafa: la hermana mayor, campeona adulta. Modelo propio hecho con MakeHuman (CC0) + Blender.

Cuerpo y cara salen de la malla base de MakeHuman (mujer joven, atlética). Se lleva a la pose de enlace del
esqueleto del esquiador (mismos nombres de hueso), así usa todas sus animaciones. La ropa se saca de la
superficie del cuerpo; el pelo se genera aquí. Casco, antiparras, guantes y botas se toman del esquiador v5
(solo se lee ese archivo, no se modifica) y se ajustan a ella.

Esqueleto: el de `skier_real` (dentro de models/models.js), que es el que el juego usa para animar y enlazar.

Uso:
  python3 -c "import re,base64;s=open('models/models.js').read();open('real.glb','wb').write(base64.b64decode(re.search(r'\"skier_real\":\\s*\"data:[^,]*,([^\"]+)\"',s).group(1)))"
  git clone --depth 1 https://github.com/makehumancommunity/makehuman  (MH_DATA = .../makehuman/data)
  pip download --no-deps makehuman  y extraer makehuman/data/targets.npz  (MH_TARGETS)
  npx @gltf-transform/cli copy models/skier_v5u.wasm v5u.glb            (decodifica Draco)
  pip install bpy
  MH_DATA=... MH_TARGETS=... python rafa.py v5u.glb real.glb rafa.glb [carpeta_render]
  npx @gltf-transform/cli draco rafa.glb models/rafa_v1.wasm
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SRC, REAL, OUT = (os.path.abspath(a) for a in ARGS[:3])
RENDER = os.path.abspath(ARGS[3]) if len(ARGS) > 3 else None
MH_DATA = os.environ['MH_DATA']
MH_TARGETS = os.environ['MH_TARGETS']

# ---------------------------------------------------------------- colores (paleta «Aurora»)
COL = dict(Jacket=0x1fa9a4, Panel=0xf3ead9, Side=0x17324a, Pink=0xff6f8e, Gold=0xe0b445, Zip=0xf7f4ee,
           Pants=0x17263d, PantStripe=0xff6f8e, Skin=0xd9a183, Lip=0xb65f63, Brow=0x3a2216, Lash=0x1c100b,
           EyeW=0xe9e4df, Iris=0x4f7a5a, Pupil=0x0d0a09, Hair=0x4a2414, HairHi=0x6e3a1c, Tie=0xff6f8e,
           Helmet=0xf1e7d6, Ridge=0xff6f8e, Vent=0x26364a, GFrame=0x17263d, Lens=0xff9a78, Strap=0x17263d,
           Gloves=0x17263d, GloveSeam=0xff6f8e, Boots=0xe9e4da, BootSole=0x141418, BootStrap=0xff6f8e, Metal=0xb4bac2,
           Binding=0x17263d)
ROUGH = dict(Jacket=0.78, Panel=0.78, Side=0.8, Pink=0.7, Gold=0.35, Zip=0.45, Pants=0.86, PantStripe=0.75, Skin=0.58,
             Lip=0.4, Brow=0.7, Lash=0.6, EyeW=0.18, Iris=0.2, Pupil=0.1, Hair=0.5, HairHi=0.45, Tie=0.6, Helmet=0.62,
             Ridge=0.45, Vent=0.8, GFrame=0.38, Lens=0.08, Strap=0.75, Gloves=0.56, GloveSeam=0.5, Boots=0.3,
             BootSole=0.85, BootStrap=0.45, Metal=0.3, Binding=0.4)
METAL = dict(Gold=0.85, Lens=0.85, Metal=0.92, Zip=0.4)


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

    ap('macrodetails/universal-female-young-averagemuscle-averageweight', 0.6)
    ap('macrodetails/universal-female-young-maxmuscle-averageweight', 0.4)
    ap('macrodetails/caucasian-female-young', 1.0)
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
        return seg(x, B['upperleg01' + mh][0], B['lowerleg01' + mh][0], JT['Thigh' + s], JT['Shin' + s], 0.092)
    if b == 'Shin':
        return seg(x, B['lowerleg01' + mh][0], B['foot' + mh][0], JT['Shin' + s], JT['Foot' + s], 0.090)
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


def add_mesh(name, mat, m, flat=False):
    if m is None or not len(m.T):
        return None
    m = m.compact()
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in g2b(m.P)], [], [tuple(int(i) for i in t) for t in m.T])
    me.update()
    for p in me.polygons:
        p.use_smooth = not flat
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    mt = bpy.data.materials.get('R_' + mat)
    if not mt:
        mt = bpy.data.materials.new('R_' + mat)
        mt.use_nodes = True
        bs = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = lin(COL[mat])
        bs.inputs['Roughness'].default_value = ROUGH[mat]
        bs.inputs['Metallic'].default_value = METAL.get(mat, 0.0)
        mt.diffuse_color = lin(COL[mat])
        mt.use_backface_culling = False
    me.materials.append(mt)
    for i, n in enumerate(BONES):
        col = m.W[:, i]
        nzv = np.nonzero(col > 0.004)[0]
        if len(nzv):
            vg = ob.vertex_groups.new(name=n)
            for v in nzv:
                vg.add([int(v)], float(col[v]), 'REPLACE')
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = RIG
    ob.parent = RIG
    ob['rafa'] = 1
    return ob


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

# ---------------------------------------------------------------- cuerpo vestido
body = subsurf(P, G['body'], WT, 1)
body.smooth(1, 0.3)
N = body.normals()


def neck_line(P):     # borde superior de la chaqueta: más alto atrás que adelante
    return 1.208 + np.clip((P[:, 2] + 0.08) / 0.1, -1, 1) * 0.02


def arm_t(P, s):
    a, b = JT['Forearm' + s], JT['Hand' + s]
    u = b - a
    return (P - a) @ u / (u @ u)


def under_glove(P, W):
    out = np.full(len(P), 1.0)
    for s in 'LR':
        m = wsum(W, ['Forearm' + s, 'ForearmTw' + s, 'Hand' + s]) > 0.5
        out[m] = np.minimum(out[m], 0.86 - arm_t(P[m], s))
    return out


def offset_layer(m, off, smooth_it, keep=0.75, w=None):
    n = m.normals()
    base = m.P.copy()
    m.P = base + n * off[:, None]
    m.smooth(smooth_it, 0.5, w)
    d = ((m.P - base) * n).sum(1)
    low = np.maximum(off * keep - d, 0)
    m.P += n * low[:, None]
    return m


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


# ----- chaqueta
full = Mesh(body.P.copy(), body.T.copy(), body.W.copy())
jk, _ = full.clip(lambda P, W: neck_line(P) - P[:, 1])


def torso_hem(P, W):   # el bajo: solo corta donde no es brazo; baja un poco atrás
    arm = wsum(W, ARMS)
    hem = 0.828 - np.clip(P[:, 2] / 0.08, 0, 1) * 0.012
    return np.where(arm > 0.5, 1.0, np.where(wsum(W, ['ShinL', 'ShinR', 'FootL', 'FootR']) > 0.3, -1.0, P[:, 1] - hem))


jk, _ = jk.clip(torso_hem)
jk, _ = jk.clip(under_glove)
arm = wsum(jk.W, ARMS)
off = np.full(len(jk.P), 0.017)
off = np.where(jk.P[:, 1] < 0.93, 0.0165 - np.clip((0.93 - jk.P[:, 1]) / 0.08, 0, 1) * 0.0025, off)
off = np.where(arm > 0.5, 0.013, off)
# el pecho y la espalda se alisan más (tela, no piel)
sw = np.where(arm > 0.5, 0.35, 1.0)
offset_layer(jk, off, 9, 0.85, sw)
wrinkles(jk, [(JT['Forearm' + s], 0.085, JT['Hand' + s] - JT['UpperArm' + s]) for s in 'LR'] +
         [(np.array([0, 0.90, -0.02]), 0.14, np.array([0, 1.0, 0.25]))], 0.0028, 190)


# ----- diseño de la chaqueta: franja clara en el pecho, ribetes rosados, costados oscuros, cierre, 3 galones dorados (tri-campeona)
def concat(ms):
    ms = [m for m in ms if m is not None and len(m.T)]
    if not ms:
        return None
    off_ = np.cumsum([0] + [len(m.P) for m in ms])
    return Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.T + off_[i] for i, m in enumerate(ms)]),
                np.concatenate([m.W for m in ms]))


def paint(m, mat, rules, prefix='Jacket'):
    """rules: [(material, [field, ...])]; cada campo recorta por separado (bordes rectos); lo que queda es `mat`"""
    rest = m
    for i, (mm, fs) in enumerate(rules):
        inside, out = rest, []
        for f in fs if isinstance(fs, (list, tuple)) else [fs]:
            if inside is None:
                break
            inside, o = inside.clip(f)
            out.append(o)
        add_mesh(f'{prefix}_{mm}_{i}', mm, inside)
        rest = concat(out)
        if rest is None:
            return
    add_mesh(f'{prefix}_base', mat, rest)


def AND(*fs):
    return lambda P, W: np.minimum.reduce([f(P, W) for f in fs])


def not_arm(P, W):
    return 0.5 - wsum(W, ARMS)


def is_arm(P, W):
    return wsum(W, ARMS) - 0.5


def yline(y0, slope=0.0):
    return lambda P: y0 + slope * np.abs(P[:, 0])


def band(lo, hi):
    return [lambda P, W: P[:, 1] - lo(P), lambda P, W: hi(P) - P[:, 1]]


def chevrons(k):   # anillos en la manga derecha (lado -x del modelo = su derecha)
    a, b = JT['UpperArmR'], JT['ForearmR']
    u = b - a
    c = 0.36 + k * 0.17
    t = lambda P: (P - a) @ u / (u @ u)
    return [lambda P, W: wsum(W, ['UpperArmR']) - 0.6, lambda P, W: t(P) - (c - 0.04), lambda P, W: (c + 0.04) - t(P)]


zipf = [lambda P, W: P[:, 0] + 0.0042, lambda P, W: 0.0042 - P[:, 0], lambda P, W: -P[:, 2] - 0.02, not_arm]
side_panel = [lambda P, W: np.abs(P[:, 0]) - (0.098 - np.clip(1.0 - P[:, 1], 0, 0.2) * 0.2), lambda P, W: 1.0605 - P[:, 1], not_arm]
cuff = AND(is_arm, lambda P, W: np.maximum.reduce([np.minimum(arm_t(P, s) - 0.70, wsum(W, ['Forearm' + s, 'ForearmTw' + s, 'Hand' + s]) - 0.5) for s in 'LR']))
hem_band = [not_arm, lambda P, W: 0.848 - np.clip(P[:, 2] / 0.08, 0, 1) * 0.012 - P[:, 1]]
paint(jk, 'Jacket', [('Zip', zipf), ('Gold', chevrons(0)), ('Gold', chevrons(1)), ('Gold', chevrons(2)),
                     ('Pink', band(yline(1.060, 0.12), yline(1.0725, 0.12))), ('Pink', band(yline(1.1275, 0.12), yline(1.140, 0.12))),
                     ('Panel', band(yline(1.0725, 0.12), yline(1.1275, 0.12))), ('Side', side_panel), ('Side', cuff), ('Side', hem_band)])

# ----- cuello alto de la chaqueta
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


# contorno del cuello: se mide sobre el cuerpo a la altura del borde
def neck_ring(y_of_z, grow, nseg=40):
    pts = []
    sel = (np.abs(body.P[:, 0]) < 0.09) & (body.P[:, 1] > 1.17) & (body.P[:, 1] < 1.26)
    Q = body.P[sel]
    zc = -0.093
    for k in range(nseg):
        an = 2 * math.pi * k / nseg
        d = np.array([math.sin(an), -math.cos(an)])
        y = y_of_z(zc + d[1] * 0.05)
        S = Q[np.abs(Q[:, 1] - y) < 0.012]
        rel = np.c_[S[:, 0], S[:, 2] - zc]
        proj = rel @ d
        perp = np.abs(rel[:, 0] * d[1] - rel[:, 1] * d[0])
        m = (perp < 0.012) & (proj > 0)
        r = min(proj[m].max() if m.any() else 0.05, 0.062)
        pts.append([d[0] * (r + grow), y, zc + d[1] * (r + grow)])
    pts = np.array(pts)
    for _ in range(3):
        pts = (pts + np.roll(pts, 1, 0) + np.roll(pts, -1, 0)) / 3
    return pts


yz = lambda z: float(neck_line(np.array([[0, 0, z]]))[0])
r0 = neck_ring(yz, 0.012)
r1 = neck_ring(lambda z: yz(z) + 0.022, 0.011)
for name, mat, ring, rad in (('collar_lo', 'Jacket', r0, 0.016), ('collar_hi', 'Side', r1, 0.011), ('collar_pipe', 'Pink', r1 + [0, 0.01, 0], 0.0035)):
    vv, ff = ring_tube(ring, rad, 10, closed=True)
    add_mesh(name, mat, Mesh(vv, ff, weights_of(len(vv), Chest=0.8, Head=0.2)))

# la chaqueta se cierra hasta el cuello: desde cada tramo del borde de arriba sale una banda hasta el anillo del cuello
ec_ = {}
for t_ in jk.T:
    for i_ in range(3):
        k_ = (int(t_[i_]), int(t_[(i_ + 1) % 3]))
        ec_[tuple(sorted(k_))] = None if tuple(sorted(k_)) in ec_ else k_
edges_ = [e for e in ec_.values() if e and min(jk.P[e[0], 1], jk.P[e[1], 1]) > 1.17 and max(abs(jk.P[e[0], 0]), abs(jk.P[e[1], 0])) < 0.13]
ang_ = lambda p: math.atan2(p[0], -(p[2] + 0.093)) % (2 * math.pi)
ra_ = np.array([ang_(p) for p in r0]); o_ = np.argsort(ra_)
on_ring = lambda p: np.array([np.interp(ang_(p), ra_[o_], r0[o_, i_], period=2 * math.pi) for i_ in range(3)]) + [0, 0.008, 0]
vv, ff = [], []
for a_, b_ in edges_:
    n_ = len(vv)
    vv += [jk.P[a_], jk.P[b_], on_ring(jk.P[b_]), on_ring(jk.P[a_])]
    ff += [(n_ + 1, n_, n_ + 3), (n_ + 1, n_ + 3, n_ + 2)]
add_mesh('collar_band', 'Jacket', Mesh(np.array(vv), np.array(ff), weights_of(len(vv), Chest=0.9, Head=0.1)))

# ----- pantalón
pn, _ = full.clip(lambda P, W: np.where(wsum(W, ARMS) > 0.3, -1.0, 0.875 - P[:, 1]))
pn, _ = pn.clip(lambda P, W: P[:, 1] - 0.262)
off = 0.011 + np.clip((0.46 - pn.P[:, 1]) / 0.14, 0, 1) * 0.015
offset_layer(pn, off, 8, 0.85)
wrinkles(pn, [(JT['Shin' + s], 0.09, JT['Foot' + s] - JT['Thigh' + s]) for s in 'LR'] +
         [(JT['Foot' + s] + np.array([0, 0.19, -0.03]), 0.1, np.array([0, 1.0, 0])) for s in 'LR'], 0.003, 170)


def leg_side(P, W, which):
    out = np.full(len(P), -0.02)
    for s in 'LR':
        sgn = 1 if JT['Thigh' + s][0] > 0 else -1
        path = bez_line([JT['Thigh' + s], JT['Shin' + s], JT['Foot' + s]], P[:, 1])   # eje de la pierna a la altura de cada vértice
        d = P - path
        m = (wsum(W, ['Pelvis', 'Thigh' + s, 'Shin' + s, 'Foot' + s]) > 0.5) & (P[:, 0] * sgn > 0.02)
        ang = np.arctan2(d[:, 2], d[:, 0] * sgn)          # 0 = por fuera
        arc = ang * np.hypot(d[:, 0], d[:, 2])
        val = 0.0085 - which * arc
        out[m] = np.where(d[m, 0] * sgn > 0, val[m], -0.02)
    return out


leg_stripe = [lambda P, W: leg_side(P, W, 1), lambda P, W: leg_side(P, W, -1)]


def bez_line(pts, y):
    ys = [p[1] for p in pts][::-1]
    return np.stack([np.interp(y, ys, [p[i] for p in pts][::-1]) if i != 1 else y for i in range(3)], 1)


belt = lambda P, W: P[:, 1] - 0.845
paint(pn, 'Pants', [('PantStripe', leg_stripe), ('Side', [belt])], 'Pants')

# ---------------------------------------------------------------- cabeza y cara
head_faces = []
keep = (body.P[:, 1] > 1.15)
hb_ids = P[:, 1] > 1.13
head_quads = [f for f in G['body'] if all(hb_ids[i] and WT[i, BI['Head']] + WT[i, BI['Chest']] > 0.9 for i in f)]
ORISx = ORIS[:, None]
hd = subsurf(P, head_quads, np.c_[WT, ORISx], 1)
lipw = hd.W[:, -1].copy()
hd.W = hd.W[:, :-1]
hdW = np.c_[hd.W, lipw]
hd.W = hdW
hd, _ = hd.clip(lambda P, W: P[:, 1] - 1.165)

eyeT = [head_xf(eyeR_c), head_xf(eyeL_c)]
print('OJOS', np.round(eyeT, 3).tolist(), flush=True)

# labios: boca de MakeHuman
jaw_y = None
lips_ids = np.nonzero(ORIS > 0.55)[0]
MOUTH = head_xf((B['oris01'][1] + B['oris05'][1]) / 2) if 'oris05' in B else None
print('BOCA', None if MOUTH is None else np.round(MOUTH, 3).tolist(), flush=True)
front_z = lambda x, y: body.P[(np.abs(body.P[:, 0] - x) < 0.008) & (np.abs(body.P[:, 1] - y) < 0.008), 2].min()


def lips(P, W):
    dx = P[:, 0] / 0.0235
    dy = P[:, 1] - MOUTH[1]
    bow = 0.0016 * np.cos(np.clip(P[:, 0] / 0.0085, -1, 1) * math.pi)
    up = 0.0068 * (1 - dx ** 2) - bow
    dn = 0.0088 * (1 - dx ** 2)
    v = np.minimum(up - dy, dy + dn)
    v = np.minimum(v, (1 - np.abs(dx)) * 0.02)
    return np.where(P[:, 2] < MOUTH[2] + 0.028, v, -0.01)


def brows(P, W):
    out = np.full(len(P), -0.01)
    for e in eyeT:
        sg = 1 if e[0] > 0 else -1
        t = (P[:, 0] - e[0]) * sg          # + hacia la sien
        yb = e[1] + 0.0245 - 0.0035 * ((t - 0.004) / 0.021) ** 2
        th = 0.0026 - 0.0015 * np.clip((t + 0.006) / 0.03, 0, 1)
        v = np.minimum(th - np.abs(P[:, 1] - yb), np.minimum(t + 0.017, 0.023 - t))
        v = np.where(P[:, 2] < e[2] + 0.015, v, -0.01)
        out = np.maximum(out, v)
    return out


def mouth_line(P, W):
    dx = P[:, 0] / 0.022
    v = np.minimum(0.0007 - np.abs(P[:, 1] - MOUTH[1] - 0.0026 * dx ** 2 + 0.0004), (1 - np.abs(dx)) * 0.02)
    return np.where(P[:, 2] < MOUTH[2] + 0.02, v, -0.01)


def scalp(P, W):
    """pelo pegado a la cabeza: nuca, sienes y coronilla (la línea del nacimiento del pelo)"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    zf = np.interp(y, [1.19, 1.27, 1.31, 1.35, 1.39, 1.42, 1.50], [0.2, -0.045, -0.066, -0.112, -0.128, -0.175, -0.175])
    a = z - zf - np.clip(0.05 - x, 0, 0.05) * 0.0
    top = y - (1.422 - np.clip((x - 0.02) / 0.05, 0, 1) * 0.018)
    v = np.maximum(a, np.where(z < -0.1, top, -0.01))
    return np.minimum(v, y - (1.262 + np.clip((-0.07 - z) / 0.04, 0, 1) * 0.08))


hair_cap, skin = hd.clip(scalp)
if hair_cap is not None:
    hair_cap.W = hair_cap.W[:, :-1]
    nn = hair_cap.normals()
    hair_cap.P += nn * 0.0055
    add_mesh('hair_cap', 'Hair', hair_cap)


def paint_head(m):
    rest = m
    for mat, f in (('Brow', brows), ('Lash', mouth_line), ('Lip', lips)):
        inside, rest = rest.clip(f)
        if inside is not None:
            inside.W = inside.W[:, :-1]
            if mat == 'Brow':
                inside.P += inside.normals() * 0.0006
            add_mesh('head_' + mat, mat, inside)
    rest.W = rest.W[:, :-1]
    add_mesh('head_skin', 'Skin', rest)


paint_head(skin)

# ojos (piezas de MakeHuman) con iris y pupila; pestañas
for key, c in (('helper-l-eye', eyeT[0]), ('helper-r-eye', eyeT[1])):
    em = subsurf(P, G[key], WT, 1)
    cen = (em.P.max(0) + em.P.min(0)) / 2
    fwd = np.array([0, 0, -1.0])
    R = (em.P.max(0)[0] - em.P.min(0)[0]) / 2

    def disc(r, cen=cen):
        return lambda P, W: np.where(P[:, 2] < cen[2], r - np.hypot(P[:, 0] - cen[0], P[:, 1] - cen[1]), -0.01)

    pup, rest = em.clip(disc(R * 0.24))
    ir, white = rest.clip(disc(R * 0.52))
    for nm, mat, mm in (('pupil', 'Pupil', pup), ('iris', 'Iris', ir), ('white', 'EyeW', white)):
        add_mesh(f'eye_{nm}_{key[7]}', mat, mm)
    print('OJO', key, np.round(cen, 3).tolist(), round(float(R), 4), flush=True)
for key, c in (('helper-l-eyelashes-1', eyeT[0]), ('helper-r-eyelashes-1', eyeT[1]), ('helper-l-eyelashes-2', eyeT[0]), ('helper-r-eyelashes-2', eyeT[1])):
    if key not in G:
        continue
    T_ = tris_of(G[key])
    m = Mesh(P.copy(), T_, WT).compact()
    T_ = m.T[m.P[m.T][:, :, 1].mean(1) > c[1] + 0.001]      # solo las pestañas de arriba
    if len(T_):
        add_mesh(key.replace('-', '_'), 'Lash', Mesh(m.P, T_, m.W).compact())

# ---------------------------------------------------------------- pelo: cola de caballo alta-baja que cae por la espalda y dos mechones
rng = np.random.default_rng(7)


def bez(pts, n=28):
    pts = np.array(pts, float)
    out = []
    for i in range(n):
        t = i / (n - 1)
        q = pts.copy()
        while len(q) > 1:
            q = q[:-1] * (1 - t) + q[1:] * t
        out.append(q[0])
    return np.array(out)


def back_z(y):   # superficie de la espalda (con chaqueta) a la altura y
    s = (np.abs(jk.P[:, 0]) < 0.05) & (np.abs(jk.P[:, 1] - y) < 0.02)
    return float(jk.P[s, 2].max()) if s.any() else 0.0


def hair_strand(path, r0_, mat, name, hw):
    vv, ff = ring_tube(path, lambda t: r0_ * (math.sin(math.pi * min(0.06 + t * 0.55, 0.5)) * (1 - max(0, t - 0.55) * 1.9) + 0.02), 7)
    # peso: raíz con la cabeza, punta con el pecho
    ys = vv[:, 1]
    k = np.clip((ys - hw[0]) / (hw[1] - hw[0]), 0, 1)
    W_ = np.zeros((len(vv), len(BONES)))
    W_[:, BI['Head']] = k
    W_[:, BI['Chest']] = 1 - k
    add_mesh(name, mat, Mesh(vv, ff, W_))


ROOT = np.array([0, 1.318, -0.022])
ctrl = [ROOT, [0, 1.335, 0.055], [0, 1.25, max(back_z(1.20), back_z(1.24), 0.0) + 0.075],
        [0, 1.14, back_z(1.14) + 0.07], [0, 0.99, back_z(1.02) + 0.04]]
spine_path = bez(ctrl, 22)
for i in range(15):
    a = i * 2.399
    r = 0.0 if i == 0 else 0.012 + 0.020 * math.sqrt(i / 15)
    off_ = np.array([math.cos(a) * r, 0, math.sin(a) * r * 0.7])
    wave = rng.uniform(0, 6.28)
    path = []
    for j, p in enumerate(spine_path):
        t = j / (len(spine_path) - 1)
        spread = math.sin(math.pi * min(1, t * 1.15)) * 1.15 + 0.15
        path.append(p + off_ * spread + np.array([math.sin(t * 7 + wave) * 0.006 * t, 0, math.cos(t * 6 + wave) * 0.004 * t]))
    L = int(len(path) * rng.uniform(0.82, 1.0)) if i else len(path)
    hair_strand(path[:L], 0.0185 if i == 0 else 0.0125, 'HairHi' if i % 5 == 2 else 'Hair', f'pony_{i}', (1.12, 1.30))
# coletero
tie = [spine_path[2] + np.array([math.cos(t) * 0.022, math.sin(t) * 0.022, 0]) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
vv, ff = ring_tube(tie, 0.008, 8, closed=True)
add_mesh('tie', 'Tie', Mesh(vv, ff, weights_of(len(vv), Head=1.0)))
# mechones a los lados de la cara: finos y ondulados, salen por debajo del casco
for sg in (1, -1):
    for k in range(5):
        dz = -0.004 + k * 0.009
        x = sg * (0.069 + 0.004 * math.sin(k * 2.1))
        end_y = 1.232 + 0.016 * k
        ctrl = [[sg * 0.05, 1.428, -0.128 + dz], [x * 1.1, 1.385, -0.140 + dz], [x * 1.02, 1.315, -0.122 + dz], [x * (0.9 + 0.03 * k), end_y, -0.135 + dz]]
        path = bez(ctrl, 14)
        t = np.linspace(0, 1, len(path))
        path[:, 0] += sg * np.sin(t * 8 + k) * 0.0035 * t
        path[:, 2] += np.cos(t * 7 + k * 2) * 0.004 * t
        hair_strand(path, 0.0052 - 0.0004 * k, 'HairHi' if k == 2 else 'Hair', f'lock_{sg}_{k}', (1.10, 1.24))

# ---------------------------------------------------------------- equipo tomado del esquiador (casco, antiparras, guantes, botas)
src = {o.name[3:]: o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('V3_')}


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


# cabeza del Clásico vs la de Rafa -> escala del casco
cl = src_mesh(src['Skin']).P
rf = body.P[(body.W[:, BI['Head']] > 0.95)]


def box(p, lo, hi):
    s = p[(p[:, 1] > lo) & (p[:, 1] < hi)]
    return s.min(0), s.max(0)


c0, c1 = box(cl, 1.38, 1.47)
r0b, r1b = box(rf, 1.38, 1.47)
HS = np.array([(r1b[0] - r0b[0]) / (c1[0] - c0[0]), 0, (r1b[2] - r0b[2]) / (c1[2] - c0[2])])
HS[1] = (HS[0] + HS[2]) / 2
HS = np.clip(HS * np.array([1.04, 1.02, 1.04]), 0.85, 1.12)
Cc = np.array([0, cl[:, 1].max(), (c0[2] + c1[2]) / 2])
Cr = np.array([0, rf[:, 1].max() + 0.004, (r0b[2] + r1b[2]) / 2])
print('CASCO escala', np.round(HS, 3).tolist(), 'centro', np.round(Cc, 3).tolist(), '->', np.round(Cr, 3).tolist(), flush=True)


def fit_head(m):
    m.P = Cr + (m.P - Cc) * HS
    m.W[:] = 0; m.W[:, BI['Head']] = 1
    return m


from mathutils.bvhtree import BVHTree

helmet = None
for nm, mat, gap in (('Helmet', 'Helmet', 0), ('HelmetRidge', 'Ridge', 0), ('Vent', 'Vent', 0), ('GoggleFrame', 'GFrame', 0.011), ('GoggleLens', 'Lens', 0.008)):
    m = fit_head(src_mesh(src[nm]))
    if nm == 'Helmet':
        helmet = BVHTree.FromPolygons([tuple(p) for p in m.P], [tuple(int(i) for i in t) for t in m.T])
    if gap:                                            # las antiparras quedan por fuera del casco (si no, el casco atraviesa la lente)
        for i, p in enumerate(m.P):
            axis = np.array([Cr[0], p[1], Cr[2]]); d = p - axis; r = np.linalg.norm(d)
            d = d / (r or 1)
            hit = helmet.ray_cast(Vector((axis + d * 0.5).tolist()), Vector((-d).tolist()), 0.5)[0]
            if hit is not None:
                rh = float(np.linalg.norm(np.array(hit) - axis))
                if r < rh + gap:
                    m.P[i] = axis + d * (rh + gap)
    add_mesh('gear_' + nm, mat, m, flat=False)
for nm, mat in (('Strap', 'Strap'), ('Metal', 'Metal')):
    m = pick(src_mesh(src[nm]), lambda p: p[:, 1] > 1.29)
    if m:
        add_mesh('gearh_' + nm, mat, fit_head(m))


def near_hand(p):
    return (np.linalg.norm(p - JT['HandL'], axis=1) < 0.125) | (np.linalg.norm(p - JT['HandR'], axis=1) < 0.125)


def fit_hand(m):
    for s in 'LR':
        sel = m.P[:, 0] * JT['Hand' + s][0] > 0
        m.P[sel] = JT['Hand' + s] + (m.P[sel] - JT['Hand' + s]) * 0.9
    return m


for nm, mat in (('Gloves', 'Gloves'), ('GloveSeam', 'GloveSeam')):
    m = pick(src_mesh(src[nm]), near_hand)
    if m:
        add_mesh('gear_' + nm, mat, fit_hand(m))


def fit_foot(m):
    for s in 'LR':
        sel = m.P[:, 0] * JT['Foot' + s][0] > 0
        d = m.P[sel] - JT['Foot' + s]
        m.P[sel] = JT['Foot' + s] + d * np.array([0.93, 1.0, 0.96])
        ax_ = nz(JT['Shin' + s] - JT['Foot' + s])
        d = m.P[sel] - JT['Foot' + s]
        t_ = d @ ax_
        rad = d - t_[:, None] * ax_
        k_ = 1 - np.clip((m.P[sel][:, 1] - 0.25) / 0.06, 0, 1) * 0.14
        m.P[sel] = JT['Foot' + s] + t_[:, None] * ax_ + rad * k_[:, None]
    return m


for nm, mat in (('Boots', 'Boots'), ('BootSole', 'BootSole'), ('BootStrap', 'BootStrap'), ('Metal', 'Metal'), ('SkiOrange', 'Binding')):
    m = pick(src_mesh(src[nm]), lambda p: p[:, 1] < 0.42)
    if m:
        add_mesh('gearf_' + nm, mat, fit_foot(m))

for o in list(bpy.data.objects):
    if o.type == 'MESH' and not o.get('rafa'):
        bpy.data.objects.remove(o, do_unlink=True)

# piezas pesadas del equipo: menos triángulos
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('gear'):
        o.data.calc_loop_triangles()
        if len(o.data.loop_triangles) > 1200:
            decim(o, 0.4)

# unir por material (una llamada de dibujo por material)
bymat = {}
for o in bpy.data.objects:
    if o.type == 'MESH':
        bymat.setdefault(o.data.materials[0].name, []).append(o)
tot = 0
for mn, obs in bymat.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = mn
    o.data.name = mn
    o.data.calc_loop_triangles()
    tot += len(o.data.loop_triangles)
print('TRIS', tot, 'mallas', len(bymat), flush=True)

bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False,
                          export_apply=False, export_yup=True, export_texcoords=False)
print('EXPORTADO', OUT, os.path.getsize(OUT), flush=True)

# ---------------------------------------------------------------- render de revisión (Cycles en CPU)
if RENDER:
    os.makedirs(RENDER, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1); bg.inputs['Strength'].default_value = 0.75
    for rot, e in (((50, 0, -35), 2.6), ((60, 0, 140), 1.2)):
        L = bpy.data.lights.new('s', 'SUN'); L.energy = e; L.angle = 0.2
        lo = bpy.data.objects.new('s', L); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
    cam.type = 'ORTHO'

    def shot(name, ang, center, scale, w, h):
        sc.render.resolution_x, sc.render.resolution_y = w, h
        cam.ortho_scale = scale
        c = Vector(g2b(np.array(center)).tolist())
        a = math.radians(ang)
        d = Vector((math.sin(a), math.cos(a), 0.12)).normalized()   # ang 0 = de frente (el modelo mira a +Y en Blender)
        co_.location = c + d * 4
        co_.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(RENDER, name + '.png')
        bpy.ops.render.render(write_still=True)

    want = os.environ.get('VISTAS', 'frente,lado,espalda,cara').split(',')
    for n, a in (('frente', 0), ('tres', 35), ('lado', 90), ('espalda', 180)):
        if n in want:
            shot(n, a, [0, 0.80, -0.03], 1.62, 560, 820)
    for n, a in (('cara', 0), ('cara3', 40), ('caralado', 90), ('nuca', 165)):
        if n in want:
            shot(n, a, [0, 1.35, -0.08], 0.42, 620, 620)
