"""Cuerpo adulto de Zorro el rival: MakeHuman (CC0) con huesos del juego. python cuerpo.py salida.npz   (NINO=1: cuerpo de Tomás, unos 5 años)
Coordenadas del juego (m, Y arriba, mira a -Z; R = +x). Guarda malla en pose de reposo (brazos abiertos 32°), pesos y articulaciones."""
import sys, os, numpy as np, bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'personajes5')); import mh
ALTO = 1.86   # talla de MakeHuman antes de botas; el juego la multiplica por la escala del grupo
V, G = mh.base(); idx = lambda g: np.unique(np.concatenate([np.array(f) for f in G[g]]))
M = 'macrodetails/'; NINO = os.environ.get('NINO') == '1'
ADULTO = {M + 'caucasian-male-young': 1, M + 'universal-male-young-averagemuscle-averageweight': .30, M + 'universal-male-young-averagemuscle-minweight': .55, M + 'universal-male-young-maxmuscle-minweight': .15,
             M + 'height/male-young-averagemuscle-averageweight-maxheight': .45, M + 'proportions/male-young-averagemuscle-averageweight-idealproportions': .85,
             'torso/torso-vshape-incr': .45, 'torso/torso-scale-horiz-incr': .25, 'hip/hip-scale-horiz-decr': .35, 'armslegs/{lr}-upperarm-shoulder-muscle-incr': .5, 'armslegs/{lr}-hand-scale-incr': .35,
             'armslegs/lowerlegs-height-incr': .15, 'armslegs/upperlegs-height-incr': .15, 'neck/neck-scale-horiz-incr': .3, 'neck/neck-scale-vert-decr': .3}
CHICO = {M + 'caucasian-male-child': .55, M + 'caucasian-male-baby': .45, M + 'universal-male-child-averagemuscle-averageweight': .55, M + 'universal-male-baby-averagemuscle-averageweight': .45, M + 'height/male-child-averagemuscle-averageweight-minheight': .3, 'armslegs/{lr}-hand-scale-incr': .3, 'neck/neck-scale-vert-decr': .4, 'stomach/stomach-tone-incr': .5}
for n, w in (CHICO if NINO else ADULTO).items(): mh.both(V, n, w)
b = idx('body'); y0 = V[b][:, 1].min(); s = 1.375 / (V[idx('joint-neck')][:, 1].mean() - y0) if NINO else ALTO / np.ptp(V[b][:, 1]); T = lambda P: np.c_[-P[:, 0] * s, (P[:, 1] - y0) * s, -P[:, 2] * s]
P = T(V); J_ = {g[6:]: P[idx(g)].mean(0) for g in G if g.startswith('joint-')}; dz = J_['l-upper-leg'][2]; P[:, 2] -= dz
for k in J_: J_[k][2] -= dz
J = {'pv': (J_['r-upper-leg'] + J_['l-upper-leg']) / 2 + [0, .07, .0], 'cin': J_['spine-4'] + [0, .01, 0], 'pec': J_['spine-2'], 'cue': J_['neck'], 'cab': J_['head']}
for S, l in (('R', 'r'), ('L', 'l')): J.update({'cl' + S: J_[l + '-clavicle'], 'sh' + S: J_[l + '-shoulder'], 'el' + S: J_[l + '-elbow'], 'mu' + S: J_[l + '-hand'], 'hp' + S: J_[l + '-upper-leg'], 'kn' + S: J_[l + '-knee'], 'ft' + S: J_[l + '-ankle']})
FIN = {'cab': J_['head-2'], 'muR': J_['r-finger-3-3'], 'muL': J_['l-finger-3-3'], 'ftR': J_['r-foot-1'], 'ftL': J_['l-foot-1']}
PAD = {'cin': 'pv', 'pec': 'cin', 'cue': 'pec', 'cab': 'cue', **{k + S: p + (S if p in ('cl', 'sh', 'el', 'hp', 'kn') else '') for S in 'RL' for k, p in (('cl', 'pec'), ('sh', 'cl'), ('el', 'sh'), ('mu', 'el'), ('hp', 'pv'), ('kn', 'hp'), ('ft', 'kn'))}}
HIJ = {'pv': 'cin', 'cin': 'pec', 'pec': 'cue', 'cue': 'cab', **{k + S: h + S for S in 'RL' for k, h in (('cl', 'sh'), ('sh', 'el'), ('el', 'mu'), ('hp', 'kn'), ('kn', 'ft'))}}
N = list(J); F = [f for f in G['body']]; used = np.unique(np.concatenate([np.array(f) for f in F])); rem = -np.ones(len(P), int); rem[used] = np.arange(len(used)); P0 = P[used]; F = [[int(rem[i]) for i in f] for f in F]
# pesos automáticos de Blender (calor)
bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('c'); me.from_pydata([tuple(p) for p in P0], [], F); o = bpy.data.objects.new('c', me); bpy.context.collection.objects.link(o)
A = bpy.data.objects.new('a', bpy.data.armatures.new('a')); bpy.context.collection.objects.link(A); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT')
for k in N: e = A.data.edit_bones.new(k); e.head = J[k]; e.tail = J[HIJ[k]] if k in HIJ else FIN[k]
bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(True); A.select_set(True); bpy.context.view_layer.objects.active = A; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
W = np.zeros((len(P0), len(N))); gi = {g.index: N.index(g.name) for g in o.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[v.index, gi[g.group]] = g.weight
bad = W.sum(1) < .3; print('sin peso', bad.sum())
from scipy.spatial import cKDTree
if bad.any(): W[bad] = W[~bad][cKDTree(P0[~bad]).query(P0[bad])[1]]
# manos y cabeza rígidas en su hueso; se suaviza un poco el resto
W /= W.sum(1, keepdims=True); from scipy.sparse import coo_matrix, diags
ed = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); K = coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(len(P0),) * 2).tocsr(); K.data[:] = 1; K = diags(1 / np.maximum(1, np.asarray(K.sum(1)).ravel())) @ K
for _ in range(4): W = .5 * W + .5 * (K @ W)
W /= W.sum(1, keepdims=True)
# pose de reposo
def rot(a, b_):
    a = Vector(a).normalized(); b_ = Vector(b_).normalized(); return a.rotation_difference(b_).to_matrix()
def posar(P0, W, J, dirs):
    """dirs[hueso] = dirección nueva del hueso (hacia su hijo)."""
    Mx = {}; J2 = {}
    for k in N:
        Rp = Mx[PAD[k]][0] if k in PAD else Matrix.Identity(3); h = Vector(J[k]) if k not in PAD else Vector(J2[PAD[k]]) + Mx[PAD[k]][0] @ Vector(J[k] - J[PAD[k]]); J2[k] = np.array(h); R = Rp
        if k in dirs: d0 = Rp @ Vector((J[HIJ[k]] if k in HIJ else FIN[k]) - J[k]); R = rot(d0, dirs[k]) @ Rp
        Mx[k] = (R, h)
    Q = np.zeros_like(P0)
    for i, k in enumerate(N): R = np.array(Mx[k][0]); Q += W[:, i:i + 1] * ((P0 - J[k]) @ R.T + np.array(Mx[k][1]))
    return Q, J2, Mx
a = np.radians(32); D = {}
for S, sg in (('R', 1), ('L', -1)): D.update({'sh' + S: (sg * np.sin(a), -np.cos(a), .0), 'el' + S: (sg * np.sin(a * .72), -np.cos(a * .72), -.16), 'mu' + S: (sg * np.sin(a * .62), -np.cos(a * .62), -.16), 'hp' + S: (sg * .045, -1, -.01), 'kn' + S: (sg * .045, -1, .035)})
Q, J2, Mx = posar(P0, W, J, D); print({k: v.round(3).tolist() for k, v in J2.items()}, Q.min(0).round(3), Q.max(0).round(3))
# malla ceñida de MakeHuman (`helper-tights`): lisa, para la ropa; toma los pesos del punto más cercano del cuerpo
tf = G['helper-tights']; tu = np.unique(np.concatenate([np.array(f) for f in tf])); rt = -np.ones(len(P), int); rt[tu] = np.arange(len(tu)); TP = P[tu]; d_, i_ = cKDTree(P0).query(TP, k=6); w_ = 1 / (d_ + 1e-4) ** 2; TW = (W[i_] * w_[..., None]).sum(1); TW /= TW.sum(1, keepdims=True)
TF = np.array([[int(rt[i]) for i in f] for f in tf]); ed = np.concatenate([np.c_[TF[:, i], TF[:, (i + 1) % 4]] for i in range(4)]); K = coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(len(TP),) * 2).tocsr(); K.data[:] = 1; K = diags(1 / np.asarray(K.sum(1)).ravel()) @ K
for _ in range(5): TW = .5 * TW + .5 * (K @ TW)
TQ = posar(TP, TW, J, D)[0]
np.savez(sys.argv[1], TP=TQ, TF=TF, TW=TW, P=Q, F=np.array(F, dtype=object), W=W, N=np.array(N), J=np.array([J2[k] for k in N]), PAD=np.array([PAD.get(k, '') for k in N]), R=np.array([np.array(Mx[k][0]) for k in N]), allow_pickle=True)
