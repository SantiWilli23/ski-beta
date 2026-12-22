"""Paso final del Clásico: python pulir.py <clasico.glb (alta, de clasico_v6)> <v5 baja|ultra .glb (de construir_v5, sin Draco)> <salida.glb> <baja|ultra>
Cambia la chaqueta por la de una sola superficie (chaqueta.py), pone muñecas de guante que unen puño y manga, y quita o rehace las piezas sueltas."""
import io, json, struct, sys, os
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chaqueta as ch
from chaqueta import ss, nrm, J, MIR, HUESOS
Q_UA = Ro.from_rotvec([.608, .306, 0.]).as_matrix(); Q_FA = Ro.from_rotvec([.475, -.13, .134]).as_matrix()   # pose media medida en el juego (recto, giro, huevo, cuña, salto)
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(s, f):
        b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.bin = bytearray(b[28 + n:]); s.jn = [s.j['nodes'][k]['name'] for k in s.j['skins'][0]['joints']]
        s.prim = {}
        for nd in s.j['nodes']:
            if 'mesh' in nd:
                for p in s.j['meshes'][nd['mesh']]['primitives']: s.prim[s.j['materials'][p['material']]['name']] = p
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; d = CT[a['componentType']]; c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); it = np.dtype(d).itemsize * c; st = v.get('byteStride', 0) or it
        r = np.lib.stride_tricks.as_strided(np.frombuffer(bytes(s.bin), np.uint8)[o:], (a['count'], it), (st, 1)).copy().view(d).reshape(-1, c)
        return r.astype(np.float64) / (np.iinfo(d).max if a.get('normalized') else 1) if d == np.float32 or a.get('normalized') else r
    def leer(s, nm):
        p = s.prim[nm]; A = p['attributes']; Wt = np.zeros((s.j['accessors'][A['POSITION']]['count'], len(s.jn))); jo = s.acc(A['JOINTS_0']).astype(int); w = s.acc(A['WEIGHTS_0'])
        for k in range(4): np.add.at(Wt, (np.arange(len(Wt)), jo[:, k]), w[:, k])
        return dict(P=s.acc(A['POSITION']), N=s.acc(A['NORMAL']), UV=s.acc(A['TEXCOORD_0']), W=Wt, F=s.acc(p['indices']).reshape(-1, 3).astype(int))
    def _vista(s, raw, target=None):
        while len(s.bin) % 4: s.bin.append(0)
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(raw)); s.bin += raw
        if target: v['target'] = target
        s.j['bufferViews'].append(v); return len(s.j['bufferViews']) - 1
    def _acc(s, a, tipo, comp, target, mm=False):
        d = dict(bufferView=s._vista(a.astype(CT[comp]).tobytes(), target), componentType=comp, count=len(a), type=tipo)
        if mm: d['min'] = a.astype(np.float32).min(0).tolist(); d['max'] = a.astype(np.float32).max(0).tolist()
        s.j['accessors'].append(d); return len(s.j['accessors']) - 1
    def poner(s, nm, m):
        W = m['W']; o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = w / w.sum(1, keepdims=True); o = np.where(w > 0, o, 0); p = s.prim[nm]
        p['attributes'] = dict(POSITION=s._acc(m['P'], 'VEC3', 5126, 34962, True), NORMAL=s._acc(m['N'], 'VEC3', 5126, 34962), TEXCOORD_0=s._acc(m['UV'], 'VEC2', 5126, 34962), JOINTS_0=s._acc(o, 'VEC4', 5121, 34962), WEIGHTS_0=s._acc(w, 'VEC4', 5126, 34962))
        p['indices'] = s._acc(m['F'].reshape(-1, 1), 'SCALAR', 5125, 34963)
    def imagen(s, im, jpg=True):
        from PIL import Image
        f = io.BytesIO(); Image.fromarray(im).save(f, 'PNG'); s.j['images'].append(dict(mimeType='image/png', bufferView=s._vista(f.getvalue()), name='chaqueta'))
        s.j['textures'].append(dict(source=len(s.j['images']) - 1, sampler=0)); return len(s.j['textures']) - 1
    def webp(s):
        """texturas a WebP (menos de la mitad del peso) y, en los mapas de relieve, tapa los texeles que el horneado dejó sin dato: se veían como manchas grises"""
        from PIL import Image
        nm = {s.j['textures'][m['normalTexture']['index']]['source'] for m in s.j['materials'] if 'normalTexture' in m}
        for i, d in enumerate(s.j['images']):
            v = s.j['bufferViews'][d['bufferView']]; o = v.get('byteOffset', 0); T = np.array(Image.open(io.BytesIO(bytes(s.bin[o:o + v['byteLength']]))).convert('RGB')); cara = 'head' in d['name']
            if i in nm and not cara:
                m = ndi.binary_dilation(T[..., 2] < 150, iterations=2); T[m] = (128, 127, 254); print(d['name'], 'texeles malos', round(float(m.mean()) * 100, 2), '%')
            f = io.BytesIO(); Image.fromarray(T).save(f, 'WEBP', quality=93 if cara else 89, method=6); d.update(mimeType='image/webp', bufferView=s._vista(f.getvalue()))
        for t in s.j['textures']: t['extensions'] = dict(EXT_texture_webp=dict(source=t.pop('source')))
        for k in ('extensionsUsed', 'extensionsRequired'): s.j[k] = sorted(set(s.j.get(k, [])) | {'EXT_texture_webp'})
    def guardar(s, f):
        while len(s.bin) % 4: s.bin.append(0)
        s.j['buffers'][0]['byteLength'] = len(s.bin); t = json.dumps(s.j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
        open(f, 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(t) + len(s.bin)) + struct.pack('<I', len(t)) + b'JSON' + t + struct.pack('<I', len(s.bin)) + b'BIN\0' + bytes(s.bin))


def unir(ms):
    k = 0; F = []
    for m in ms: F.append(m['F'] + k); k += len(m['P'])
    return dict(F=np.vstack(F), **{a: np.vstack([m[a] for m in ms]) for a in ('P', 'N', 'UV', 'W')})

def sub(m, fsel):
    F = m['F'][fsel]; u, inv = np.unique(F, return_inverse=True); return dict(F=inv.reshape(-1, 3), **{a: m[a][u] for a in m if a != 'F'})

def islas(m):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    key = np.unique(np.round(m['P'] * 5000).astype(int), axis=0, return_inverse=True)[1].ravel(); F = key[m['F']]; n = key.max() + 1; e = np.vstack([F[:, :2], F[:, 1:]])
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][key]

def quitar_islas(m, cond, jn):
    c = islas(m); q = np.zeros(c.max() + 1, bool)
    for i in np.unique(c):
        s = c == i; P = m['P'][s]; q[i] = cond(P.min(0), P.max(0), jn[m['W'][s].sum(0).argmax()])
    return sub(m, ~q[c][m['F'][:, 0]])

def cortar(M, reg, g, a, b):
    """corta por la curva g = 0 las caras de la región a; las de g > 0 pasan a la región b. Los atributos de M se interpolan: mismo sombreado a los dos lados"""
    g = np.where(np.abs(g) < 1e-7, 1e-7, g); F = M['F']; sg = g[F] > 0; k = sg.sum(1); act = reg == a; reg = reg.copy(); reg[act & (k == 3)] = b
    mix = np.where(act & (k > 0) & (k < 3))[0]; e = {}; nuevos = []; n0 = len(g)
    def corte(i, j):
        q = (min(i, j), max(i, j))
        if q not in e: e[q] = n0 + len(nuevos); nuevos.append((q[0], q[1], g[q[0]] / (g[q[0]] - g[q[1]])))
        return e[q]
    # las aristas cortadas también parten las caras vecinas de otras regiones: se tratan todas las caras que tocan una arista cortada
    nF, nR = [], []; quitar = np.zeros(len(F), bool)
    for f in mix:
        t = F[f]; s = sg[f]; i = int(np.where(s == (s.sum() == 1))[0][0]); x, y, z = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; p, q = corte(x, y), corte(x, z); solo = b if s[i] else a; otro = a if s[i] else b
        nF += [(x, p, q), (p, y, z), (p, z, q)]; nR += [solo, otro, otro]; quitar[f] = True
    for f in np.where(~quitar)[0] if e else []:
        t = F[f]; c = [(k_, (min(t[k_], t[(k_ + 1) % 3]), max(t[k_], t[(k_ + 1) % 3]))) for k_ in range(3)]; c = [(k_, q) for k_, q in c if q in e]
        if not c: continue
        P = []
        for k_ in range(3):
            P.append(t[k_]); q = (min(t[k_], t[(k_ + 1) % 3]), max(t[k_], t[(k_ + 1) % 3]))
            if q in e: P.append(e[q])
        nF += [(P[0], P[i], P[i + 1]) for i in range(1, len(P) - 1)]; nR += [reg[f]] * (len(P) - 2); quitar[f] = True
    if nuevos:
        i, j, t = np.array([n[0] for n in nuevos]), np.array([n[1] for n in nuevos]), np.array([n[2] for n in nuevos])[:, None]
        for a_ in M:
            if a_ != 'F': M[a_] = np.vstack([M[a_], M[a_][i] * (1 - t) + M[a_][j] * t])
    M['F'] = np.vstack([F[~quitar], np.array(nF, int).reshape(-1, 3)]); return np.concatenate([reg[~quitar], np.array(nR, int)])


def loft(anillos, tapas=(False, False)):
    """anillos: (k, n, 3) cerrados -> malla con normales"""
    k, n, _ = anillos.shape; P = anillos.reshape(-1, 3); i = np.arange(n); F = []
    for r in range(k - 1): a, b, c, d = r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i; F += [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    for t, r in zip(tapas, (0, k - 1)):
        if t: P = np.vstack([P, P[r * n:(r + 1) * n].mean(0)]); q = np.stack([r * n + i, r * n + (i + 1) % n, np.full(n, len(P) - 1)], 1); F.append(q[:, ::-1] if r == 0 else q)
    F = np.vstack(F)
    if ch._volumen(P, F) < 0: F = F[:, ::-1]
    return P, F

def marco(d):
    d = nrm(np.array(d, float)); a = nrm(np.cross(d, [0, 1., 0] if abs(d[1]) < .9 else [1., 0, 0])); return a, np.cross(d, a)

def w_de(jn, n, **k):
    W = np.zeros((n, len(jn)))
    for a, v in k.items(): W[:, jn.index(a)] = v
    return W

def espejar(m, jn):
    W = m['W'].copy()
    for i, a in enumerate(jn):
        if a[-1] in 'LR' and a[:-1] + ('R' if a[-1] == 'L' else 'L') in jn: W[:, jn.index(a[:-1] + ('R' if a[-1] == 'L' else 'L'))] = m['W'][:, i]
    return dict(P=m['P'] * MIR, N=m['N'] * MIR, UV=m['UV'], W=W, F=m['F'][:, ::-1])


# ------------------------------------------------------------------ textura de la chaqueta
_rng = np.random.default_rng(7); _G = _rng.standard_normal((48, 48, 48)); _G = ndi.gaussian_filter(_G, .6, mode='wrap'); _G /= _G.std()
ruido = lambda x, y, z: ndi.map_coordinates(_G, np.stack([x, y, z]) % 48, order=1, mode='grid-wrap') if False else ndi.map_coordinates(np.pad(_G, ((0, 1),) * 3, mode='wrap'), np.stack([x, y, z]) % 48, order=1)

def pintar(M, reg, uv, size, ctx, marg=6):
    """alto (relieve de costuras, puño acanalado y pliegues suaves) y sombra por texel -> (color gris, mapa de normales)"""
    acc = np.zeros((size, size), int) - 1; F = M['F']; B = np.zeros((size, size, 3)); U = uv * size - .5
    for f, t in enumerate(F):
        p = U[t]; lo = np.maximum(np.floor(p.min(0) - 1), 0).astype(int); hi = np.minimum(np.ceil(p.max(0) + 1), size - 1).astype(int); X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-9: continue
        a = ((p[1, 1] - p[2, 1]) * (X - p[2, 0]) + (p[2, 0] - p[1, 0]) * (Y - p[2, 1])) / d; b = ((p[2, 1] - p[0, 1]) * (X - p[2, 0]) + (p[0, 0] - p[2, 0]) * (Y - p[2, 1])) / d; c = 1 - a - b
        s = (a > -.35) & (b > -.35) & (c > -.35) & ((acc[Y, X] < 0) | ((a >= 0) & (b >= 0) & (c >= 0))); acc[Y[s], X[s]] = f; B[Y[s], X[s]] = np.stack([a, b, c], -1)[s]
    m = acc >= 0; f = acc[m]; b = B[m]; P = np.einsum('ik,ikj->ij', b, M['PR'][F[f]]); r = reg[f]
    dt, da, t1, t2 = ch.sdf_partes(P, *ctx); T, E, H = ctx; ax = np.abs(P[:, 0]); y, z = P[:, 1], P[:, 2]; brazo = ss(.5 + (dt - da) / .03)
    Q = np.stack([ax, y, z], 1); L = np.where(t2 > .0, t1.clip(0, 1) * ch.L1 + t2.clip(0) * ch.L2, t1 * ch.L1)
    eje = np.where((t2 > 0)[:, None], nrm(H - E), nrm(E - ch.S)); base = np.where((t2 > 0)[:, None], E, ch.S); u1 = nrm(np.array([1., 0, 0]) - eje * eje[:, :1]); u2 = np.cross(eje, u1); rel = Q - base; th = np.arctan2((rel * u2).sum(1), (rel * u1).sum(1))
    lado = np.sign(P[:, 0]) * 3
    # pliegues: cortos y suaves; más en el codo y sobre el puño, y un poco en el bajo de la chaqueta. La espalda alta queda lisa.
    codo = np.exp(-((L - ch.L1) / .05) ** 2); mp = np.exp(-((L - (ch.L1 + ch.F_PUNO[0] * ch.L2 - .022)) / .026) ** 2)
    q1 = ruido(L / .016 + .5 * np.sin(th * 2) + 7, np.cos(th) * 1.1 + 20 + lado, np.sin(th) * 1.1 + 20)
    bajo = 1 - ss((y - .82) / .13); q2 = ruido(y / .021 + 3 * ax + 5, np.sign(P[:, 0]) * ax / .07 + 24, z / .07 + 24)
    q3 = ruido(P[:, 0] / .05 + 9, y / .05 + 9, z / .05 + 9)
    tela = (r != 2)
    h = tela * (brazo * q1 * (.00022 + .00085 * codo + .0008 * mp) + (1 - brazo) * (q2 * .00075 * bajo + q3 * .00022))
    # punto acanalado del puño y del bajo
    ang = np.where(brazo > .5, th * .046, np.arctan2(P[:, 0], -(z + .02)) * .15); h += (r == 2) * .00055 * np.sin(2 * np.pi * ang / .0062)
    # costuras hundidas: costado del torso, por debajo de la manga y bordes de puño y bajo
    _, _, zf, zb = T; mid = np.interp(y, [.78, 1.0, 1.1], [-.012, -.05, -.06])
    ranura = lambda d, a=.0013: np.exp(-(d / a) ** 2)
    cs = ranura(z - mid) * (1 - brazo) * (ax > .10) * (y < 1.06) * (y > .80); cm = ranura(np.minimum(np.abs(th - 2.6), 9) * .05) * (brazo > .6) * (L > .06) * (t2 < ch.F_PUNO[0])
    cb = ranura(y - .8005) * (1 - brazo) + ranura((t2 - ch.F_PUNO[0]) * ch.L2) * brazo; sc = np.maximum(np.maximum(cs, cm), cb); h -= .0009 * sc
    alto = np.zeros((size, size)); alto[m] = h; gris = np.full((size, size), .96); som = 1 - .10 * sc + np.clip(h / .0016, -1, .3) * .05 * tela
    som *= 1 - .10 * np.exp(-(np.abs(dt - da) / .018) ** 2) * (y < 1.06) * (np.minimum(dt, da) > -.03)      # sombra de axila
    som *= np.where((y < ch.Y0 + .004) & (brazo < .5), .45, 1); som *= np.where(t2 > ch.F_PUNO[1] - .004, .4, 1)      # interior del bajo y del puño
    gris[m] = .96 * np.clip(som, .3, 1.02)
    # normales: gradiente del alto en texeles -> metros. Cada isla se extiende hacia fuera antes de derivar
    idx = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True); alto = alto[tuple(idx)]; gris = gris[tuple(idx)]
    A3 = np.linalg.norm(np.cross(M['PR'][F[:, 1]] - M['PR'][F[:, 0]], M['PR'][F[:, 2]] - M['PR'][F[:, 0]]), axis=1).sum(); a, b_, c = U[F[:, 0]], U[F[:, 1]], U[F[:, 2]]; A2 = np.abs((b_ - a)[:, 0] * (c - a)[:, 1] - (b_ - a)[:, 1] * (c - a)[:, 0]).sum(); mt = np.sqrt(A3 / A2)
    gx = ndi.gaussian_filter(alto, .8, order=(0, 1)) / mt; gy = ndi.gaussian_filter(alto, .8, order=(1, 0)) / mt
    n = nrm(np.stack([-gx, gy, np.ones_like(gx)], -1))   # v de glTF baja; la verde del mapa sube
    n = np.where(m[..., None], n, [0, 0, 1.]); print('texel mm', round(mt * 1000, 2), 'pendiente p95', np.percentile(np.abs(gx[m]), 95).round(3), 'uso', m.mean().round(2))
    return (np.repeat(gris[..., None], 3, 2) * 255).round().astype(np.uint8), ((n * .5 + .5) * 255).round().astype(np.uint8)


def main(alta, bajaf, out, nivel):
    import xatlas, fast_simplification
    A = Glb(alta); G = Glb(bajaf); jn = G.jn
    # ---------- 1. superficie
    S_, C_ = A.leer('Shirt'), A.leer('JacketSeam'); wb = lambda m: m['W'][:, [A.jn.index(b + s) for b in ('UpperArm', 'Forearm', 'Hand') for s in 'LR']].sum(1)
    PT = np.vstack([ch.muestras(m['P'], m['F'][(wb(m) < .35)[m['F']].all(1)]) for m in (S_, C_)]); V, F, ctx = ch.construir(PT, Q_UA, Q_FA); V = ch.taubin(V, F, 10)
    obj = 26000 if nivel == 'ultra' else 9000; v2, f2 = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_count=obj, agg=3); V, F = v2.astype(float), f2.astype(int)
    V = ch.taubin(V, F, 2); N = ch.normales(V, F); W = ch.pesos(V, F, ctx, 26 if nivel == 'ultra' else 12); print('chaqueta', len(V), len(F), V.min(0).round(3), V.max(0).round(3))
    M = dict(PR=V, NR=N, WH=W, F=F); reg = np.zeros(len(F), int)   # 0 Shirt, 1 JacketSeam (canesú), 2 Collar (puño y bajo), 3 Zipper (franjas)
    X = lambda: (np.abs(M['PR'][:, 0]), M['PR'][:, 1], M['PR'][:, 2])
    T1 = lambda: ch.sdf_partes(M['PR'], *ctx)[2] * ch.L1; T2 = lambda: ch.sdf_partes(M['PR'], *ctx)[3]
    ax, y, z = X(); reg = cortar(M, reg, .8005 - y, 0, 2)
    reg = cortar(M, reg, np.where(T1() > .5 * ch.L1, T2() - ch.F_PUNO[0], -1.), 0, 2)
    # canesú: delante, de la línea del pecho a la del hombro
    ax, y, z = X(); reg = cortar(M, reg, y - (1.098 - .035 * ss(ax / .10) + .02 * ss((ax - .10) / .09)), 0, 1)
    ax, y, z = X(); reg = cortar(M, reg, z + .072, 1, 0); reg = cortar(M, reg, T1() - .040, 1, 0)
    # franja blanca del pecho y de las mangas (solo por delante)
    ax, y, z = X(); reg = cortar(M, reg, y - 1.030, 0, 4); ax, y, z = X(); reg = cortar(M, reg, y - 1.047, 4, 0); ax, y, z = X(); reg = cortar(M, reg, z + .085, 4, 0)
    D = lambda: ch.sdf_partes(M['PR'], *ctx); d = D(); reg = cortar(M, reg, np.where(d[2] * ch.L1 > .02, d[0] - d[1], -1.), 4, 0)      # la del pecho termina en la axila
    reg = cortar(M, reg, T1() - .107, 0, 5); reg = cortar(M, reg, T1() - .124, 5, 0); eb = nrm(np.array([0, .45, 1.])); pb = ch.S + .108 * nrm(ctx[1] - ch.S)
    reg = cortar(M, reg, (M['PR'] - pb) @ eb + .022, 5, 0); d = D(); reg = cortar(M, reg, d[1] - d[0], 5, 0)                              # la de la manga, solo por delante
    reg[reg >= 4] = 3
    M['NR'] = nrm(M['NR']); M['WH'] = M['WH'] / M['WH'].sum(1, keepdims=True)
    # ---------- 2. a la pose de enlace
    Mt = ch.matrices(Q_UA, Q_FA); P, Nb = ch.a_enlace(M['PR'], M['NR'], M['WH'], Mt); W = np.zeros((len(P), len(jn)))
    for i, k in enumerate(HUESOS): W[:, jn.index(k)] = M['WH'][:, i]
    # ---------- 3. UV y textura
    at = xatlas.Atlas(); at.add_mesh(M['PR'].astype(np.float32), M['F'].astype(np.uint32), M['NR'].astype(np.float32)); po = xatlas.PackOptions(); size = 2048 if nivel == 'ultra' else 1024
    po.resolution = size; po.padding = 6; po.bilinear = True; at.generate(xatlas.ChartOptions(), po); vm, fi, uv = at[0]; fi = fi.astype(int); print('islas', at.chart_count, 'atlas', at.width, at.height, 'util', round(float(at.utilization), 2))
    uv = uv * np.array([at.width, at.height]) / max(at.width, at.height); K = dict(F=fi, PR=M['PR'][vm]); gc, gn = pintar(K, reg, uv, size, ctx)
    j = dict(P=P[vm], N=Nb[vm], W=W[vm], UV=uv, F=fi)
    pieza = {n: sub(j, reg == i) for i, n in enumerate(('Shirt', 'JacketSeam', 'Collar', 'Zipper'))}
    ti = [G.imagen(gc), G.imagen(gn)]
    for n in ('Shirt', 'JacketSeam', 'Collar'):
        mt = G.j['materials'][G.prim[n]['material']]; mt['pbrMetallicRoughness']['baseColorTexture'] = dict(index=ti[0]); mt['normalTexture'] = dict(index=ti[1], scale=1)
    ctxG = dict(jn=jn, M=j, reg=reg, uv0=uv, tex=(gc, gn)); extras = piezas(G, jn, j, reg, uv, size, nivel)
    neutro = {n: G.leer(n)['UV'][0] for n in ('Zipper', 'GloveSeam', 'Strap', 'Metal')}
    plano = lambda m, uv_: dict(m, UV=np.tile(uv_, (len(m['P']), 1)))
    # ---------- 4. limpieza de piezas sueltas
    tr = {'Chest', 'Spine', 'Pelvis', 'UpperArmL', 'UpperArmR', 'ForearmL', 'ForearmR'}; mano = {'HandL', 'HandR'}; pierna = {'ThighL', 'ThighR'}
    lim = {'BootStrap': lambda a, b, h: h == 'Head' or h in mano, 'Metal': lambda a, b, h: h in tr or h in mano or h in pierna or (h[:4] == 'Shin' and a[1] > .3) or (h == 'Head' and b[2] > -.06 and b[1] < 1.40 and a[0] > -.05 and b[0] < .05) or (h == 'Head' and b[1] < 1.33),
           'Zipper': lambda a, b, h: h in tr or h in pierna or h[:4] == 'Shin', 'Collar': lambda a, b, h: True,
           'Strap': lambda a, b, h: h in tr or (h in mano and b[2] > -.20) or (h == 'Head' and b[1] < 1.40),
           'GloveSeam': lambda a, b, h: h not in mano or b[2] > -.186 or b[1] > .940, 'Gloves': lambda a, b, h: b[2] > -.15}
    for n, f in lim.items(): lim[n] = quitar_islas(G.leer(n), f, jn) if n != 'Collar' else None
    G.poner('Shirt', pieza['Shirt']); G.poner('JacketSeam', unir([pieza['JacketSeam']] + extras.get('JacketSeam', []))); G.poner('Collar', unir([pieza['Collar']] + extras.get('Collar', [])))
    for n, u in (('Zipper', 'Zipper'), ('GloveSeam', 'GloveSeam'), ('Strap', 'Strap'), ('Metal', 'Metal'), ('Gloves', 'GloveSeam'), ('BootStrap', 'Strap')):
        G.poner(n, unir([lim[n]] + [plano(m, neutro[u]) for m in ([pieza['Zipper']] if n == 'Zipper' else []) + extras.get(n, [])]))
    # ---------- 5. botas (asomaban trozos blancos por la pierna del pantalón) y cadera
    b = G.leer('Boots'); q = b['P']; f = b; k = ss((q[:, 1] - .245) / .05) + .35 * ss((q[:, 1] - .305) / .03); c = np.array([.1165, 0, -.105])
    c_ = np.where(f['P'][:, :1] > 0, c, c * MIR); f['P'][:, [0, 2]] += ((c_ - f['P']) * (.13 * k)[:, None])[:, [0, 2]]; G.poner('Boots', f)
    for n in ('Pants', 'PantSeam'):   # cadera un pelito más angosta: 5 %, se funde hacia la rodilla
        m = G.leer(n)
        if n == 'PantSeam': m = quitar_islas(m, lambda a, b, h: b[2] > -.08 and b[1] > .39, jn); m['P'] = m['P'] + m['N'] * .0008
        y = m['P'][:, 1]; m['P'][:, 0] *= 1 - .05 * ss((y - .48) / .2); m = pesos_cadera(m, jn, pieza['Shirt'])
        if n == 'Pants': pant = m; m = unir([m, cintura(m, pieza['Shirt'])])
        else: m = unir([m] + [plano(c, neutro.get('PantSeam', m['UV'][0])) for c in costuras_atras(pant)])
        G.poner(n, m)
    tot = sum(len(G.acc(p['indices'])) // 3 for p in G.prim.values()); print('TRIS total', tot); G.webp(); G.guardar(out)


def costuras_atras(p):
    """líneas celestes de atrás: se proyectan sobre el pantalón ya alisadas (antes seguían cada arruga y salían con escalones y cortes)"""
    S = ch.muestras(p['P'], p['F'], .0025); S = S[S[:, 2] > -.125]; T = cKDTree(S[:, :2]); N0 = p['N']; k0 = N0[:, 2] > .2; Tv = cKDTree(p['P'][k0]); Nv = N0[k0]; Wv = p['W'][k0]; uv0 = p['UV'][:1]; R = []
    suave = lambda a, s: ndi.gaussian_filter1d(a, s, axis=0, mode='nearest')
    for pts in ([(0, .822), (0, .738)], [(.046, .590), (.075, .583), (.107, .582), (.140, .590), (.166, .604)], [(-.046, .590), (-.075, .583), (-.107, .582), (-.140, .590), (-.166, .604)], [(.1065, .584), (.111, .49), (.1125, .405)], [(-.1065, .584), (-.111, .49), (-.1125, .405)]):
        q = np.array(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = int(d[-1] / .005) + 2; t = np.linspace(0, d[-1], n)
        from scipy.interpolate import PchipInterpolator
        xy = PchipInterpolator(d, q)(t); z = np.array([np.percentile(S[i, 2], 95) if len(i) else np.nan for i in T.query_ball_point(xy, .006)]); ok = np.isfinite(z); z = np.interp(t, t[ok], z[ok]); z = np.maximum(z, suave(z, 5.)); z = np.maximum(suave(z, 2.5), z - .0015)
        c = np.c_[xy, z]; vec = Tv.query(c, k=24)[1]; nn = nrm(suave(nrm(Nv[vec].mean(1)), 3)); w = suave(Wv[vec].mean(1), 2); g = nrm(np.gradient(c, axis=0)); la = nrm(np.cross(nn, g)); r = np.stack([c + la * o * .0095 + nn * a for o, a in ((-.5, -.005), (-.45, .0034), (.45, .0034), (.5, -.005))], 1)
        i = np.arange(n - 1)[:, None] * 4 + np.arange(3); a, b, e, f = i, i + 1, i + 5, i + 4; F = np.vstack([np.stack([a, b, e], -1).reshape(-1, 3), np.stack([a, e, f], -1).reshape(-1, 3)]); P = r.reshape(-1, 3); N = ch.normales(P, F)
        if (N * np.repeat(nn, 4, 0)).sum(1).mean() < 0: F = F[:, ::-1]; N = -N
        W = np.repeat(w, 4, 0); R.append(dict(P=P, N=N, F=F, W=W / W.sum(1, keepdims=True), UV=np.zeros((len(P), 2))))
    return R


def pesos_cadera(m, jn, sh):
    """el muslo mandaba entero hasta la pretina y todo el pliegue de la cadera se estiraba en 2 cm: ahora se reparte en 17 cm alrededor de la articulación"""
    P = m['P']; y = P[:, 1]; k = ss((P[:, 2] + .10) / .16); t = ss((.805 - .02 * k - y) / .17); l = ss((P[:, 0] + .06) / .12); a = ss((y - .60) / .06)[:, None]; sp = ss((y - .755) / .05) * .45 * (1 - t); N = np.zeros_like(m['W'])
    for n, w in (('ThighL', t * l), ('ThighR', t * (1 - l)), ('Spine', sp), ('Pelvis', 1 - t - sp)): N[:, jn.index(n)] = w
    W = m['W'] * (1 - a) + N * a; t = ss((y - .735) / .05)[:, None]; m['W'] = W * (1 - t) + sh['W'][cKDTree(sh['P']).query(P)[1]] * t   # arriba sigue a la chaqueta: el borde no se asoma
    k = 1 - .05 * ss((y - .75) / .03); P[:, 0] *= k; P[:, 2] = (P[:, 2] + .02) * k - .02; return m


def cintura(p, sh, n=48):
    """la pretina sigue hacia arriba por dentro de la chaqueta: al agacharse se veía el interior vacío del pantalón"""
    P = p['P']; c = np.array([0, 0, -.02]); th = np.linspace(0, 2 * np.pi, n, endpoint=False); d = np.stack([np.sin(th), 0 * th, np.cos(th)], 1); k = (P[:, 1] > .715) & (P[:, 1] < .765); q = P[k] - c; an = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2])
    dif = np.abs((an[None] - th[:, None] + np.pi) % (2 * np.pi) - np.pi); R0 = np.array([np.percentile(r[f], 15) if (f := e < .12).any() else np.nan for e in dif]); R0 = np.interp(np.arange(n), np.where(np.isfinite(R0))[0], R0[np.isfinite(R0)]); R0 = (R0 + np.roll(R0[::-1], 1)) / 2; R0 = ndi.gaussian_filter1d(R0, 1.5, mode='wrap')
    ys = [.715, .745, .775, .805, .835, .840]; ks = [.80, .92, .95, .94, .90, .02]; P2, F = loft(np.array([c + d * (R0 * k_)[:, None] + [0, y, 0] for y, k_ in zip(ys, ks)]))
    wa = p['W'][cKDTree(P).query(P2)[1]]; wb = sh['W'][cKDTree(sh['P']).query(P2)[1]]; t = ss((P2[:, 1] - .745) / .07)[:, None]; W = wa * (1 - t) + wb * t
    return dict(P=P2, N=ch.normales(P2, F), F=F, UV=np.tile(p['UV'][np.argmin(np.abs(P[:, 1] - .73) + np.abs(P[:, 0]) + (P[:, 2] < 0))], (len(P2), 1)), W=W / W.sum(1, keepdims=True))


def piezas(G, jn, j, reg, uv, size, nivel):
    """cuello, cierre, bolsillos, muñecas de guante y correa del casco"""
    from scipy.interpolate import LinearNDInterpolator
    out = {k: [] for k in ('Collar', 'JacketSeam', 'Zipper', 'Metal', 'Strap', 'GloveSeam', 'Gloves')}; hi = nivel == 'ultra'
    # --- cuello alto: tubo con borde redondeado, sigue la nuca
    n = 56 if hi else 32; th = np.linspace(0, 2 * np.pi, n, endpoint=False); R = []
    perf = [(-.030, .0560), (-.012, .0640), (.002, .0695), (.018, .0692), (.030, .0685), (.0345, .0672), (.036, .0650), (.0345, .0628), (.028, .0618), (.008, .0615), (-.012, .0615)]
    for dy, r in perf:
        s_, c_ = np.sin(th), np.cos(th); k = np.clip((dy + .012) / .048, 0, 1); R.append(np.stack([r * .985 * s_, 1.222 + dy + .006 * c_ * k, -.097 - .010 * k + r * 1.0 * c_ - np.maximum(0, c_) * (.024 if dy < 0 else .010 if dy < .01 else 0)], 1))
    P, F = loft(np.array(R)); N = ch.normales(P, F); h = np.repeat([p[0] for p in perf], n); wH = .55 * ss((h + .005) / .04)
    # --- superficie del frente para pegar cintas
    f = np.unique(j['F']); f = f[(j['N'][f][:, 2] < -.02) & (np.abs(j['P'][f][:, 0]) < .185)]; tr = np.where(np.isin(j['F'], f).all(1))[0]; V = j['P'][f]; it = LinearNDInterpolator(V[:, :2], np.hstack([V[:, 2:], j['N'][f], j['W'][f]]))
    uS = uv[f[np.argmin(np.abs(V[:, 0] - .06) + np.abs(V[:, 1] - 1.0))]]
    out['Collar'].append(dict(P=P, N=N, F=F, UV=np.tile(uS, (len(P), 1)), W=w_de(jn, len(P), Chest=1 - wH, Head=wH)))   # misma tela lisa que la chaqueta
    def cinta(pts, ancho, alto, dens=.006):
        pts = np.array(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; t = np.linspace(0, d[-1], max(2, int(d[-1] / dens))); p = np.stack([np.interp(t, d, pts[:, i]) for i in (0, 1)], 1); g = nrm(np.gradient(p, axis=0)); nn = np.stack([-g[:, 1], g[:, 0]], 1); r = []
        for o, a in ((-.5, -.001), (-.42, alto), (.42, alto), (.5, -.001)): q = it(p + nn * o * ancho); r.append(np.hstack([np.stack([p[:, 0] + nn[:, 0] * o * ancho, p[:, 1] + nn[:, 1] * o * ancho, q[:, 0]], 1) + nrm(q[:, 1:4]) * a, q[:, 4:]]))
        r = np.stack(r, 1); ok = ~np.isnan(r).any((1, 2)); r = r[ok]; k = len(r); A = r.reshape(-1, r.shape[2]); i = np.arange(k - 1)[:, None] * 4 + np.arange(3); a, b, c, d = i, i + 1, i + 5, i + 4; F = np.vstack([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        P = A[:, :3]; N = ch.normales(P, F)
        if N[:, 2].mean() > 0: F = F[:, ::-1]; N = -N
        return dict(P=P, N=N, F=F, W=A[:, 3:] / A[:, 3:].sum(1, keepdims=True), UV=np.tile(uS, (len(P), 1)))
    out['Zipper'].append(cinta([(0, .782), (0, 1.205)], .0135, .0024, .004)); out['Strap'].append(cinta([(0, .784), (0, 1.203)],   .0034, .0056, .004))
    for s in (1, -1):
        out['JacketSeam'] += [cinta([(s * .012, .803), (s * .012, 1.09)], .0024, .0012)]                                      # vivo junto al cierre
        out['Zipper'].append(cinta([(s * .098, .860), (s * .128, .935)], .0070, .0018, .004)); out['Strap'].append(cinta([(s * .0988, .862), (s * .1272, .933)], .0016, .0034, .004))   # bolsillos
    # tiradores: tablita metálica
    for p0, d in (((0, 1.196), (0, -.018)), ((.128, .933), (-.004, -.014)), ((-.128, .933), (.004, -.014))): out['Metal'].append(cinta([p0, (p0[0] + d[0], p0[1] + d[1])], .0052, .0048, .003))
    # --- muñeca del guante: tubo entre el puño de la manga (antebrazo) y el puño cerrado (mano)
    Hd, E = J['HandL'], J['ForearmL']; e = nrm(Hd - E); a, b = marco(e); n = 36 if hi else 22; th = np.linspace(0, 2 * np.pi, n, endpoint=False); cen = np.array([.2005, .880, -.222]) - Hd; cen = cen - e * (cen @ e)
    def tubo(perf, w=(-.100, -.058)):
        R = []; H = []
        for s_, r in perf: k = ss((s_ + .10) / .06); R.append(Hd + e * s_ + cen * k * .8 + np.cos(th)[:, None] * a * r * 1.02 + np.sin(th)[:, None] * b * r * .98); H += [s_] * n
        P, F = loft(np.array(R)); wh = ss((np.array(H) - w[0]) / (w[1] - w[0])); return dict(P=P, N=ch.normales(P, F), F=F, W=w_de(jn, len(P), HandL=wh, ForearmL=1 - wh), UV=np.zeros((len(P), 2)))
    par = lambda m: [m, espejar(m, jn)]
    out['Gloves'] += par(tubo([(-.125, .036), (-.110, .038), (-.095, .0392), (-.085, .0392), (-.075, .0385), (-.066, .0385), (-.056, .042), (-.046, .046), (-.036, .046), (-.026, .040)]))
    an = lambda s0, s1, r, g: tubo([(s0, r - .003), (s0 + .0008, r + g), (s1 - .0008, r + g), (s1, r - .003)])
    out['GloveSeam'] += par(an(-.0800, -.0770, .0392, .0022)); out['Strap'] += par(an(-.0745, -.0600, .0400, .0068))
    # --- correa del casco: de los lados baja pegada a la mandíbula y cierra bajo el mentón
    Vs = G.leer('Skin')['P']; ce = np.array([0, 1.30, -.13]); dv = Vs - ce; rv = np.linalg.norm(dv, axis=1); uv_ = dv / rv[:, None]
    from scipy.interpolate import CubicSpline
    pts = np.array([(.088, 1.340, -.090), (.080, 1.296, -.106), (.056, 1.262, -.138), (.026, 1.243, -.168), (0, 1.238, -.176)]); pts = np.vstack([pts, pts[-2::-1] * MIR]); m = 48
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; u = nrm(CubicSpline(d, pts)(np.linspace(0, d[-1], m)) - ce); r = np.array([np.percentile(rv[np.argsort(-(uv_ @ q))[:14]], 85) for q in u]); r = ndi.gaussian_filter1d(r, 2, mode='nearest')
    p = ce + u * r[:, None]; g = nrm(np.gradient(p, axis=0)); o = nrm(u - g * (u * g).sum(1, keepdims=True)); lat = np.cross(g, o); R = [p + lat * q * .0095 + o * a_ for q, a_ in ((-.5, -.002), (-.5, .0030), (.5, .0030), (.5, -.002))]
    P, F = loft(np.array(R).transpose(1, 0, 2)); P2 = P[F].reshape(-1, 3); F2 = np.arange(len(P2)).reshape(-1, 3); out['Strap'].append(dict(P=P2, N=ch.normales(P2, F2), F=F2, W=w_de(jn, len(P2), Head=1.), UV=np.zeros((len(P2), 2))))
    return out


if __name__ == '__main__': main(*sys.argv[1:5])
