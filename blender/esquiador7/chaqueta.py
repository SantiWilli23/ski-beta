"""Chaqueta del Clásico en UNA sola superficie (2026-12-22).
Antes: escaneo + membrana de hombros + costuras, piezas pegadas con pesos distintos; al girar se abrían (borde roto, 'hoyo' en el hombro) y la manga iba corrida
2-5 cm respecto al hueso. Aquí se conserva la forma aprobada del torso (perfil de frente, espalda y hombros del clasico.glb de clasico_v6.py) y se rehacen las mangas
alrededor de los huesos REALES del juego (hombro = esfera centrada en la articulación: al girar no cambia de forma). Se modela en una pose media de esquí (POSE_R) y se
devuelve a la pose de enlace con los pesos, así se deforma poco tanto con el brazo colgando como levantado. Ejes de three.js: y arriba, el frente es -z.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
# articulaciones del esqueleto del juego (skierReal), en su pose de enlace
J = dict(Pelvis=(0, .819, 0), Spine=(0, .924, -.019), Chest=(0, 1.076, -.049), Head=(0, 1.24, -.097), UpperArmL=(.166, 1.141, -.063), ForearmL=(.252, .971, -.019),
         HandL=(.204, .86, -.223), ThighL=(.09, .796, 0))
J = {k: np.array(v, float) for k, v in J.items()}
MIR = np.array([-1., 1, 1])
Y0 = 0.777                                              # bajo de la chaqueta
F_PUNO = (0.530, 0.622)                                 # puño: tramo del antebrazo (0 codo, 1 palma)


def rot(a, b):
    """rotación mínima que lleva a en b"""
    a, b = nrm(np.array(a, float)), nrm(np.array(b, float)); v = np.cross(a, b); c = a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

# pose media: brazo un poco abierto y adelante, codo doblado ~35°
S, E0, H0 = J['UpperArmL'], J['ForearmL'], J['HandL']; L1, L2 = np.linalg.norm(E0 - S), np.linalg.norm(H0 - E0)


def pose_media(Q_ua, Q_fa):
    E = S + Q_ua @ (E0 - S); H = E + Q_fa @ (H0 - E0); return E, H


def muestras(P, F, paso=.0015):
    """puntos repartidos por toda la superficie: solo con los vértices, donde los triángulos son grandes el mapa de altura tomaba la cara de dentro y hundía la espalda"""
    T = P[F]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; n = np.maximum(3, (ar / paso ** 2).astype(int)); i = np.repeat(np.arange(len(T)), n)
    r = np.random.default_rng(1).random((len(i), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; T = T[i]; return np.vstack([P[np.unique(F)], T[:, 0] + (T[:, 1] - T[:, 0]) * r[:, :1] + (T[:, 2] - T[:, 0]) * r[:, 1:]])


def torso(P, ancho_hombro=.186):
    """perfil del torso aprobado como dos mapas de altura (frente y espalda) sobre (x, y), simétricos y sin arrugas del escaneo"""
    h = .004; xs = np.arange(0, .24 + h, h); ys = np.arange(.74, 1.26, h); nx, ny = len(xs), len(ys)
    ax = np.abs(P[:, 0]); ix = np.round(ax / h).astype(int); iy = np.round((P[:, 1] - ys[0]) / h).astype(int); ok = (ix < nx) & (iy >= 0) & (iy < ny)
    out = []
    for sg in (1, -1):   # 1: frente (z mínima), -1: espalda (z máxima)
        M = np.full((nx, ny), np.inf); np.minimum.at(M, (ix[ok], iy[ok]), sg * P[ok, 2]); g = np.isfinite(M); M[~g] = 0
        # quita agujeros: el interior a veces se ve por un hueco de la malla
        med = ndi.generic_filter(np.where(g, M, np.nan), np.nanmedian, size=5, mode='nearest'); bad = g & (M > med + .008); g = g & ~bad
        W = np.zeros((nx, ny)); Z = np.zeros((nx, ny))
        for s in (1.5, 3, 6, 12, 24):   # relleno por escalas: cerca manda el dato, lejos el promedio
            ref = lambda a: ndi.gaussian_filter(a, s, mode=('mirror', 'nearest'))
            w = ref(g.astype(float)); z = ref(np.where(g, M, 0)); f = np.clip(1 - W, 0, 1) * np.clip(w * 3, 0, 1); Z += f * z / np.maximum(w, 1e-9); W += f
        Z = Z / np.maximum(W, 1e-9); sy = (6, 6) if sg == -1 else (5, 5); out.append(sg * ndi.gaussian_filter(Z, sy, mode=('mirror', 'nearest')))
    return xs, ys, out[0], out[1]


# mitad del ancho del torso por altura (sin brazo); de la cintura al bajo va un 5 % más angosta que antes (0,160): la cadera «un pelito» que pidió Willy
# y línea superior cuello-hombro
W_Y = np.array([.74, .777, .80, .86, .92, .96, 1.00, 1.05, 1.10, 1.16, 1.26])
W_X = np.array([.1505, .1515, .1515, .152, .152, .156, .166, .176, .182, .184, .184])
T_X = np.array([0, .05, .07, .10, .14, .166, .20, .24]); T_Y = np.array([1.236, 1.236, 1.231, 1.225, 1.217, 1.210, 1.198, 1.17])


def cono(P, a, b, ra, rb, perfil=None):
    d = b - a; L = np.linalg.norm(d); t = (P - a) @ d / (L * L); tc = np.clip(t, 0, 1); q = a + tc[..., None] * d
    r = ra + (rb - ra) * ss(tc) if perfil is None else np.interp(tc, *perfil)
    return np.linalg.norm(P - q, axis=-1) - r, t


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * h * k / 6


R_BRAZO = ([0, .35, .75, 1], [.0645, .0630, .0575, .0545])
R_ANTE = ([0, .25, F_PUNO[0] - .02, F_PUNO[0] + .004, F_PUNO[0] + .02, F_PUNO[1] - .01, F_PUNO[1], 1], [.0545, .0535, .0490, .0455, .0470, .0460, .0440, .0440])


def sdf_partes(P, T, E, H):
    xs, ys, zf, zb = T; ax = np.abs(P[..., 0]); y = P[..., 1]; z = P[..., 2]
    c = np.stack([np.clip(ax, 0, xs[-1]) / (xs[1] - xs[0]), (np.clip(y, ys[0], ys[-1]) - ys[0]) / (ys[1] - ys[0])])
    f = ndi.map_coordinates(zf, c, order=1, mode='nearest'); b = ndi.map_coordinates(zb, c, order=1, mode='nearest')
    w = np.interp(y, W_Y, W_X)
    # sección redondeada hacia el costado: superelipse que respeta frente y espalda
    u = np.clip(ax / w, 0, 1.6); mid = (f + b) / 2; hz = (b - f) / 2; rz = np.abs(z - mid) / np.maximum(hz, 1e-3)
    dt = np.maximum(np.maximum(f - z, z - b), ax - w); dt = np.maximum(dt, (y - np.interp(ax, T_X, T_Y)) * .97); dt = np.maximum(dt, Y0 - y)
    Q = np.stack([ax, y, z], -1)
    d1, t1 = cono(Q, S, E, 0, 0, R_BRAZO); d2, t2 = cono(Q, E, H, 0, 0, R_ANTE)
    tcap = (t2 - F_PUNO[1]) * L2; d2 = np.maximum(d2, tcap)
    da = smin(d1, d2, .02)
    return dt, da, t1, t2


def construir(P_torso, Q_ua, Q_fa, h=.004, sigma=2.3):
    from skimage.measure import marching_cubes
    T = torso(P_torso); E, H = pose_media(Q_ua, Q_fa)
    lo = np.array([-.012, .752, -.42]); hi = np.array([.46, 1.262, .165]); g = [np.arange(l, u, h) for l, u in zip(lo, hi)]
    G = np.stack(np.meshgrid(*g, indexing='ij'), -1)
    dt, da, _, _ = sdf_partes(G, T, E, H)
    dt = np.clip(dt, -.06, .06)
    # el blur redondea las aristas del torso (línea del hombro, costados); el bajo queda recto porque se corta después
    dt = ndi.gaussian_filter(dt, sigma, mode='nearest')
    d = smin(dt, da, .055)
    # espejo exacto respecto a x = 0
    k0 = int(round(.012 / h)); half = d[k0:]; full = np.concatenate([half[:0:-1], half], 0)
    V, F, _, _ = marching_cubes(full, 0., spacing=(h, h, h)); V += np.array([-(len(half) - 1) * h, lo[1], lo[2]])
    F = F[:, ::-1] if _volumen(V, F) < 0 else F
    return V, F, (T, E, H)


def _volumen(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; return np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6


def normales(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return nrm(N)


def ady(F, n):
    import scipy.sparse as sp
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A = ((A + A.T) > 0).astype(float).tocsr()
    return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def taubin(V, F, it=12, lam=.5, mu=-.53, w=None):
    A = ady(F, len(V)); V = V.copy(); w = 1 if w is None else w[:, None]
    for _ in range(it):
        V += lam * w * (A @ V - V); V += mu * w * (A @ V - V)
    return V


HUESOS = ['Pelvis', 'Spine', 'Chest', 'Head', 'UpperArmL', 'ForearmL', 'HandL', 'UpperArmR', 'ForearmR', 'HandR', 'ThighL', 'ThighR']


def pesos(V, F, ctx, it=26):
    T, E, H = ctx; dt, da, t1, t2 = sdf_partes(V, T, E, H); ax = np.abs(V[:, 0]); y = V[:, 1]
    alfa = np.clip(.5 + (dt - da) / .05, 0, 1)                                       # 1 = superficie del brazo, 0 = torso
    wa = ss(alfa) * ss((t1 * L1 + .030) / .085); wa = np.where(t2 > .1, 1., wa) * (ax > .06)
    dE = nrm(H - E) + nrm(E - S); wf = ss((((np.stack([ax, V[:, 1], V[:, 2]], 1) - E) @ nrm(dE)) + .042) / .084) * (wa > .5)
    L = V[:, 0] > 0
    pe = 1 - ss((y - .80) / .15); ch = ss((y - .965) / .16); sp_ = np.clip(1 - pe - ch, 0, 1)
    fr = ss((.02 - V[:, 2]) / .12)                                                   # el muslo arrastra un poco el bajo por delante (en huevo sube la rodilla)
    th = (1 - ss((y - .775) / .085)) * (.10 + .30 * fr); lr = ss((V[:, 0] + .07) / .14)
    W = {k: np.zeros(len(V)) for k in HUESOS}
    b = 1 - wa
    W['Pelvis'] = pe * b * (1 - th); W['Spine'] = sp_ * b; W['Chest'] = ch * b; W['ThighL'] = pe * th * lr * b; W['ThighR'] = pe * th * (1 - lr) * b
    for s, m in (('L', L), ('R', ~L)): W['UpperArm' + s] = wa * (1 - wf) * m; W['Forearm' + s] = wa * wf * m
    M = np.stack([W[k] for k in HUESOS], 1); A = ady(F, len(V))
    for _ in range(it): M = .4 * M + .6 * (A @ M)
    # como mucho 4 huesos por vértice
    o = np.argsort(-M, 1)[:, 4:]; np.put_along_axis(M, o, 0, 1); return M / M.sum(1, keepdims=True)


def matrices(Q_ua, Q_fa):
    """transformación enlace -> pose media de cada hueso (4x4)"""
    E, H = pose_media(Q_ua, Q_fa); D = np.diag(MIR); out = {}
    for k in HUESOS: out[k] = np.eye(4)
    for s in 'LR':
        f = (lambda R, p0, p1: (R, p0, p1)) if s == 'L' else (lambda R, p0, p1: (D @ R @ D, p0 * MIR, p1 * MIR))
        for n, R, p0, p1 in (('UpperArm', Q_ua, S, S), ('Forearm', Q_fa, E0, E), ('Hand', Q_fa, H0, H)):
            R, p0, p1 = f(R, p0, p1); m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p1 - R @ p0; out[n + s] = m
    return np.stack([out[k] for k in HUESOS])


def a_enlace(V, N, W, Mt):
    B = np.einsum('vb,bij->vij', W, Mt); Bi = np.linalg.inv(B); P = np.einsum('vij,vj->vi', Bi[:, :3, :3], V) + Bi[:, :3, 3]
    n = np.einsum('vji,vj->vi', B[:, :3, :3], N); return P, nrm(n)   # n_enlace = B^T n: al aplicar la inversa traspuesta sale N; con rotaciones es lo mismo
