"""python nico.py  -> juego/nico_u.glb (Ultra) y juego/nico_b.glb (Baja), sin comprimir. Necesita build/b.npz y tex/ (cabeza.py b; pinta.py b) y la ropa del Clásico (V5U).
Una sola malla 'cuerpo' (piel + boca + ojos + dientes + lengua + pestañas, con morphs) y otra 'pelo'; un solo atlas. La barba no va en el archivo: el juego arma sus capas con _MASC."""
import sys, os, json, struct, numpy as np
os.environ['DUMP'] = '1'; sys.argv = ['arma.py', 'b']
exec(compile(open('arma.py').read(), 'arma.py', 'exec'))     # deja P, T, UV, D, C, obj_ (piezas) en memoria
from PIL import Image
from io import BytesIO
OUT = 'juego'; os.makedirs(OUT, exist_ok=True); W3 = lambda c: np.array(c, np.float32)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# ---- franja de abajo del atlas (v < .147): dos cuencas apretadas | ojo | dientes | cuello | muestras lisas
SW = {'boca': (.785, .072), 'lengua': (.835, .072), 'pest': (.885, .072), 'pelo': (.95, .072)}
def uvpiel(u):
    u = u.copy(); lo = u[..., 1] < .147; a = lo & (u[..., 0] < .5); u[..., 0] = np.where(a, u[..., 0] * .23, u[..., 0]); b = lo & (u[..., 0] > .752); u[..., 0] = np.where(b, SW['boca'][0], u[..., 0]); u[..., 1] = np.where(b, SW['boca'][1], u[..., 1]); return u
def atlas(n):
    im = Image.open('tex/b_piel.png').convert('RGB'); N_ = im.width; h = N_ - int(N_ * .853); y0 = N_ - h; A = im.copy(); st = im.crop((0, y0, N_, N_)); q = st.crop((0, 0, N_ // 2, h)).resize((int(N_ * .115), h), Image.LANCZOS)
    A.paste((128, 90, 70), (0, y0, N_ // 2, N_)); A.paste(q, (0, y0))
    e = int(N_ * .1416); A.paste(Image.open('tex/b_ojo.png').convert('RGB').resize((e, e), Image.LANCZOS), (int(N_ * .13), int(N_ * (1 - .1446))))
    A.paste(Image.open('tex/dientes.png').convert('RGB').resize((int(N_ * .215), int(N_ * .06)), Image.LANCZOS), (int(N_ * .28), int(N_ * (1 - .13))))
    A.paste((255, 255, 255), (int(N_ * .756), y0 + 6, N_, N_)); return A.resize((n, n), Image.LANCZOS)
def anor(n):
    im = Image.open('tex/b_nor.png').convert('RGB'); A = im.copy(); N_ = im.width; A.paste((128, 128, 255), (0, int(N_ * .853), N_ // 2, N_)); A.paste((128, 128, 255), (int(N_ * .752), int(N_ * .853), N_, N_)); return A.resize((n, n), Image.LANCZOS)
lin = lambda c: np.array(c, float) ** 2.2
hel_, cu = bh, br_                                         # casco y ropa: lo que tapan no se manda
from mathutils import Vector as Ve
def visible(Pt, Nn, n=90, seed=1):
    r = np.random.default_rng(seed); d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); out = np.zeros(len(Pt), bool)
    for i, (p, m) in enumerate(zip(Pt, Nn)):
        o = Ve(p + m * .0015)
        for v in d[(d @ m) > .02]:
            v = Ve(v)
            if hel_.ray_cast(o, v, .5)[0] is None and cu.ray_cast(o, v, .5)[0] is None and bf.ray_cast(o, v, .5)[0] is None: out[i] = True; break
    return out
im = np.asarray(Image.open('tex/b_bm.png'), np.float32) / 255
def masc(uv): h = im.shape[0]; x = np.clip((uv[:, 0] * h).astype(int), 0, h - 1); y = np.clip(((1 - uv[:, 1]) * h).astype(int), 0, h - 1); return im[y, x]
from scipy.ndimage import gaussian_filter as gf
im = gf(im, 5)
OR = {n: oreja(D['S_' + n]) + sh3 for n in ['base'] + EX}
# ---- la cabeza cabe en el casco: hacia cada lado (ángulo, altura) la piel queda 6 mm por dentro de la cáscara y el pelo a no más de 3,5 mm de la piel.
# Sin esto la nuca salía 3 cm por detrás del casco y las orejas por los lados. Debajo del borde sigue el mismo tope, para que el cuello suba derecho y entre en el casco.
from scipy.ndimage import gaussian_filter1d as g1, minimum_filter as mf
CZ, YS, AS = -.075, np.arange(1.225, 1.500, .0025), np.radians(np.arange(-180, 180, 2.)); LIM = np.full((len(AS), len(YS)), np.nan)
for i, a in enumerate(AS):
    for j, y in enumerate(YS):
        h_ = bh.ray_cast(Vector((0, y, CZ)), Vector((np.sin(a), 0, -np.cos(a))), .4)
        if h_[0] is not None: LIM[i, j] = h_[3]
    ok_ = np.flatnonzero(~np.isnan(LIM[i]))
    if len(ok_): LIM[i, :ok_[0]] = LIM[i, ok_[0]] + (9 if abs(a) < np.radians(84) else 0); LIM[i, ok_[-1]:] = LIM[i, ok_[-1]]
LIM = np.where(np.isnan(LIM), 9, LIM); LIM = mf(LIM, size=(3, 3), mode=('wrap', 'nearest')); LIM = np.where(LIM > 1, .30, LIM); LIM = np.minimum(LIM, g1(g1(LIM, 1.5, axis=0, mode='wrap'), 1.5, axis=1))
from scipy.interpolate import RegularGridInterpolator as RG
_i = RG((np.r_[AS, np.pi], YS), np.r_[LIM, LIM[:1]], bounds_error=False, fill_value=None)
def tope(Q): return _i(np.c_[np.arctan2(Q[:, 0], -(Q[:, 2] - CZ)), np.clip(Q[:, 1], YS[0], YS[-1])]) - .006
def radio(Q): return np.hypot(Q[:, 0], Q[:, 2] - CZ)
def pon(Q, r): k = r / (radio(Q) + 1e-9); Q = Q.copy(); Q[:, 0] *= k; Q[:, 2] = CZ + (Q[:, 2] - CZ) * k; return Q
def cabe(Q, s=.004): r, m = radio(Q), tope(Q); d = r - m; return pon(Q, np.where(d < -s, r, np.where(d > s, m, r - (d + s) ** 2 / (4 * s))))     # mínimo suave
print('piel fuera del casco antes: %.1f mm' % ((radio(OR['base']) - tope(OR['base']) - .006).max() * 1000))
_viejo = bf; OR = {n: cabe(Q) for n, Q in OR.items()}; bf = BVHTree.FromPolygons([tuple(p) for p in OR['base']], [tuple(int(i) for i in t) for t in T])
# con la boca muy abierta el piso de la boca bajaba más que el borde del cuello de la chaqueta y se veía la tela adentro: ese piso queda siempre por encima
_d = [(x, z) for x in (-.011, -.005, 0, .005, .011) for z in (-.011, -.005, 0, .005, .011)]
for n in EX:
    Q = OR[n]; k = 0
    for i in ub:
        p = Q[i]; t = [h_[0][1] for h_ in (br_.ray_cast(Vector((p[0] + x, p[1] + .035, p[2] + z)), Vector((0, -1, 0)), .06) for x, z in _d) if h_[0] is not None]
        if t and max(t) + .009 > p[1]: p[1] = max(t) + .009; k += 1
    print('piso de la boca subido', n, k)
def pelocabe(p):        # el mechón conserva su alto sobre la piel, aplastado donde está el casco
    p = np.array(p); r = radio(p); alto = np.array([_viejo.find_nearest(Vector(q))[3] for q in p]); base = pon(p, r - alto); q = pon(p, np.minimum(radio(cabe(base)) + alto, tope(p) + .0035)); return q
LISTA = [(pelocabe(p), r, t) for p, r, t in LISTA]
def nrm_(Q, T): a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; f = np.cross(b - a, c - a); n = np.zeros_like(Q); [np.add.at(n, T[:, i], f) for i in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
NB = nrm_(OR['base'], T); vis = visible(OR['base'], NB)
bf0 = bf
for n in ('susto', 'risa'):     # con la boca abierta se ve más adentro: esas caras también van
    bf = BVHTree.FromPolygons([tuple(p) for p in OR[n]], [tuple(int(i) for i in t) for t in T]); vis |= visible(OR[n], nrm_(OR[n], T), 120, 3)
bf = bf0; vis; print('vértices de piel visibles', vis.sum(), len(vis))
def pieza(Q, F, uv, col, morph=None, N=None, masc_=None):
    """Q vértices, F tris, uv por esquina (nF,3,2) -> vértices únicos por (vértice, uv)"""
    key = np.c_[F.ravel(), np.round(uv.reshape(-1, 2) * 1e5)].astype(np.int64); _, i0, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = F.ravel()[i0]; u = uv.reshape(-1, 2)[i0]
    N = nrm_(Q, F) if N is None else N; c = np.asarray(col, float); c = np.tile(c, (len(vi), 1)) if c.ndim == 1 else c[vi]
    return dict(P=Q[vi], N=N[vi], uv=u, C=c, F=inv.reshape(-1, 3), M=[(morph[n] - Q)[vi] if morph else np.zeros((len(vi), 3)) for n in EX], B=np.zeros(len(vi)) if masc_ is None else masc_(u))
def junta(L):
    o = {k: np.concatenate([p[k] for p in L]) for k in ('P', 'N', 'uv', 'C', 'B')}; o['M'] = [np.concatenate([p['M'][i] for p in L]) for i in range(len(EX))]; b = 0; F = []
    for p in L: F.append(p['F'] + b); b += len(p['P'])
    o['F'] = np.concatenate(F); return o
def cinta(lista, cada, pasos, ancho):       # pelo: cintas de 2 vértices por paso, con la normal curvada hacia afuera
    V, N_, F, K = [], [], [], []
    for pts, r, tono in lista[::cada]:
        t = np.linspace(0, len(pts) - 1, pasos); p = np.stack([np.interp(t, np.arange(len(pts)), pts[:, k]) for k in range(3)], 1); tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; b0 = len(V)
        nn = np.array([bf.find_nearest(Ve(q))[1] for q in p]); s = np.cross(tg, nn); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; w = r * ancho * (1 - np.linspace(0, 1, pasos) ** 2.2 * .92)
        for i in range(pasos):
            for sg in (1, -1): V.append(p[i] + s[i] * w[i] * sg); m = nn[i] + s[i] * .7 * sg; N_.append(m / np.linalg.norm(m)); K.append(np.clip(pel * tono * (.74 + .42 * i / (pasos - 1)), 0, 1) ** 2.2)
        for i in range(pasos - 1):
            a = b0 + 2 * i; fn = np.cross(V[a + 1] - V[a], V[a + 3] - V[a]); F += [(a, a + 1, a + 3), (a, a + 3, a + 2)] if fn @ nn[i] > 0 else [(a, a + 3, a + 1), (a, a + 2, a + 3)]
    V, N_, F = np.array(V), np.array(N_), np.array(F); return V, N_, F, np.array(K)
def hacer(sal, nivel):
    U = UV[L]; Fz, Uz = T, U
    if nivel == 'b':        # malla gruesa: los cuadrados originales de MakeHuman con las posiciones ya suavizadas
        nq = len(T) // 8; Q4 = T[:nq * 8].reshape(nq, 4, 2, 3); U4 = U[:nq * 8].reshape(nq, 4, 2, 3, 2); nc = T[:, :][T < 1e9].max() + 1
        # el vértice grueso de cada subcuadrado es el que no se repite en los otros tres
        F2, U2 = [], []
        for q in range(nq):
            s = Q4[q].reshape(4, 6); cen = [v for v in set(s[0]) if all(v in set(s[k]) for k in range(1, 4))][0]; co, cuv = [], []
            for k in range(4):
                otros = set(np.concatenate([s[j] for j in range(4) if j != k])); v = [x for x in s[k] if x not in otros][0]; co.append(v); cuv.append(U4[q, k].reshape(6, 2)[list(s[k]).index(v)])
            F2 += [(co[0], co[1], co[2]), (co[0], co[2], co[3])]; U2 += [(cuv[0], cuv[1], cuv[2]), (cuv[0], cuv[2], cuv[3])]
        Fz, Uz = np.array(F2), np.array(U2)
        a, b, c = [OR['base'][Fz[:, i]] for i in range(3)]; fn = np.cross(b - a, c - a); mal = (fn * NB[Fz].sum(1)).sum(1) < 0; print('caras al revés', mal.mean())
        if mal.mean() > .5: Fz, Uz = Fz[:, ::-1], Uz[:, ::-1]
    ok = vis[Fz].any(1); zb = OR['base'][Fz].mean(1); inb = Uz.mean(1)[:, 1] < .147; boca = inb & (Uz.mean(1)[:, 0] > .752); ok |= boca; soc = inb & (Uz.mean(1)[:, 0] < .5) & (zb[:, 2] > -.182); ok &= ~soc
    Lp = [pieza(OR['base'], Fz[ok & ~boca], uvpiel(Uz[ok & ~boca]), (.80, .76, .74), OR, NB, None), pieza(OR['base'], Fz[boca], uvpiel(Uz[boca]), lin((.20, .06, .06)), OR, NB)]
    # máscara de la barba por vértice (con la uv original)
    k = np.c_[Fz[ok & ~boca].ravel(), np.round(uvpiel(Uz[ok & ~boca]).reshape(-1, 2) * 1e5)].astype(np.int64); _, i0 = np.unique(k, axis=0, return_index=True); Lp[0]['B'] = masc(Uz[ok & ~boca].reshape(-1, 2)[i0])
    global ball
    for e in D['eyes']:
        V, U_, F = ojo(e[:3], e[3] * .985, *((28, 11) if nivel == 'u' else (16, 6))); V = V + sh3; Lp.append(pieza(V, F, np.array([.13, .003]) + U_[F] * .1416, (.74, .74, .74)))
    tri = lambda fs: np.array([(f[0], f[i], f[i + 1]) for f in fs for i in range(1, len(f) - 1)])
    for g in ('helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue'):
        u_, F = comp(None, tri(G[g])); Q = D['R_base'][u_]; zc = Q[:, 2].max() - .004; U_ = np.c_[.5 + np.arctan2(Q[:, 0], -(Q[:, 2] - zc)) / np.pi * .92, (Q[:, 1] - Q[:, 1].min()) / np.ptp(Q[:, 1])]; U_ = np.array([.28, .07]) + U_ * [.215, .06]; ln = 'tongue' in g
        if ln: U_ = np.tile(SW['lengua'], (len(Q), 1))
        Lp.append(pieza(Q + sh3, F, U_[F], lin((.42, .15, .15)) if ln else (1, .97, .92), {**{n: D['R_' + n][u_] + sh3 for n in EX}}))
    paso = 3 if nivel == 'u' else 7
    for g, (W, mk) in PEST.items():
        W2 = W[::paso]; g_ = .75 * paso ** .6; f = lambda R: mk(R, W2, g_) + sh3; F = np.concatenate([np.array([(0, 1, 2), (0, 2, 3), (3, 2, 4)]) + 5 * i for i in range(len(W2))]); V = f(D['R_base']); Lp.append(pieza(V, F, np.tile(SW['pest'], (len(F), 3, 1)), lin((.06, .04, .035)), {n: f(D['R_' + n]) for n in EX}))
    cp = junta(Lp)
    V, N_, F, K = cinta(LISTA, *((1, 5, 1.0) if nivel == 'u' else (2, 4, 1.7))); vf = visible(V, N_, 60, 2); F = F[vf[F].any(1)]; pl = pieza(V, F, np.tile(SW['pelo'], (len(F), 3, 1)), K, None, N_)
    print(nivel, 'cuerpo', len(cp['P']), 'vért', len(cp['F']), 'tris | pelo', len(pl['P']), len(pl['F']))
    escribe(sal, cp, pl, 2048 if nivel == 'u' else 1024, nivel == 'u')
def ojo(c, r, nu, nv):
    V, U, F = [], [], []
    for i in range(nv + 1):
        th = math.pi * .60 * (i / nv) ** .9
        for j in range(nu):
            ph = 2 * math.pi * j / nu; s = math.sin(th); q = np.array([s * math.cos(ph), s * math.sin(ph), -math.cos(th)]); b = 1 + .035 * max(0, 1 - (th / .50) ** 2); V.append(c + q * r * b); e = s if th < math.pi / 2 else 1.; U.append((.5 + .5 * e * math.cos(ph) * .985, .5 + .5 * e * math.sin(ph) * .985))
    for i in range(nv):
        for j in range(nu): a, b_, c_, d = i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j; F += [(a, b_, c_), (a, c_, d)]
    return np.array(V), np.array(U), np.array(F)
def escribe(f, cp, pl, tam, nor):
    buf = bytearray(); bv, ac = [], []
    def add(a, tipo, target=34962, mm=False):
        a = np.ascontiguousarray(a); 
        while len(buf) % 4: buf.append(0)
        bv.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, **({'target': target} if target else {}))); buf.extend(a.tobytes()); ct = {'f': 5126, 'I': 5125}[a.dtype.char if a.dtype.char != 'L' else 'I']; d = dict(bufferView=len(bv) - 1, componentType=ct, count=len(a), type=tipo)
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        ac.append(d); return len(ac) - 1
    def blob(img, fmt, **k): b = BytesIO(); img.save(b, fmt, **k); 
    f32 = lambda a: np.asarray(a, np.float32); ms = []
    for nm, o, mo in (('cuerpo', cp, True), ('pelo', pl, False)):
        at = dict(POSITION=add(f32(o['P']), 'VEC3', mm=True), NORMAL=add(f32(o['N']), 'VEC3'), TEXCOORD_0=add(f32(np.c_[o['uv'][:, 0], 1 - o['uv'][:, 1]]), 'VEC2'), COLOR_0=add(f32(np.clip(o['C'], 0, 1)), 'VEC3'))
        if mo: at['_MASC'] = add(f32(np.clip(o['B'], 0, 1)), 'SCALAR')
        p = dict(attributes=at, indices=add(o['F'].astype(np.uint32).ravel(), 'SCALAR', 34963), material=0)
        if mo: p['targets'] = [dict(POSITION=add(f32(np.where(np.abs(m) < 8e-5, 0, m)), 'VEC3', mm=True)) for m in o['M']]
        ms.append(dict(name=nm, primitives=[p], **({'weights': [0.] * len(EX), 'extras': {'targetNames': EX}} if mo else {})))
    imgs = []
    for im_ in [atlas(tam)] + ([anor(1024)] if nor else []):
        b = BytesIO(); im_.save(b, 'PNG')
        while len(buf) % 4: buf.append(0)
        bv.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(b.getvalue()))); buf.extend(b.getvalue()); imgs.append(dict(bufferView=len(bv) - 1, mimeType='image/png', name='nico_c' if not imgs else 'nico_n'))
    m = dict(name='Nico', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.56), doubleSided=True, **({'normalTexture': dict(index=1, scale=.6)} if nor else {}))
    while len(buf) % 4: buf.append(0)
    j = dict(asset=dict(version='2.0', generator='nico.py'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=[dict(name=q['name'], mesh=i) for i, q in enumerate(ms)], meshes=ms, materials=[m], textures=[dict(source=i, sampler=0) for i in range(len(imgs))], images=imgs, samplers=[dict(magFilter=9729, minFilter=9987)], accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(buf))])
    J = json.dumps(j).encode(); J += b' ' * (-len(J) % 4); open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(J) + len(buf)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)); print(f, os.path.getsize(f) // 1024, 'KB')
hacer(f'{OUT}/nico_u.glb', 'u'); hacer(f'{OUT}/nico_b.glb', 'b')
