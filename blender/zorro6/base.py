"""Piezas comunes de Zorro adulto: traje ceñido, botas, guantes, cola, bastones y esquís; hornea atlas y escribe el GLB con pesos.
python base.py traje alta|baja salida.glb      (traje: nombre en trajes.py). Antes: python cuerpo.py $ZV/cuerpo.npz
BOTAS alta/baja: skier_v5u.glb / skier_v5.glb sin Draco (gltf-transform copy), en $ZV."""
import sys, os, io, json, struct, importlib, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, '..', 'personajes5')]
import bpy; from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
import equipo as E, xatlas
from leeglb import lee
ZV = os.environ.get('ZV', '/tmp/zv/o') + '/'; QUE, LV, OUT = sys.argv[1:4]; ALTA = LV == 'alta'; TX = 2048 if ALTA else 1024
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)
z = np.load(ZV + ('nino.npz' if QUE.startswith('tomas') else 'cuerpo.npz'), allow_pickle=True); BN = list(z['N']) + ['cola1', 'cola2', 'cola3', 'cola4', 'faR', 'faL']; SUELA = .046   # la bota sube el cuerpo
J = {k: v + [0, SUELA, 0] for k, v in zip(z['N'], z['J'])}; J['faR'], J['faL'] = [np.array([x, J['pv'][1] + .02, .10]) for x in (.09, -.09)]; J.update({'cola%d' % i: J['pv'] + [0, 0, .1] for i in range(1, 5)}); TP = z['TP'] + [0, SUELA, 0]; TF, TW = z['TF'], z['TW']; bi = {k: i for i, k in enumerate(BN)}; nB = len(BN)
W0 = lambda n, **k: np.eye(nB)[[bi[n]]][0] if not k else None
def pesos(n, *ks):   # todo el objeto a un hueso
    w = np.zeros((n, nB)); w[:, bi[ks[0]]] = 1; return w
def normales(P, T):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; f = np.cross(b - a, c - a); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], f)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def subdiv(P, F, W, lv):
    if not lv: return P, F, W
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(p) for p in P], [], [list(map(int, f)) for f in F]); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o)
    for k in range(W.shape[1]):
        if W[:, k].max() > 0:
            g = o.vertex_groups.new(name=str(k))
            for i in np.nonzero(W[:, k] > 1e-3)[0]: g.add([int(i)], float(W[i, k]), 'REPLACE')
    m = o.modifiers.new('s', 'SUBSURF'); m.levels = lv; ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = ev.to_mesh(); P2 = np.array([v.co[:] for v in q.vertices]); F2 = np.array([p.vertices[:] for p in q.polygons]); W2 = np.zeros((len(P2), W.shape[1])); gi = {g.index: int(g.name) for g in o.vertex_groups}
    for v in q.vertices:
        for g in v.groups: W2[v.index, gi[g.group]] = g.weight
    ev.to_mesh_clear(); bpy.data.objects.remove(o, do_unlink=True); return P2, F2, W2 / np.maximum(W2.sum(1, keepdims=True), 1e-9)
tri = lambda F: np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
# ---------------------------------------------------------------- coordenadas del cuerpo: cuánto a lo largo de cada hueso, para pliegues y dibujo
def tramo(P, a, b):   # t (0 en a, 1 en b), distancia al eje, ángulo (0 = adelante, + = hacia afuera del cuerpo)
    d = J[b] - J[a]; L = np.linalg.norm(d); d = d / L; q = P - J[a]; t = q @ d; r = q - t[:, None] * d; fw = np.array([0, 0, -1.]) - d * -d[2]; fw /= np.linalg.norm(fw); sd = np.cross(d, fw); s = 1 if a[-1] == 'R' else -1; sd = sd * (np.sign(sd[0]) * s); return t / L, np.linalg.norm(r, axis=1), np.arctan2(r @ sd, r @ fw)
def ruido(P, f, s=0, o=3):
    r = np.random.default_rng(s); out = 0; amp = 1; n = 0
    for _ in range(o): D = r.normal(size=(8, 3)) * f; ph = r.uniform(0, 6.28, 8); out = out + amp * np.sin(P @ D.T + ph).mean(-1); n += amp; f *= 2; amp *= .55
    return out / n * 2
def pliegues(P, W, k=1.0):
    """arrugas de tela ceñida: diagonales en codos, rodillas, cintura, axilas e ingle."""
    h = np.zeros(len(P))
    for s in 'RL':
        for a, b, c0, an, A, fr in (('sh', 'el', 1.0, .30, .0042, 15), ('hp', 'kn', 1.0, .20, .0044, 19), ('kn', 'ft', .62, .30, .0030, 17), ('hp', 'kn', .06, .20, .0040, 15), ('el', 'mu', .80, .28, .0026, 17)):
            t, r, g = tramo(P, a + s, b + s); w = W[:, bi[a + s]] + (W[:, bi[b + s]] if c0 == 1 else 0) + (W[:, bi['pv']] * .8 if c0 < .1 else 0); m = np.exp(-((t - c0) / an) ** 2) * np.clip(w, 0, 1); q = np.sin(t * fr * 2.2 + 1.1 * np.sin(g + 1) + 2.2 * ruido(P, 9, 3)); h += A * m * (np.abs(q) ** .7 * -1 + .5) * (.55 + .45 * np.cos(g - (np.pi if a != 'sh' else 0)))
    m = np.exp(-((P[:, 1] - J['cin'][1] - .05) / .075) ** 2) * (W[:, bi['cin']] + W[:, bi['pv']] + W[:, bi['pec']]).clip(0, 1); h += .0032 * m * -np.abs(np.sin(P[:, 1] * 95 + 2.0 * np.sin(np.arctan2(P[:, 0], -P[:, 2]) * 2 + .6) + 2 * ruido(P, 8, 5))) ** .7
    for s, sg in (('R', 1), ('L', -1)): q = P - (J['sh' + s] + [-sg * .055, -.105, 0]); d = np.linalg.norm(q, axis=1); h += .0040 * np.exp(-(d / .085) ** 2) * np.sin((q[:, 1] + sg * q[:, 0] * .8) * 120 + 2 * ruido(P, 10, 7))
    return h * k
def traje_malla():
    c = TP[TF].mean(1); ok = np.ones(len(TF), bool)
    for s in 'RL': ok &= ~((c[:, 1] < J['ft' + s][1] + .13) & (np.sign(c[:, 0]) == (1 if s == 'R' else -1)))
    F = TF[ok]; u = np.unique(F); r = -np.ones(len(TP), int); r[u] = np.arange(len(u)); P, F, W = TP[u], r[F], np.c_[TW[u], np.zeros((len(u), nB - TW.shape[1]))]
    N = normales(P, tri(F)); P = P + N * .004     # grosor de la tela
    a = np.arctan2(P[:, 0], P[:, 2]); m = np.exp(-(P[:, 0] / .030) ** 2) * ss(.02, .10, P[:, 2]) * np.exp(-((P[:, 1] - J['pv'][1] + .02) / .13) ** 2); P[:, 2] += .012 * m      # la tela no se mete entre los glúteos
    return P, F, W
# ---------------------------------------------------------------- piezas (P, N, T, UV, W, C)
partes, sueltas = [], {}
TILES = dict(pelo=(0, .76, .23, .23), liso=(.25, .76, .05, .05), cuero=(.32, .76, .05, .05), goma=(.39, .76, .05, .05), metal=(.46, .76, .05, .05), tela=(.25, .83, .16, .16), brillo=(.53, .76, .05, .05), piel=(.45, .83, .16, .16), borda=(.63, .76, .36, .065), emb=(.63, .84, .15, .15), cinto=(.79, .84, .20, .05))
RM = dict(pelo=(.86, 0), liso=(.42, 0), cuero=(.62, 0), goma=(.85, 0), metal=(.34, .85), tela=(.80, 0), brillo=(.22, 0), piel=(.86, 0), borda=(.55, 0), emb=(.6, 0), cinto=(.5, 0))
PINTA = {}   # azulejo -> función(u, v) que devuelve color sRGB, rugosidad, metal
def tuv(k, u=.5, v=.5, n=1): x, y, w, h = TILES[k]; u, v = np.broadcast_to(u, n), np.broadcast_to(v, n); return np.c_[x + w * (.06 + .88 * np.clip(u, 0, 1)), y + h * (.06 + .88 * np.clip(v, 0, 1))]
def pon(P, T, W, col, k='liso', UV=None, N=None, suelta=None, ds=False):
    P = np.asarray(P, float); T = np.asarray(T); C = np.broadcast_to(lin(hx(col)) if isinstance(col, str) else col, P.shape).copy()
    d = dict(P=P, T=T, N=normales(P, T) if N is None else N, W=W, C=C, UV=tuv(k, n=len(P)) if UV is None else UV); (partes if suelta is None else sueltas.setdefault(suelta, [])).append(d); return d
def v5():
    G, acc = lee(ZV + '../skier_v5u.glb' if ALTA else ZV + '../skier_v5.glb'); sk = G['skins'][0]; n = [G['nodes'][j]['name'] for j in sk['joints']]; ib = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); B = {k: np.linalg.inv(m) for k, m in zip(n, ib)}; M = {}
    for m in G['meshes']:
        p = m['primitives'][0]; a = p['attributes']; w = np.zeros((len(acc(a['POSITION'])), len(n))); jj, ww = acc(a['JOINTS_0']), acc(a['WEIGHTS_0'])
        for i in range(4): np.add.at(w, (np.arange(len(w)), jj[:, i]), ww[:, i])
        M[m['name'][3:]] = (acc(a['POSITION']).astype(float), acc(p['indices']).reshape(-1, 3).astype(int), w, n)
    return M, B
def corta(P, T, w, ok): f = ok[T].all(1); T = T[f]; u = np.unique(T); r = -np.ones(len(P), int); r[u] = np.arange(len(u)); return P[u], r[T], w[u]
def espejo(P, T, W):   # copia a la izquierda
    P = P * [-1, 1, 1]; W2 = W.copy()
    for k in BN:
        if k[-1] in 'RL' and k[:-1] + 'L' in bi: W2[:, bi[k]] = W[:, bi[k[:-1] + ('L' if k[-1] == 'R' else 'R')]]
    return P, T[:, ::-1], W2
def botas(cols):
    M, B = v5(); S = 1.05; O = B['FootL'][:3, 3]; up = -B['ShinL'][:3, 1]; ang = np.arctan2(-up[2], up[1]); R = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); suela = M['BootSole'][0][:, 1].min()
    for nm, (col, k) in cols.items():
        P, T, w, n = M[nm]; P, T, w = corta(P, T, w, (P[:, 0] > 0) & (P[:, 1] < .40) & (P[:, 2] < .10)); sh = w[:, n.index('ShinL')]; q = P - O; q = q + sh[:, None] * (q @ R(ang * .93).T - q); q = q * S; q[:, 0] *= 1.0
        P = q + [J['ftR'][0] + .002, (O[1] - suela) * S, J['ftR'][2] + .012]; W = np.zeros((len(P), nB)); W[:, bi['knR']] = sh; W[:, bi['ftR']] = 1 - sh; pon(P, T, W, col, k); P, T, W = espejo(P, T, W); pon(P, T, W, col, k)
def guantes(cols):
    M, B = v5(); H = B['HandL'][:3, :3]; H = H / np.linalg.norm(H, axis=0); O = B['HandL'][:3, 3]; f = J['muR'] - J['elR']; f /= np.linalg.norm(f); zz = np.array([.10, 0, -1.]); zz -= f * (zz @ f); zz /= np.linalg.norm(zz); R = np.stack([np.cross(f, zz), f, zz], 1) @ np.stack([np.cross(H[:, 1], H[:, 2]), H[:, 1], H[:, 2]], 1).T
    for nm, (col, k) in cols.items():
        P, T, w, n = M[nm]; P, T, w = corta(P, T, w, P[:, 0] > 0); P = J['muR'] + 1.06 * (P - O) @ R.T; t = (P - J['muR']) @ f; h = ss(-.045, .012, t); W = np.zeros((len(P), nB)); W[:, bi['muR']] = h; W[:, bi['elR']] = 1 - h; pon(P, T, W, col, k); P, T, W = espejo(P, T, W); pon(P, T, W, col, k)
    c = (M['Gloves'][0]); c = c[(c[:, 0] > 0)]; return R
def mechon(b, d, la, w, up, n=3, cae=.35, gr=.35):
    """mechón: hoja de 3 lados, ancha en la base y en punta; devuelve P, T, t (0 raíz, 1 punta)"""
    s = np.cross(d, up); s /= np.linalg.norm(s) + 1e-9; u = np.cross(s, d); P, t = [], []
    for i in range(n): k = i / n; c = b + d * la * k + np.array([0, -1, 0]) * cae * la * k * k; a = w * (1 - k) ** .7 * (1 + .5 * np.sin(k * 3)); P += [c - s * a, c + u * a * gr, c + s * a]; t += [k] * 3
    P.append(b + d * la + np.array([0, -1, 0]) * cae * la); t.append(1); T = []
    for i in range(n - 1): a = i * 3; b_ = a + 3; T += [[a, b_, a + 1], [a + 1, b_, b_ + 1], [a + 1, b_ + 1, a + 2], [a + 2, b_ + 1, b_ + 2]]
    a = (n - 1) * 3; T += [[a, a + 3, a + 1], [a + 1, a + 3, a + 2]]; return np.array(P), np.array(T), np.array(t)
COLA = np.array([[0, .020, .085], [0, -.015, .185], [0, -.125, .285], [0, -.285, .345], [0, -.445, .375], [0, -.585, .425], [0, -.675, .505], [0, -.700, .590]]); JC = [0, 2, 4, 6]
def cola(pal, k='pelo'):
    from scipy.interpolate import CubicSpline
    pa = COLA + [0, J['pv'][1] + .015, J['pv'][2]]
    for i, j in enumerate(JC): J['cola%d' % (i + 1)] = pa[j]
    tt = np.linspace(0, 1, len(pa)); cs = CubicSpline(tt, pa); rad = lambda t: .015 + .006 * ss(0, .12, t) + .048 * np.sin(np.clip(t, 0, 1) ** .72 * np.pi * .93) ** .85
    def peso(t): x = np.clip(t * 7 / 2, 0, 3); i = np.minimum(x.astype(int), 2); f = ss(.15, .85, x - i); W = np.zeros((len(t), nB)); W[np.arange(len(t)), bi['cola1'] + i] = 1 - f; W[np.arange(len(t)), bi['cola1'] + i + 1] += f; r = ss(.10, 0, t); W *= (1 - r)[:, None]; W[:, bi['pv']] += r; return W
    def color(t, j=0): c = pal['base'] * (1 - ss(.0, .35, t))[:, None] * .75 + pal['medio'] * (1 - (1 - ss(.0, .35, t)) * .75)[:, None]; q = ss(.70 + j, .80 + j, t)[:, None]; return c * (1 - q) + pal['punta'] * q
    nt, ns = (34, 14) if ALTA else (18, 9); t = np.linspace(0, .97, nt); c = cs(t); d = cs(t, 1); d /= np.linalg.norm(d, axis=1, keepdims=True); s = np.array([1., 0, 0]); u = np.cross(s, d); a = np.linspace(0, 2 * np.pi, ns + 1); r = rad(t) * .86
    P = c[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s + np.sin(a)[None, :, None] * u[:, None]); g = E.grid(P, np.zeros((nt, ns + 1, 2))); tv = np.repeat(t, ns + 1); Nn = (P - c[:, None]).reshape(-1, 3); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    T = g['T']; f = normales(g['P'], T); T = T if (f * Nn).sum() > 0 else T[:, ::-1]; pon(g['P'], T, peso(tv), lin(color(tv)) * .40, UV=tuv('piel', np.tile(a / 6.283 * 2 % 1.0001, nt), tv * 3 % 1, len(tv)), N=Nn)
    rng = np.random.default_rng(4); Ps, Ts, Ns, Us, Tv, Cs = [], [], [], [], [], []; o = 0; filas = 30 if ALTA else 15; por = 15 if ALTA else 9
    for i in range(filas):
        for j in range(por):
            t0 = np.clip((i + rng.uniform(-.35, .35)) / filas * .97, .012, .985); an = (j + (i % 2) * .5 + rng.uniform(-.25, .25)) / por * 6.283; c = cs(t0); dd = cs(t0, 1); dd /= np.linalg.norm(dd); uu = np.cross(s, dd); n = np.cos(an) * s + np.sin(an) * uu; R_ = rad(t0); la = R_ * rng.uniform(1.05, 1.75) + .012 + .023 * ss(.05, .2, t0); ab = rng.uniform(.22, .50) * (1 + .3 * (t0 > .9)); di = dd * (1 - ab) + n * ab; di /= np.linalg.norm(di)
            p, q, tl = mechon(c + n * R_ * .80, di, la, (.034 if ALTA else .050) * (.35 + .20 * ss(0, .15, t0) + R_ * 6), n, 3 if ALTA else 2, .10); Ps.append(p); Ts.append(q + o); o += len(p); no = n * .82 + dd * .25 + (p - p.mean(0)) * 2.5; Ns.append(no / np.linalg.norm(no, axis=1, keepdims=True)); u0 = rng.uniform(0, .75); Us.append(tuv(k, u0 + .25 * np.r_[np.tile([0, .5, 1], (len(p) - 1) // 3), .5], tl, len(p))); Tv.append(np.full(len(p), t0) + .10 * tl); cc = color(np.full(len(p), t0) + .05 * tl, rng.uniform(-.05, .05)); Cs.append(lin(cc) * (.60 + .62 * tl[:, None]) * rng.uniform(.80, 1.12))
    e = cs(.97); de = cs(.97, 1); de /= np.linalg.norm(de); ue = np.cross(s, de)      # pincel de la punta
    for i in range(44 if ALTA else 18):
        an = i * 2.39996; q_ = np.sqrt((i + .5) / (44 if ALTA else 18)); n = np.cos(an) * s + np.sin(an) * ue; di = de + n * q_ * .55; di /= np.linalg.norm(di); p, q, tl = mechon(e + n * q_ * rad(.97) * .8 - de * .02, di, (.13 - .05 * q_) * rng.uniform(.85, 1.15), .026 if ALTA else .040, n, 3 if ALTA else 2, .05); Ps.append(p); Ts.append(q + o); o += len(p); no = n * q_ + de * .5 + (p - p.mean(0)) * 2; Ns.append(no / np.linalg.norm(no, axis=1, keepdims=True)); Us.append(tuv(k, .3 + .25 * np.r_[np.tile([0, .5, 1], (len(p) - 1) // 3), .5], tl, len(p))); Tv.append(np.full(len(p), 1.)); Cs.append(np.clip(lin(np.repeat(pal['punta'][None], len(p), 0)) * (.95 + .25 * tl[:, None]), 0, 1))
    PP, TT, NN = np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns); fl = (np.cross(PP[TT[:, 1]] - PP[TT[:, 0]], PP[TT[:, 2]] - PP[TT[:, 0]]) * NN[TT].sum(1)).sum(1) < 0; TT[fl] = TT[fl][:, ::-1]
    pon(PP, TT, peso(np.clip(np.concatenate(Tv), 0, 1)), np.clip(np.concatenate(Cs), 0, 1), UV=np.concatenate(Us), N=NN)['ao'] = .25; partes[-2]['ao'] = .25
def cil(p0, p1, r0, r1, n=10, cap=True, m=2): p0, p1 = np.array(p0, float), np.array(p1, float); t = np.linspace(0, 1, m)[:, None]; d = p1 - p0; up = [0, 0, 1] if abs(d[2]) < .9 * np.linalg.norm(d) else [0, 1, 0]; g = E.tube(p0 + d * t, r0 + (r1 - r0) * t[:, 0], r0 + (r1 - r0) * t[:, 0], up, 'tela', n, cap); return g['P'], arregla(g['P'], g['T'])
def arregla(P, T):   # normales hacia afuera
    N = normales(P, T); return T if (N * (P - P.mean(0))).sum() > 0 else T[:, ::-1]
def bastones(c):   # origen = centro del puño, el bastón cuelga hacia -Y
    for s in 'RL':
        sg = 1 if s == 'R' else -1; n = 12 if ALTA else 7; q = lambda *a, col, k: pon(*cil(*a, n), None, col, k, suelta='pole' + s)
        q([0, -.09, 0], [0, -1.06, 0], .0085, .0060, col=c['cana'], k='brillo'); q([0, .085, 0], [0, -.10, 0], .0150, .0125, col=c['puno'], k='goma'); q([0, .110, 0], [0, .082, 0], .020, .021, col=c['puno'], k='goma'); q([0, -.965, 0], [0, -.985, 0], .012, .040, col=c['roseta'], k='goma'); q([0, -.985, 0], [0, -.992, 0], .040, .037, col=c['roseta'], k='goma'); q([0, -1.055, 0], [0, -1.115, 0], .0055, .0016, col='#b9c0cc', k='metal'); q([0, -.30, 0], [0, -.42, 0], .0092, .0086, col=c['anillo'], k='brillo')
def esquis(c):   # origen del nodo en (±.13, .015, -.2) como el modelo anterior; la bota queda en z = 0
    L0, L1 = -1.02, .72; nz = 44 if ALTA else 20; zz = np.r_[np.linspace(L0, L0 + .22, nz // 3), np.linspace(L0 + .22, L1, nz - nz // 3 + 1)[1:]]; u = (zz - L0) / (L1 - L0)
    w = np.interp(u, [0, .02, .06, .13, .5, .92, .985, 1], [.006, .030, .050, .0585, .0375, .0520, .0500, .036]); y = .10 * ss(.13, 0, u) ** 1.6 + .022 * ss(.94, 1, u) ** 1.5; e = np.interp(u, [0, .1, .45, .55, .9, 1], [.007, .010, .021, .021, .010, .007]) * .9
    for s in 'RL':
        sec = [(-1, 0), (-1, .45), (-.90, 1), (-.32, 1.06), (.32, 1.06), (.90, 1), (1, .45), (1, 0)]; P = np.array([[[a * w[i], y[i] + b * e[i], zz[i] + .2] for a, b in sec] for i in range(len(zz))])
        def cara(j, col, k): g = E.grid(P[:, j:j + 2], np.zeros((len(zz), 2, 2))); T = g['T']; n = normales(g['P'], T); T = T if (n @ [0, 1, 0]).sum() + (n[:, 0] * np.sign(P[:, j:j + 2, 0].mean())).sum() * (j in (0, 6)) > 0 else T[:, ::-1]; pon(g['P'], T, None, col, k, suelta='ski' + s)
        cara(0, '#aab2bd', 'metal'); cara(6, '#aab2bd', 'metal')
        for j, k_ in ((1, 'borde'), (2, 'tapa'), (3, 'franja'), (4, 'tapa'), (5, 'borde')): cara(j, c[k_], 'brillo' if k_ == 'franja' else 'cuero')
        g = E.grid(np.stack([P[:, 7], P[:, 0]], 1), np.zeros((len(zz), 2, 2))); T = g['T']; T = T if (normales(g['P'], T) @ [0, -1, 0]).sum() > 0 else T[:, ::-1]; pon(g['P'], T, None, c['base'], 'liso', suelta='ski' + s)
        yt = .020
        for (cx, cy, cz), (a, b, d_), col, k in (((0, yt + .006, .02), (.036, .006, .185), '#15161b', 'goma'), ((0, yt + .020, -.165), (.030, .016, .045), c['fij'], 'liso'), ((0, yt + .034, -.182), (.018, .012, .026), '#8f97a5', 'metal'), ((0, yt + .022, .185), (.031, .019, .040), c['fij'], 'liso'), ((0, yt + .046, .205), (.017, .020, .022), '#8f97a5', 'metal'), ((0, yt + .010, .262), (.012, .004, .050), c['fij'], 'liso')):
            g = E.box([cx, cy, cz + .2], np.eye(3), [a, b, d_], 'tela', .30 if ALTA else .2); 
            if not ALTA: g = caja([cx, cy, cz + .2], [a, b, d_])
            pon(g['P'], arregla(g['P'], g['T']), None, col, k, suelta='ski' + s)
def caja(c, h, b=.22):   # caja biselada barata
    P, T = [], []; h = np.array(h); m = h.min() * b * 2
    for ax in range(3):
        for sg in (1, -1):
            i, j = (ax + 1) % 3, (ax + 2) % 3; o = len(P)
            for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = np.zeros(3); p[ax] = sg * h[ax]; p[i] = a * (h[i] - m); p[j] = b_ * (h[j] - m); P.append(p + c)
            T += [[o, o + 1, o + 2], [o, o + 2, o + 3]] if sg > 0 else [[o, o + 2, o + 1], [o, o + 3, o + 2]]
    P = np.array(P); from scipy.spatial import ConvexHull; H = ConvexHull(P); T = H.simplices; n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (n * H.equations[:, :3]).sum(1) < 0; T[f] = T[f][:, ::-1]; T = T.reshape(-1); return dict(P=P[T], T=np.arange(len(T)).reshape(-1, 3))
# ---------------------------------------------------------------- ropa: superficie del tronco, faldón, cintas, calcos, piel, puños
class Tronco:
    """superficie de la ropa ya inflada, sin brazos: para apoyar solapas, botones, dibujos y faldón"""
    def __init__(s, P, T, W):
        b = W[:, [bi[k + q] for k in ('sh', 'el', 'mu') for q in 'RL']].sum(1); ok = (b < .75); f = ok[T].all(1); s.P, s.W, s.T = P, W, T; s.bv = bvh([(P, T[f])]); s.kd = cKDTree(P)
    def xy(s, x, y, lado=-1):   # punto sobre el pecho (lado -1) o la espalda (+1)
        x, y = np.broadcast_arrays(np.atleast_1d(x).astype(float), np.atleast_1d(y).astype(float)); o, n = np.zeros((len(x), 3)), np.zeros((len(x), 3))
        for i in range(len(x)):
            h = s.bv.ray_cast(Vector((x[i], y[i], lado * 1.)), Vector((0, 0, -lado)))
            if h[0] is None: q = s.bv.find_nearest(Vector((x[i], y[i], lado * .1))); h = q
            o[i], n[i] = h[0], h[1]
        n *= np.sign(n[:, 2:3] * lado + 1e-9); return o, n
    def rad(s, y, th):   # radio desde el eje a la altura y; th 0 = adelante, + = derecha
        d = Vector((np.sin(th), 0, -np.cos(th))); zc = EJE(y); h = s.bv.ray_cast(Vector((0, y, zc)) + d * .6, -d); return .6 - h[3] if h[0] is not None else .13
    def pesos(s, P, k=6, quita=()):
        d, j = s.kd.query(P, k=k); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); W = (s.W[j] * w[..., None]).sum(1)
        for q in quita: W[:, bi['pec']] += W[:, bi[q]]; W[:, bi[q]] = 0
        return W / W.sum(1, keepdims=True)
EJE = lambda y: np.interp(y, [.8, 1.16, 1.4, 1.6], [.0, .005, -.005, -.02])
def infla(P, F, W, n, reg):   # reg(P, W) -> cuánto se separa la tela del cuerpo
    T = tri(F); N = normales(P, T)
    for _ in range(3): N = suaviza(N, T, len(P))
    N /= np.linalg.norm(N, axis=1, keepdims=True); d = reg(P, W); return P + N * d[:, None]
def suaviza(X, T, n):
    A = np.zeros_like(X); c = np.zeros((n, 1))
    for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(A, T[:, a], X[T[:, b]]); np.add.at(c, T[:, a], 1); np.add.at(A, T[:, b], X[T[:, a]]); np.add.at(c, T[:, b], 1)
    return (X + A / np.maximum(c, 1)) / 2
def tira(P, UV=None):   # malla de una cuadrícula (n, m, 3), normales por geometría
    g = E.grid(P, np.zeros(P.shape[:2] + (2,)) if UV is None else UV); return g['P'], g['T'], g['UV'] if 'UV' in g else (np.zeros((g['P'].shape[0], 2)) if UV is None else UV.reshape(-1, 2))
def hacia(P, T, ref):   # orienta los triángulos hacia las normales de referencia
    f = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * ref[T].sum(1)).sum(1) < 0; T = T.copy(); T[f] = T[f][:, ::-1]; return T
def cinta(sup, cur, w, col, k='liso', alto=.006, paso=.05, lado=-1, rep=None, quita=()):
    """cinta con grosor apoyada en la ropa. cur = puntos (x, y); rep = largo en metros de cada repetición del dibujo del azulejo k"""
    cur = np.array(cur, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cur, axis=0), axis=1))]; n = max(2, int(np.ceil(L[-1] / (rep or paso)))); m = max(1, int(np.ceil((rep or paso) / paso))) if rep else 1; Pn = []
    for i in range(n):
        t = np.linspace(i / n, (i + 1) / n, m + 1) * L[-1]; c = np.c_[np.interp(t, L, cur[:, 0]), np.interp(t, L, cur[:, 1])]; e = 1e-3; tg = np.c_[np.interp(np.minimum(t + e, L[-1]), L, cur[:, 0]) - np.interp(np.maximum(t - e, 0), L, cur[:, 0]), np.interp(np.minimum(t + e, L[-1]), L, cur[:, 1]) - np.interp(np.maximum(t - e, 0), L, cur[:, 1])]; tg /= np.linalg.norm(tg, axis=1, keepdims=True); pe = np.c_[-tg[:, 1], tg[:, 0]]; rows = []
        for a, h in ((-1.0, -.002), (-.94, alto), (.94, alto), (1.0, -.002)): q = c + pe * a * w / 2; p, nn = sup.xy(q[:, 0], q[:, 1], lado); rows.append(p + nn * h)
        G = np.stack(rows, 1); U = np.zeros(G.shape[:2] + (2,)); U[..., 0] = np.linspace(0, 1, m + 1)[:, None]; U[..., 1] = [0, .03, .97, 1]; g = E.grid(G, U); P = g['P']; ref = np.tile([0, 0, float(lado)], (len(P), 1)); T = hacia(P, g['T'], ref); pon(P, T, sup.pesos(P, quita=quita), col, k, UV=tuv(k, U[..., 0].ravel(), U[..., 1].ravel(), len(P)))
def dentro(Q, poly):
    x, y = Q[:, 0], Q[:, 1]; r = np.zeros(len(Q), bool); a = poly; b = np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        with np.errstate(all='ignore'): c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-15) + x0)
        r ^= c
    return r
def calco(sup, polys, esc, cen, col, k='brillo', alto=.0045, lado=1, paso=.16, huecos=(), gira=0, W=None):
    """dibujo recortado en malla (nítido a cualquier resolución): polígonos en unidades propias, esc = metros por unidad"""
    from scipy.spatial import Delaunay
    for poly in polys:
        poly = np.array(poly, float); B = [poly] + [np.array(h, float) for h in huecos]; pts = []
        for q in B:
            for a, b in zip(q, np.roll(q, -1, 0)): n = max(1, int(np.ceil(np.linalg.norm(b - a) / paso))); pts.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
        lo, hi = poly.min(0), poly.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], paso), np.arange(lo[1], hi[1], paso)); G = np.c_[gx.ravel(), gy.ravel()]; bd = np.concatenate(pts); G = G[dentro(G, poly)]; G = G[cKDTree(bd).query(G)[0] > paso * .45] if len(G) else G; Q = np.concatenate([bd, G]); D = Delaunay(Q).simplices; c = Q[D].mean(1); ok = dentro(c, poly)
        for h in B[1:]: ok &= ~dentro(c, h)
        D = D[ok]; ca, sa = np.cos(gira), np.sin(gira); q = np.c_[Q[:, 0] * ca - Q[:, 1] * sa, Q[:, 0] * sa + Q[:, 1] * ca] * esc; p, n = sup.xy(q[:, 0] * (1 if lado < 0 else 1) + cen[0], q[:, 1] + cen[1], lado); P = p + n * alto; T = hacia(P, D, n); pon(P, T, sup.pesos(P) if W is None else W(P), col, k, N=n)
def boton(p, n, r, col, W, k='metal', alto=.45):
    n = np.array(n, float); n /= np.linalg.norm(n); a = np.cross(n, [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(n, a); m = 12 if ALTA else 6; w = np.linspace(0, 2 * np.pi, m, endpoint=False); R1 = p + r * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b) - n * .002; R2 = p + .78 * r * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b) + n * r * alto; P = np.concatenate([R1, R2, [p + n * r * (alto + .18)]]); T = []
    for i in range(m): j = (i + 1) % m; T += [[i, j, m + i], [j, m + j, m + i], [m + i, m + j, 2 * m]]
    T = hacia(P, np.array(T), np.tile(n, (len(P), 1)) + (P - p) * 40); pon(P, T, W(P), col, k)
def faldon(sup, y0, bajo, vuelo, frente, atras, nv=None, nu=None, hol=.012, roto=None, k_an=.010, semilla=1):
    """faldón del abrigo en dos paños (R y L). bajo(th) = altura del ruedo; frente(v), atras(v) = ángulos del borde; devuelve S(lado, u, v) con u 0 adelante, 1 atrás"""
    ths = np.linspace(0, np.pi, 41); ys = np.linspace(y0, .80, 15); R = np.array([[sup.rad(y, t) for t in ths] for y in ys]); R = np.maximum.accumulate(R, 0); R = gaussian_filter(R, (.8, 1.6), mode='nearest'); rng = np.random.default_rng(semilla); fa = rng.uniform(0, 6.28, 4)
    def S(sd, u, v, des=0):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); a0, a1 = frente(v), atras(v); th = a0 + (a1 - a0) * u; yh = bajo(th); y = y0 + (yh - y0) * v + (0 if roto is None else roto(th) * ss(.72, 1, v)); iy = np.clip((y0 - y) / (y0 - .80) * 14, 0, 14); it = th / np.pi * 40; i0, j0 = np.minimum(iy.astype(int), 13), np.minimum(it.astype(int), 39); fy, fx = iy - i0, it - j0; r = (R[i0, j0] * (1 - fx) + R[i0, j0 + 1] * fx) * (1 - fy) + (R[i0 + 1, j0] * (1 - fx) + R[i0 + 1, j0 + 1] * fx) * fy; d = y0 - y
        r = np.maximum(r + hol, R[0].mean() * 0 + (R[0][np.round(it).astype(int)] + hol) + d * vuelo(th)); r = r + k_an * ss(.12, 1, v) * (np.cos(th * 9 + fa[0] + sd) + .5 * np.cos(th * 15 + fa[1] - sd)) + des; zc = EJE(y); return np.stack([sd * np.sin(th) * r, y, zc - np.cos(th) * r], -1), th
    gv = np.linspace(0, .45, 19); gC = np.zeros((19, 41, nB))   # pesos de la ropa de debajo, suavizados (lado R)
    for a, q in enumerate(gv):
        y = y0 + (bajo(ths) - y0) * q; r = np.array([sup.rad(max(b, .80), t) for b, t in zip(y, ths)]) + hol; c = sup.pesos(np.stack([np.sin(ths) * r, y, EJE(y) - np.cos(ths) * r], -1), 8)
        for k in ('hp', 'kn'): c[:, bi['pv']] += c[:, bi[k + 'L']]; c[:, bi[k + 'L']] = 0
        gC[a] = c
    gC = gaussian_filter(gC, (1.5, 2.5, 0), mode='nearest'); nom = {i: k for k, i in bi.items()}; ESP = np.array([bi.get(nom[i][:-1] + {'R': 'L', 'L': 'R'}[nom[i][-1]], i) if nom[i][-1] in 'RL' else i for i in range(nB)])
    def pes(sd, th, v):
        W = np.zeros((th.size, nB)); th, v = th.ravel(), v.ravel(); s = 'R' if sd > 0 else 'L'; b = ss(.03, .50, v); at = ss(1.45, 2.4, th); W[:, bi['hp' + s]] = b * (1 - at) * .92; W[:, bi['fa' + s]] = b * at; W[:, bi['pv']] = 1 - W.sum(1)
        C = np.stack([map_coordinates(gC[..., k], [np.clip(v / .45, 0, 1) * 18, th / np.pi * 40], order=1, mode='nearest') for k in range(nB)], 1)
        if sd < 0: C = C[:, ESP]
        q = ss(.12, .40, v)[:, None]   # arriba se mueve igual que la ropa y el cinturón
        return C * (1 - q) + W * q
    return S, pes
def destapa(lo, y0, y1, a0=.95, a1=2.95):
    """quita del cuerpo la cara de afuera del muslo que siempre tapa el abrigo: así no lo atraviesa al agacharse"""
    P, T, W = lo; c = P[T].mean(1); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; d = c - np.c_[np.zeros(len(c)), c[:, 1], EJE(c[:, 1])]; th = np.arctan2(np.abs(d[:, 0]), -d[:, 2]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = W[T][:, :, [bi[k + q] for k in ('sh', 'el', 'mu') for q in 'RL']].sum((1, 2)) < .01; m = p & (c[:, 1] < y0) & (c[:, 1] > y1) & (th > a0) & (th < a1) & ((n * d).sum(1) > .25); T = T[~m]; u = np.unique(T); r = -np.ones(len(P), int); r[u] = np.arange(len(u)); return P[u], r[T], W[u]
def pelaje(pa, rad, pal, W, n, larg, ancho, k='pelo', cae=.10, semilla=5, sal=(.3, .7), hol=.8, raiz=.62):
    """cuello de piel: tubo + mechones. pa(t) = línea central, rad(t); pal(t, tl, r) = color sRGB"""
    rng = np.random.default_rng(semilla); nt, ns = (30, 12) if ALTA else (16, 7); t = np.linspace(0, 1, nt); c = np.array([pa(x) for x in t]); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.array([0, 1., 0]); s = np.cross(d, up); s /= np.linalg.norm(s, axis=1, keepdims=True); u = np.cross(s, d); a = np.linspace(0, 2 * np.pi, ns + 1); r = np.array([rad(x) for x in t]) * .80; ap = np.minimum(1, np.minimum(t, 1 - t) / .06) ** .5; r = r * (.15 + .85 * ap)
    G = c[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]); g = E.grid(G, np.zeros((nt, ns + 1, 2))); P = g['P']; N = (G - c[:, None]).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; T = hacia(P, g['T'], N); tt = np.repeat(t, ns + 1); pon(P, T, W(P), lin(pal(tt, np.zeros(len(tt)), 0)) * (raiz - .22), UV=tuv('piel', np.tile(a / 6.283 * 2 % 1.0001, nt), tt * 5 % 1, len(tt)), N=N)['ao'] = .3
    Ps, Ts, Ns, Us, Cs = [], [], [], [], []; o = 0
    for i in range(n):
        x = (i + rng.random()) / n; an = (i * 2.39996) % 6.28318; cc = pa(x); dd = np.array(pa(min(1, x + .01))) - np.array(pa(max(0, x - .01))); dd /= np.linalg.norm(dd); ss_ = np.cross(dd, up); ss_ /= np.linalg.norm(ss_); uu = np.cross(ss_, dd); no = np.cos(an) * ss_ + np.sin(an) * uu; R_ = rad(x) * (.4 + .6 * min(1, min(x, 1 - x) / .06) ** .5); ab = rng.uniform(*sal); gi = dd * rng.uniform(-.5, .5) + np.array([0, -1., 0]) * rng.uniform(.3, 1); gi -= no * (gi @ no); gi /= np.linalg.norm(gi) + 1e-9; di = no * ab + gi * (1 - ab); di /= np.linalg.norm(di); la = larg * rng.uniform(.7, 1.3)
        p, q, tl = mechon(cc + no * R_ * hol, di, la, ancho * rng.uniform(.8, 1.2), no, 3 if ALTA else 2, cae); nn = no * .85 + (p - p.mean(0)) * 6; nn /= np.linalg.norm(nn, axis=1, keepdims=True); q = hacia(p, q, nn); Ps.append(p); Ts.append(q + o); o += len(p); Ns.append(nn); u0 = rng.uniform(0, .75); Us.append(tuv(k, u0 + .25 * np.r_[np.tile([0, .5, 1], (len(p) - 1) // 3), .5], tl, len(p))); Cs.append(np.clip(lin(np.clip(pal(np.full(len(p), x), tl, rng.random()), 0, 1)) * (raiz + (1.1 - raiz) * tl[:, None]), 0, 1))
    P = np.concatenate(Ps); pon(P, np.concatenate(Ts), W(P), np.concatenate(Cs), UV=np.concatenate(Us), N=np.concatenate(Ns))['ao'] = .22
def puno(sup, t0, t1, hol, vu, col, k='liso', rep=0, n=None, borde=None, solo=None):
    """puño de la manga: anillo entre t0 y t1 del antebrazo, separado hol y abierto vu hacia la mano; se refleja a la izquierda"""
    n = n or (28 if ALTA else 12); d = J['muR'] - J['elR']; L = np.linalg.norm(d); d = d / L; fw = np.array([0, 0, -1.]); fw -= d * (fw @ d); fw /= np.linalg.norm(fw); sd = np.cross(d, fw); m = (sup.W[:, bi['elR']] + sup.W[:, bi['muR']] > .5); Q = sup.P[m] - J['elR']; tq = Q @ d / L; rq = Q - (tq * L)[:, None] * d; rr = np.linalg.norm(rq, axis=1); sel = (tq > t0 - .1) & (tq < min(t1, .92)); r0 = np.percentile(rr[sel], 88); th = np.linspace(0, 2 * np.pi, n + 1); per = [(t0, -.004), (t0, hol), ((t0 + t1) / 2, hol + vu * .5), (t1, hol + vu), (t1, hol + vu - .007), (t1 - .06, hol - .004)]
    G = np.array([[J['elR'] + d * L * t + (np.cos(a) * fw + np.sin(a) * sd) * (r0 + h) for a in th] for t, h in per]); U = np.zeros(G.shape[:2] + (2,)); v = [0, .02, .5, .98, .02, .02]; U[..., 1] = np.array(v)[:, None]; rp = rep or 1
    for i in range(n):   # cada tramo toma su pedazo del dibujo
        g = G[:, i:i + 2]; u0 = (i * rp / n) % 1; u1 = u0 + rp / n; u = np.stack([np.full((len(per), 2), [u0, min(u1, 1)]), U[:, i:i + 2, 1]], -1); q = E.grid(g, u); P = q['P']; ref = P - (J['elR'] + d * ((P - J['elR']) @ d)[:, None]); ref[-2:] *= -1; ref[-4:-2] = ref[-4:-2] + d * .02; T = hacia(P, q['T'], ref); N = ref / np.linalg.norm(ref, axis=1, keepdims=True); W = np.zeros((len(P), nB)); W[:, bi['elR']] = 1; pon(P, T, W, col, k, UV=tuv(k, u[..., 0].ravel(), u[..., 1].ravel(), len(P)), N=N); P, T, W = espejo(P, T, W); pon(P, T, W, col, k, UV=tuv(k, u[..., 0].ravel(), u[..., 1].ravel(), len(P)), N=N * [-1, 1, 1])
    return r0
def aro(sup, y0, y1, hol, col, k='tela', n=None, m=3, onda=0, incl=0, ab=.5, W=None, rep=1):
    """cinturón o faja: anillo alrededor de la cintura"""
    n = n or (48 if ALTA else 22); th = np.linspace(-np.pi, np.pi, n + 1); v = np.linspace(0, 1, m + 2); G = np.zeros((m + 4, n + 1, 3)); 
    for j, a in enumerate(th):
        rb = max(sup.rad(y, abs(a)) for y in (y0, (y0 + y1) / 2, y1)); 
        for i, q in enumerate(np.r_[0, v, 1]): h = -.006 if i in (0, m + 3) else hol * (.90 + .10 * np.sin(np.pi * q)) + onda * np.sin(q * 9.5 + a * 1.5 + np.sin(a * 2)); y = y0 + (y1 - y0) * q + incl * np.sin(a); G[i, j] = [np.sin(a) * (rb + h), y, EJE(y) - np.cos(a) * (rb + h)]
    u = np.zeros(G.shape[:2] + (2,)); u[..., 0] = np.abs(((np.arange(n + 1) / n * rep * 2) % 2) - 1); u[..., 1] = np.r_[0, v, 1][:, None]; g = E.grid(G, u); P = g['P']; ref = P - np.c_[np.zeros(len(P)), P[:, 1], EJE(P[:, 1])]; T = hacia(P, g['T'], ref); w = sup.pesos(P, 8) if W is None else W(P); return pon(P, T, w, col, k, UV=tuv(k, u[..., 0].ravel(), u[..., 1].ravel(), len(P)))
# ---------------------------------------------------------------- horneado del traje y escritura
def bvh(L):
    A, F, o = [], [], 0
    for p, t in L: A.append(p); F.append(t + o); o += len(p)
    A = np.concatenate(A); F = np.concatenate(F); return BVHTree.FromPolygons([tuple(x) for x in A], [tuple(int(i) for i in t) for t in F])
DIR = np.array([[np.cos(i * 2.39996) * np.sqrt(1 - q * q), q, np.sin(i * 2.39996) * np.sqrt(1 - q * q)] for i, q in ((i, 1 - (2 * i + 1) / 40) for i in range(40))])
def oclu(bv, P, N, dist=.22, eps=.0025):
    out = np.ones(len(P))
    for i in range(len(P)):
        o = Vector(P[i] + N[i] * eps); h = w = 0
        for d in DIR:
            k = float(d @ N[i])
            if k > .08: w += k; h += k if bv.ray_cast(o, Vector(d), dist)[0] is None else 0
        out[i] = h / max(w, 1e-6)
    return out
def raster(size, uv, T, A):
    img = np.zeros((size, size, A.shape[1]), 'f4'); mk = np.zeros((size, size), bool); Z = uv * size - .5
    for t in T:
        a, b, d = Z[t]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), d)).astype(int), 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), d)).astype(int) + 1, size)
        den = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
        if abs(den) < 1e-12 or x1 <= x0 or y1 <= y0: continue
        xx, yy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); l0 = ((b[1] - d[1]) * (xx - d[0]) + (d[0] - b[0]) * (yy - d[1])) / den; l1 = ((d[1] - a[1]) * (xx - d[0]) + (a[0] - d[0]) * (yy - d[1])) / den; l2 = 1 - l0 - l1; m = (l0 > -.02) & (l1 > -.02) & (l2 > -.02)
        if m.any(): img[yy[m], xx[m]] = l0[m, None] * A[t[0]] + l1[m, None] * A[t[1]] + l2[m, None] * A[t[2]]; mk[yy[m], xx[m]] = 1
    return img, mk
def png(a): b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(b, 'PNG'); return b.getvalue()
def hornea(piezas, pinta):
    """piezas = [(baja P,T,W), (fina P,T), id]: una sola malla con UV propio en los 3/4 de arriba del atlas; pinta(P, N, id, ao, W) -> color sRGB, rugosidad, metal, relieve extra"""
    o = 0; LP, LT, LW, LI, HP, HT, HI = [], [], [], [], [], [], []; oh = 0
    for i, ((p, t, w), (hp, ht)) in enumerate(piezas): LP.append(p); LT.append(t + o); LW.append(w); LI.append(np.full(len(p), i)); o += len(p); HP.append(hp); HT.append(ht + oh); HI.append(np.full(len(hp), i)); oh += len(hp)
    P, T, W, I = map(np.concatenate, (LP, LT, LW, LI)); HP, HT, HI = map(np.concatenate, (HP, HT, HI)); N = normales(P, T); HN = normales(HP, HT)
    at = xatlas.Atlas(); at.add_mesh(P.astype('f4'), T.astype('u4'), N.astype('f4')); co = xatlas.ChartOptions(); co.max_iterations = 4; po = xatlas.PackOptions(); po.padding = 6 if ALTA else 4; po.resolution = TX; po.bilinear = True; at.generate(co, po); vm, ix, uv = at[0]; k = np.array([at.width, at.height], float); esc = min(1 / 1.0, .75 * at.width / at.height); 
    uv = uv.astype(float); uv = uv - uv.min(0); uv *= min(.998 / uv[:, 0].max(), .748 / uv[:, 1].max()); uv += .001; P2, N2, W2, I2 = P[vm], N[vm], W[vm], I[vm]; ix = ix.astype(int)
    bv = bvh([(HP, HT)] + [(q['P'], q['T']) for q in partes if len(q['P']) < 60000]); hao = oclu(bv, HP, HN); im, mk = raster(TX, uv, ix, np.c_[P2, N2, I2]); yy, xx = np.nonzero(mk); q = im[yy, xx]; tr = [cKDTree(HP[HI == i]) for i in range(len(piezas))]; hidx = [np.nonzero(HI == i)[0] for i in range(len(piezas))]
    gi = np.round(q[:, 6]).astype(int); n = np.zeros((len(q), 3)); ao = np.zeros(len(q)); w = np.zeros((len(q), nB)); pf = np.zeros((len(q), 3)); lw = cKDTree(P2); _, li = lw.query(q[:, :3]); w = W2[li]
    for i in range(len(piezas)):
        m = gi == i; d, j = tr[i].query(q[m, :3], k=4 if i == 0 else 14); j = hidx[i][j]; ww = 1 / (d + (1e-5 if i == 0 else .006)) ** 2; ww /= ww.sum(1, keepdims=True); n[m] = (HN[j] * ww[..., None]).sum(1); ao[m] = (hao[j] * ww).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True); col, rug, met, rel = pinta(q[:, :3].astype(float), n, gi, ao, w)
    C = np.zeros((TX, TX, 3)); O = np.zeros((TX, TX, 3)); NM = np.zeros((TX, TX, 3)); H = np.zeros((TX, TX)); C[yy, xx] = col; O[yy, xx] = np.c_[ao, rug, met]; H[yy, xx] = rel
    # base tangente de la malla del juego (three la saca de las derivadas del UV: T = dP/du, B = dP/dv con v hacia arriba en la textura)
    e1, e2 = P2[ix[:, 1]] - P2[ix[:, 0]], P2[ix[:, 2]] - P2[ix[:, 0]]; d1, d2 = uv[ix[:, 1]] - uv[ix[:, 0]], uv[ix[:, 2]] - uv[ix[:, 0]]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-14, 1e-14, r); tg = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / r[:, None]; TG = np.zeros_like(P2)
    for i in range(3): np.add.at(TG, ix[:, i], tg / (np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12))
    ti, _ = raster(TX, uv, ix, np.c_[N2, TG]); ln = ti[yy, xx, :3]; ln /= np.linalg.norm(ln, axis=1, keepdims=True); tt = ti[yy, xx, 3:]; tt = tt - ln * (tt * ln).sum(1, keepdims=True); tt /= np.linalg.norm(tt, axis=1, keepdims=True) + 1e-9; bb = np.cross(ln, tt); sg = np.sign(np.median(r)); bb *= sg    # v crece hacia abajo en glTF
    esp = np.sqrt(np.abs(r).sum() / np.linalg.norm(np.cross(e1, e2), axis=1).sum()) * TX; ix_ = distance_transform_edt(~mk, return_distances=False, return_indices=True); H = H[ix_[0], ix_[1]]; gx = np.gradient(H, axis=1)[yy, xx] * esp; gy = np.gradient(H, axis=0)[yy, xx] * esp; n = n - tt * gx[:, None] - bb * gy[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True)
    NM[yy, xx] = np.c_[(n * tt).sum(1), -(n * bb).sum(1), (n * ln).sum(1)] * .5 + .5; C, O, NM = (a[ix_[0], ix_[1]] for a in (C, O, NM)); C[int(.752 * TX):] = 1; NM[int(.752 * TX):] = [.5, .5, 1]
    for kk, (x, y, a, b) in TILES.items():
        x0, y0, x1, y1 = [int(np.clip(round(v * TX), 0, TX)) for v in (x - .004, y - .004, x + a + .004, y + b + .004)]; O[y0:y1, x0:x1] = [1, *RM[kk]]
        if kk in ('pelo', 'piel'): rr = np.random.default_rng(3); h_, w_ = y1 - y0, x1 - x0; g = gaussian_filter(rr.normal(size=(h_, w_)), (h_ * .10, w_ * .006), mode='wrap'); g = g / g.std(); C[y0:y1, x0:x1] = np.clip(.86 + .12 * g, .45, 1)[..., None]
        if kk in PINTA: v, u = np.mgrid[y0:y1, x0:x1]; u, v = ((u + .5) / TX - x) / a, ((v + .5) / TX - y) / b; u, v = (u - .06) / .88, (v - .06) / .88; cc, rr_, mm_ = PINTA[kk](u, v); C[y0:y1, x0:x1] = cc; O[y0:y1, x0:x1, 1] = rr_; O[y0:y1, x0:x1, 2] = mm_
        if kk == 'tela': v, u = np.mgrid[y0:y1, x0:x1]; C[y0:y1, x0:x1] = (.88 + .12 * np.sin(u * 1.2) * np.sin(v * 1.2))[..., None]
    return dict(P=P2, N=N2, T=ix, UV=uv, W=W2, C=np.ones_like(P2)), C, O, NM, bv, (len(T))
def hebras(C):
    """azulejo `pelo`: hebras finas recortadas (canal alfa) con luz propia; así cada mechón se ve como pelo y no como una hoja"""
    x, y, a, b = TILES['pelo']; x0, y0, x1, y1 = [int(np.clip(round(v * TX), 0, TX)) for v in (x - .004, y - .004, x + a + .004, y + b + .004)]; v, u = np.mgrid[y0:y1, x0:x1]; u, v = ((u + .5) / TX - x) / a, ((v + .5) / TX - y) / b; u, v = (u - .06) / .88, np.clip((v - .06) / .88, 0, 1); rng = np.random.default_rng(12); n = 44 if ALTA else 30
    A = np.zeros(u.shape); L = np.full(u.shape, .42)
    for i in rng.permutation(n + 2) - 1:
        largo = rng.uniform(.62, 1.02); c = (i + .5 + rng.uniform(-.25, .25)) / n + rng.uniform(-.5, .5) / n * v * 1.6; w = (.62 * (1 - ss(.10, 1, v / largo)) + .16) / n; q = np.abs(u - c) / w; m = (q < 1) & (v < largo); L[m] = (rng.uniform(.62, 1.0) * (1 - .45 * q ** 2) * (.62 + .38 * ss(0, .5, v)))[m]; A = np.maximum(A, m)
    al = np.ones((TX, TX, 1)); al[y0:y1, x0:x1, 0] = np.maximum(A, v < .12); C = C.copy(); C[y0:y1, x0:x1] = L[..., None]; return np.concatenate([C, al], 2)
def escribe(cuerpo, C, O, NM, R, casc=None):
    """nodo `cuerpo` con piel y huesos en reposo; bastones y esquís sueltos."""
    B = bytearray(); bvw, ac = [], []
    def acc(a, typ, ct, tgt=34962, mm=False, nm=False):
        while len(B) % 4: B.append(0)
        v = dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes); v.update(dict(target=tgt) if tgt else {}); B.extend(a.tobytes()); bvw.append(v); d = dict(bufferView=len(bvw) - 1, componentType=ct, count=a.size if typ == 'SCALAR' else len(a), type=typ)
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        if nm: d['normalized'] = True
        ac.append(d); return len(ac) - 1
    def malla(L, piel):
        o = 0; T = []
        for q in L: T.append(q['T'] + o); o += len(q['P'])
        c = lambda k: np.concatenate([q[k] for q in L]); at = dict(POSITION=acc(c('P').astype('<f4'), 'VEC3', 5126, mm=True), NORMAL=acc(c('N').astype('<f4'), 'VEC3', 5126), TEXCOORD_0=acc(c('UV').astype('<f4'), 'VEC2', 5126), COLOR_0=acc(np.c_[np.clip(c('C'), 0, 1) * 255 + .5, np.full(o, 255)].astype('u1'), 'VEC4', 5121, nm=True))
        if piel: w = c('W'); i = np.argsort(-w, 1)[:, :4]; w = np.take_along_axis(w, i, 1); w /= w.sum(1, keepdims=True); i[w < 1e-4] = 0; at['JOINTS_0'] = acc(i.astype('u1'), 'VEC4', 5121); at['WEIGHTS_0'] = acc(w.astype('<f4'), 'VEC4', 5126)
        return dict(attributes=at, indices=acc(np.concatenate(T).astype('<u4').ravel(), 'SCALAR', 5125, 34963), material=0), o, sum(len(t) for t in T)
    pr, nv, nt = malla([cuerpo] + partes, True); ms = [dict(name='cuerpo', primitives=[pr])]; nodes = [dict(name='cuerpo', mesh=0, skin=0)]; info = {'cuerpo': nt}
    ib = []
    for k in BN: M = np.eye(4); M[:3, :3] = R.get(k, np.eye(3)); M[:3, 3] = J[k]; ib.append(np.linalg.inv(M).T); q_ = Matrix(M[:3, :3].tolist()).to_quaternion(); nodes.append(dict(name='h_' + k, translation=[float(x) for x in J[k]], rotation=[q_.x, q_.y, q_.z, q_.w]))
    sk = dict(joints=list(range(1, nB + 1)), inverseBindMatrices=acc(np.array(ib, '<f4').reshape(-1, 16), 'MAT4', 5126, None))
    for k, L in sueltas.items(): pr, _, n = malla(L, False); ms.append(dict(name=k, primitives=[pr])); nodes.append(dict(name=k, mesh=len(ms) - 1)); info[k] = n
    if casc is not None:   # triángulo mínimo que solo lleva la textura del casco
        p = np.zeros((3, 3), '<f4'); p[1, 0] = p[2, 1] = .001; ms.append(dict(name='casco', primitives=[dict(attributes=dict(POSITION=acc(p, 'VEC3', 5126, mm=True), TEXCOORD_0=acc(np.zeros((3, 2), '<f4'), 'VEC2', 5126)), indices=acc(np.arange(3, dtype='<u4'), 'SCALAR', 5125, 34963), material=1)])); nodes.append(dict(name='casco', mesh=len(ms) - 1))
    im = [png(C if QUE.startswith('tomas') else hebras(C)), png(O if ALTA else O[::2, ::2]), png(NM)] + ([png(casc)] if casc is not None else []); ims = []
    for b in im:
        while len(B) % 4: B.append(0)
        bvw.append(dict(buffer=0, byteOffset=len(B), byteLength=len(b))); B.extend(b); ims.append(dict(mimeType='image/png', bufferView=len(bvw) - 1))
    mt = dict(name='traje_' + QUE, doubleSided=True, **({} if QUE.startswith('tomas') else dict(alphaMode='MASK', alphaCutoff=.42)), pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1), metallicFactor=1, roughnessFactor=1), normalTexture=dict(index=2, scale=1))
    G = dict(asset=dict(version='2.0', generator='ski-beta zorro6'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, skins=[sk], materials=[mt] + ([dict(name='casco', pbrMetallicRoughness=dict(baseColorTexture=dict(index=3), metallicFactor=0))] if casc is not None else []), accessors=ac, bufferViews=bvw, buffers=[dict(byteLength=len(B))], images=ims, textures=[dict(source=i, sampler=0) for i in range(len(ims))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)])
    js = json.dumps(G, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    while len(B) % 4: B.append(0)
    open(OUT, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x4E4942) + bytes(B)); print(OUT, 'triángulos', info, 'vértices', nv, len(B) >> 10, 'KB')
CASCO = None   # etapa: 1 marfil y oro, 2 el de siempre, 3 negro
def casco():
    """textura del casco y antiparras por etapa: recolorea la pintura `equipo` de personajes5 (../zorro_alta.glb.equipo.png de cabezas.py)"""
    if CASCO in (None, 2): return None
    im = Image.open(os.environ.get('EQUIPO', '/tmp/p5/zorro_%s.glb.equipo.png' % LV)).convert('RGB'); n = im.width; a = np.asarray(im) / 255.; r, g, b = a[..., 0], a[..., 1], a[..., 2]; L = a @ [.3, .59, .11]; vi = ss(.26, .42, b - g) * (b > r * .98); os_ = (1 - ss(.38, .44, a.max(-1))) * (b >= r * .95); y, x = np.mgrid[:n, :n] / n; len_ = (x > .5) & (y > .5) & (y < .75); hi = ss(.045, .085, L) * os_; o = a.copy()
    if CASCO == 1: o = o * (1 - vi[..., None]) + hx('#bd8a2c') * (.55 + L * 1.9)[..., None] * vi[..., None]; o = o * (1 - hi[..., None]) + hx('#b0b1bc') * hi[..., None]; f = lambda t: hx('#2b1c08') * (1 - ss(0, .30, t))[..., None] + hx('#d08e25') * (ss(0, .30, t) * (1 - ss(.45, .8, t)))[..., None] + hx('#fff1c4') * ss(.45, .8, t)[..., None]; o[len_] = f(np.clip(L * 1.15 - .05, 0, 1))[len_]
    else: gr = (x < .5) == (x < .5); marca = (y < .5) & (np.abs(y - .305) < .07) & (np.abs(np.abs(x - .5) - .255) < .055) | (y > .75) & (x > .74); o = o * (1 - (vi * ~marca)[..., None]) + hx('#3a3942') * (vi * ~marca)[..., None]; o = o * (1 - hi[..., None]) + hx('#1b1a1f') * hi[..., None]; o[len_] = (hx('#17181d') + (L * .75)[..., None] * hx('#8f96a8'))[len_]
    return np.clip(o, 0, 1)
def orient():
    """giro de reposo de cada hueso: -Y del hueso apunta a su hijo (en el juego, giro 0 = brazo o pierna recto hacia abajo)"""
    R = {}
    for s in 'RL':
        for a, b in (('sh', 'el'), ('el', 'mu'), ('hp', 'kn'), ('kn', 'ft')): d = J[b + s] - J[a + s]; d /= np.linalg.norm(d); R[a + s] = np.array(Vector((0, -1, 0)).rotation_difference(Vector(d)).to_matrix())
        R['mu' + s] = R['el' + s]
    return R
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); import __main__; sys.modules['base'] = __main__; tr = importlib.import_module('trajes'); S = getattr(tr, QUE)(); g, C, O, NM, *_ = S; 
    bv = bvh([(g['P'], g['T'])] + [(q['P'], q['T']) for q in partes])
    for q in partes: a = oclu(bv, q['P'], q['N'], .14, .004); k_ = q.pop('ao', .65); q['C'] = q['C'] * (1 - k_ + k_ * np.clip(a * 1.15, 0, 1))[:, None]
    CASCO = tr.ETAPA.get(QUE); casc = casco(); escribe(g, C, O, NM, orient(), casc)
    if os.environ.get('VER') and casc is not None: Image.fromarray((casc * 255).astype('u1')).save(OUT + '.k.png')
    if os.environ.get('VER'): Image.fromarray((np.clip(C, 0, 1) * 255).astype('u1')).save(OUT + '.c.png'); Image.fromarray((np.clip(NM, 0, 1) * 255).astype('u1')).save(OUT + '.n.png')
