# Cabeza nueva de Tomás: base anatómica de MakeHuman (hm08, CC0) con las proporciones de una persona real,
# piel/labios/cejas pintados por posición 3D, y los mismos huesos y gestos que usa el juego (CAR4 en index.html).
# Uso: MAKEHUMAN_DATA=<makehuman>/makehuman/data python3 tools/cabeza/build.py models/tomas_v4.wasm models/tomas_v5.wasm 2048
#      y lo mismo con tomas_v4l.wasm tomas_v5l.wasm 1024
import sys, io, json, struct
import numpy as np
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import mh, glb

OLD, OUT, TS = sys.argv[1], sys.argv[2], int(sys.argv[3])
rng = np.random.default_rng(7)
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
G = lambda d, r: np.exp(-(d / r) ** 2)

# ---------------- base y forma ----------------
V0, VT, F, FT, GR, names = mh.base()
gid = {n: i for i, n in enumerate(names)}
V = V0.copy()
for t, w in [('macrodetails/universal-male-young-averagemuscle-averageweight', .55), ('macrodetails/universal-male-child-averagemuscle-averageweight', .45),
             ('macrodetails/caucasian-male-young', .55), ('macrodetails/caucasian-male-child', .45),
             ('head/head-round', 1.0), ('head/head-fat-incr', .35),
             ('cheek/l-cheek-volume-incr', .65), ('cheek/r-cheek-volume-incr', .65),
             ('nose/nose-scale-vert-decr', .25), ('nose/nose-point-up', .2)]:
    try: V = mh.target(V, t, w)
    except FileNotFoundError: print('falta', t)
for t in ('left', 'right'): V = mh.target(V, 'expression/units/caucasian/eye-%s-opened-up' % t, .85)

# cara de reposo amable: una sonrisa apenas, para que no se vea serio
V = mh.target(V, 'expression/units/caucasian/mouth-corner-puller', .55)
for t in ('left', 'right'):
    for n_, w_ in (('up', .35), ('extern-up', .2)): V = mh.target(V, 'expression/units/caucasian/eyebrows-%s-%s' % (t, n_), w_)

def verts_de(gname):
    return np.array(sorted({v for f, g in zip(F, GR) if g == gid[gname] for v in f}))
ojo_l, ojo_r = verts_de('helper-l-eye'), verts_de('helper-r-eye')
EL, ER = (V[ojo_l].max(0) + V[ojo_l].min(0)) / 2, (V[ojo_r].max(0) + V[ojo_r].min(0)) / 2
RO = float(((V[ojo_l].max(0) - V[ojo_l].min(0)) / 2).mean())

body = verts_de('body')
W0_ = json.load(open(mh.R + 'rigs/default_weights.mhw'))['weights']
barb = np.array([i for i, x in W0_['jaw'] if x > .6]); barb = barb[(np.abs(V[barb, 0]) < .1) & (V[barb, 2] > EL[2] - .3)]
menton = float(V[barb, 1].min())
cue = V[verts_de('joint-neck')].mean(0)[1]
corte = min(cue + .02, menton - .28)
alto_c = float(V[body, 1].max()) - menton
cab = body[(V[body, 1] > corte) & (np.abs(V[body, 0]) < alto_c * .62)]
print('mentón', round(menton, 3), 'corte', round(float(corte), 3), 'cima', round(float(V[body, 1].max()), 3), 'ojos', EL.round(3))
en_cab = np.zeros(len(V), bool); en_cab[cab] = True
caras = [i for i in range(len(F)) if (GR[i] == gid['body'] and all(en_cab[v] for v in F[i]))]
dientesU = [i for i in range(len(F)) if GR[i] == gid['helper-upper-teeth']]
dientesL = [i for i in range(len(F)) if GR[i] == gid['helper-lower-teeth']]
lengua = [i for i in range(len(F)) if GR[i] == gid['helper-tongue']]

cima = V[cab, 1].max()
arriba = cab[V[cab, 1] > EL[1]]
zc = (V[arriba, 2].max() + V[arriba, 2].min()) / 2
S = .262 / (cima - menton)   # alto de barbilla a coronilla en metros
ORI = np.array([0, menton, zc]); DES = np.array([0, .054, -.014])
def a_juego(P): q = (P - ORI) * S; q = q * np.array([-1, 1, -1]); return q + DES
def d_juego(D): return D * S * np.array([-1, 1, -1])
P = a_juego(V)
# el nacimiento de los hombros salía por la espalda de la chaqueta: el cuello queda del grosor del de antes
def tope(v, lim, d=.006): return np.where(v > lim - d, lim - d * np.exp(-(v - (lim - d)) / d), v)
ys_c = [-.05, .020, .032, .048, .068, .095]
bajo = P[:, 1] < .095
P[:, 2] = np.where(bajo, tope(P[:, 2], np.interp(P[:, 1], ys_c, [.022, .026, .040, .056, .072, .095])), P[:, 2])
P[:, 0] = np.where(bajo, np.sign(P[:, 0]) * tope(np.abs(P[:, 0]), np.interp(P[:, 1], ys_c, [.056, .070, .078, .082, .090, .120])), P[:, 0])
E = a_juego(ER)   # ojo del lado x+ del juego ('R') es el derecho de MakeHuman
if E[0] < 0: E = a_juego(EL)
RO *= S
agr = np.ones(len(V0))
for sd_ in (1, -1):
    e_ = E * [sd_, 1, 1]; d_ = np.linalg.norm((P - e_) * [1, 1, .7], axis=1)
    f_ = 1 + .14 * ss(RO * 2.1, RO * 1.15, d_); P = e_ + (P - e_) * f_[:, None]; agr *= f_
RO *= 1.14
print('ojo', E.round(4), 'radio', round(RO, 4), 'alto cabeza', round((cima - menton) * S, 3), 'ancho', round(float(np.ptp(P[arriba, 0])), 3))

def expr(n, w=1.0):
    D = np.zeros_like(V0); D = mh.target(D, 'expression/units/caucasian/' + n, w); return d_juego(D)

# ---------------- pesos de la cara de MakeHuman ----------------
W0 = json.load(open(mh.R + 'rigs/default_weights.mhw'))['weights']
def peso_mh(*ks):
    w = np.zeros(len(V0))
    for k in ks:
        for i, x in W0.get(k, []): w[i] += x
    return np.clip(w, 0, 1)
w_jaw = peso_mh('jaw', 'oris01', 'oris07.L', 'oris07.R', *['tongue0%d' % i for i in range(5)])
w_li = peso_mh('oris01', 'oris07.L', 'oris07.R')
w_ls = peso_mh('oris05', 'oris03.L', 'oris03.R')

# ---------------- mandíbula: giro que mejor sigue a los dientes de abajo al abrir la boca ----------------
op = expr('mouth-open')
# la mandíbula gira cerca de las orejas; a boca abierta del todo, giro + forma dan exactamente la boca abierta de MakeHuman
an = -.30
piv = np.array([E[1] - .040, -.012])
print('mandíbula', round(float(np.degrees(an)), 1), 'grados, centro', piv.round(3))
rot = lambda g: np.array([[1, 0, 0], [0, np.cos(g), -np.sin(g)], [0, np.sin(g), np.cos(g)]])
pc = np.array([0, piv[0], piv[1]])
Jm = (P - pc) @ rot(an).T + pc - P
resto_op = op - w_jaw[:, None] * Jm

# ---------------- puntos de referencia ----------------
ever = np.linalg.norm(expr('mouth-eversion'), axis=1)
labio = np.zeros(len(V0)); labio[cab] = ss(.25, .6, ever[cab] / ever[cab].max())
frente_v = cab[(P[cab, 2] < 0) ]
lv = frente_v[(labio[frente_v] > .5) & (np.abs(P[frente_v, 0]) < .006)]
boca_y = float((P[lv, 1].max() + P[lv, 1].min()) / 2) if len(lv) else float(E[1] - .065)
lab_i = frente_v[labio[frente_v] > .5]
boca_w = float(np.abs(P[lab_i, 0]).max()) if len(lab_i) else .025
nz = frente_v[(np.abs(P[frente_v, 0]) < .006) & (P[frente_v, 1] > boca_y + .012) & (P[frente_v, 1] < E[1])]
nariz = P[nz[np.argmin(P[nz, 2])]].copy()
print('boca y', round(boca_y, 4), 'medio ancho', round(boca_w, 4), 'nariz', nariz.round(4))

# la línea donde se juntan los labios sale de los pesos de la boca (la forma de "eversión" solo marca el labio de abajo)
med = cab[(np.abs(P[cab, 0]) < .001) & (np.abs(P[cab, 1] - boca_y) < .016) & (P[cab, 2] < nariz[2] + .025)]
abajo_s = P[med[w_ls[med] > .9], 1].min(); arriba_i = P[med[w_li[med] > .7], 1].max(); boca_y = float((abajo_s + arriba_i) / 2)
labio_s = ss(boca_y + .0125, boca_y + .0085, P[:, 1]) * ss(boca_y - .0004, boca_y + .0006, P[:, 1]) * ss(.6, .95, w_ls) * ss(boca_w + .001, boca_w - .007, np.abs(P[:, 0]))
labio = np.maximum(labio, labio_s * en_cab)
print('juntura de labios', round(boca_y, 4), round(float(abajo_s), 4), round(float(arriba_i), 4))
# la base trae los labios apenas separados y por la rendija se veía la nieve: se juntan
def cierra(P):
    d = P[:, 1] - boca_y
    w = ss(boca_w + .006, boca_w - .004, np.abs(P[:, 0])) * G(np.abs(d), .0065) * (P[:, 2] < nariz[2] + .05) * en_cab
    P[:, 1] -= np.sign(d) * np.minimum(np.abs(d), .0011) * w
cierra(P)
def sup(x, y):   # punto de la piel por delante en (x, y)
    d = (P[frente_v, 0] - x) ** 2 + (P[frente_v, 1] - y) ** 2
    cand = frente_v[np.argsort(d)[:6]]
    return P[cand[np.argmin(P[cand, 2])]]

# ---------------- huesos ----------------
B, par = {}, {}
def hu(k, p, pa): B[k] = np.array(p, float); par[k] = pa
hu('cabeza', (0, 0, 0), None)
hu('mandibula', pc, 'cabeza')
p_ls = sup(0, boca_y + .006); p_li = sup(0, boca_y - .007)
hu('labioS', p_ls, 'cabeza'); hu('labioI', p_li, 'mandibula')
ce_y = E[1] + .0205
for s, sd in (('R', 1), ('L', -1)):
    hu('comisura' + s, sup(sd * boca_w, boca_y), 'cabeza')
    hu('ceja' + s, sup(sd * .045, ce_y), 'cabeza'); hu('entre' + s, sup(sd * .017, ce_y), 'cabeza')
    hu('parpado' + s, E * [sd, 1, 1], 'cabeza'); hu('ojera' + s, E * [sd, 1, 1], 'cabeza')
    hu('cachete' + s, sup(sd * .042, E[1] - .035), 'cabeza')

# ---------------- la cabeza de antes: de ella salen el casco, el pelo, el forro, el cuello y la textura de esas piezas ----------------
j, bn = glb.load(OLD)
def prim(mi):
    pr = j['meshes'][mi]['primitives'][0]; at = pr['attributes']
    d = {k: glb.acc(j, bn, v) for k, v in at.items()}
    d['T'] = glb.acc(j, bn, pr['indices']).reshape(-1, 3).astype(np.int64)
    return d
old, casco, ojo = prim(0), prim(1), prim(2)
ox = j['scenes'][0]['extras']
jn = [j['nodes'][i]['name'][2:] for i in j['skins'][0]['joints']]
node = {nd.get('name'): nd for nd in j['nodes']}
def mundo(k):   # posición del hueso viejo
    p = np.zeros(3); i = [n.get('name') for n in j['nodes']].index('c_' + k)
    while i is not None:
        p += np.array(j['nodes'][i].get('translation', [0, 0, 0])); i = next((a for a, nd in enumerate(j['nodes']) if i in nd.get('children', [])), None)
    return p
OU = old['TEXCOORD_0']
es_pelo = (OU[:, 0] >= .843) & (OU[:, 0] <= .99) & (OU[:, 1] >= .884)
es_cuello = (OU[:, 0] >= .919) & (OU[:, 0] <= .99) & (OU[:, 1] >= .763) & (OU[:, 1] < .875)
es_forro = (np.abs(OU[:, 0] - .875) < .002) & (np.abs(OU[:, 1] - .80) < .002)
es_forro &= (np.abs(old['POSITION'][:, 1] - ox['ojo'][1]) > .034) | (old['POSITION'][:, 2] > -.08)   # las pestañas viejas usan el mismo punto de textura
skin_old = (old['COLOR_0'][:, 0] > .9) & (old['COLOR_0'][:, 1] > .9) & ~es_pelo & ~es_cuello & ~es_forro
# transformación del casco: el cráneo viejo pasa a medir lo que el nuevo
so = old['POSITION'][skin_old & (old['POSITION'][:, 1] > ox['ojo'][1])]
sn = P[cab[P[cab, 1] > E[1]]]
co, cn = (so.max(0) + so.min(0)) / 2, (sn.max(0) + sn.min(0)) / 2
k = (sn.max(0) - sn.min(0)) / (so.max(0) - so.min(0))
ancho_n = float(np.ptp(P[cab[(P[cab, 1] > E[1] + .045) & (P[cab, 1] < E[1] + .07)], 0])); ancho_v = float(np.ptp(so[(so[:, 1] > ox['ojo'][1] + .045) & (so[:, 1] < ox['ojo'][1] + .07), 0]))
print('ancho de frente', round(ancho_n, 3), 'antes', round(ancho_v, 3))
kk = np.array([1.0, 1.0, 1.02]) * np.clip(ancho_n / ancho_v * 1.04, .7, 1.05)
cn[2] = (P[cab[P[cab, 1] > E[1] + .03], 2].max() + P[cab[P[cab, 1] > E[1] + .03], 2].min()) / 2; co[2] = -.008; cn[2] += .011
top_o, top_n = so[:, 1].max(), sn[:, 1].max()
def casco_t(Q):
    R = cn + (Q - co) * kk
    R[:, 1] = top_n + (Q[:, 1] - top_o) * kk[1] + .002
    return R
print('casco x', kk.round(3))

# ---------------- malla nueva ----------------
mapa = {}; Lp, Luv, Lc, Lv, Ltipo = [], [], [], [], []   # posición, uv, color, vértice de origen, tipo
def esquina(v, t, tipo):
    key = (v, t, tipo)
    i = mapa.get(key)
    if i is None:
        i = mapa[key] = len(Lp); Lp.append(P[v]); Luv.append(VT[t]); Lv.append(v); Ltipo.append(tipo)
    return i
T = []
for tipo, lst in ((0, caras), (1, dientesU), (2, dientesL), (3, lengua)):
    for fi in lst:
        c = [esquina(v, t, tipo) for v, t in zip(F[fi], FT[fi])]
        T.append((c[0], c[1], c[2])); T.append((c[0], c[2], c[3]))
Lp = np.array(Lp); Luv = np.array(Luv); Lv = np.array(Lv); Ltipo = np.array(Ltipo); T = np.array(T)
# girar 180° sobre Y no cambia el sentido de las caras
# uv de la piel a su rincón del atlas (v hacia abajo, como el glTF)
piel = Ltipo == 0
uvm = Luv[piel].copy(); uvm[:, 1] = 1 - uvm[:, 1]
mn, mx = uvm.min(0), uvm.max(0); esc = min(.69 / (mx - mn)[0], .74 / (mx - mn)[1])
UVN = np.zeros((len(Lp), 2)); UVN[piel] = (uvm - mn) * esc + .004
UVN[~piel] = (.775, .67)   # franja de dientes
UVN[Ltipo == 3] = (.74, .50)

# normales suaves por vértice de origen
def normales(pos, tri, ids):
    fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    acc = np.zeros((ids.max() + 1, 3))
    for c in range(3): np.add.at(acc, ids[tri[:, c]], fn)
    n = acc[ids]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
N = normales(Lp, T, Lv * 3 + Ltipo)

# cavidad (oscurece narinas, comisuras y pliegues): cuánto queda hundido cada punto respecto de sus vecinos
nv = len(V0); vec = [[] for _ in range(nv)]
for fi in caras:
    f = F[fi]
    for a_, b_ in zip(f, f[1:] + f[:1]): vec[a_].append(b_); vec[b_].append(a_)
pares = np.array([(i, q) for i in cab for q in set(vec[i])])
cnt = np.bincount(pares[:, 0], minlength=nv)
def suaviza(x, it):
    for _ in range(it):
        s = np.zeros_like(x); np.add.at(s, pares[:, 0], x[pares[:, 1]])
        x = np.where((cnt > 0)[:, None] if x.ndim > 1 else cnt > 0, s / np.maximum(cnt, 1)[:, None] if x.ndim > 1 else s / np.maximum(cnt, 1), x)
    return x
nvert = np.zeros((nv, 3)); nvert[Lv[piel]] = N[piel]
hund = ((suaviza(P, 2) - P) * nvert).sum(1) / .0011 * .5 + ((suaviza(P, 12) - P) * nvert).sum(1) / .006 * .6
cav = np.zeros(nv); cav[cab] = np.clip(hund[cab], 0, 1); cav = suaviza(cav, 1)

# ---------------- huesos: pesos ----------------
nom = list(B)
W = {k: np.zeros(len(Lp)) for k in nom}
jw = w_jaw[Lv] * piel
li = np.minimum(w_li[Lv] * piel, jw); W['labioI'] = li * .8; W['mandibula'] = jw - li * .8
W['mandibula'][Ltipo >= 2] = 1
lib = np.clip(1 - W['labioI'] - W['mandibula'], 0, 1) * piel
ls = np.clip(w_ls[Lv], 0, 1) * lib; W['labioS'] = ls * .85; lib = lib - ls * .85
def reparte(k, centro, r, tope):
    global lib
    d = np.linalg.norm(Lp - centro, axis=1); w = lib * G(d, r) * tope; W[k] += w; lib = lib - w
for s, sd in (('R', 1), ('L', -1)):
    reparte('comisura' + s, B['comisura' + s], .0085, .85)
    reparte('ceja' + s, B['ceja' + s], .014, .8); reparte('entre' + s, B['entre' + s], .010, .75)
    reparte('cachete' + s, B['cachete' + s], .020, .7)
W['cabeza'] = np.clip(1 - sum(W[k] for k in nom if k != 'cabeza'), 0, 1)

# ---------------- gestos ----------------
def solo(d, lado=None):
    if lado is None: return d
    return d * ss(-.004, .006, lado * P[:, 0])[:, None]
par2 = lambda n: expr('eye-left-' + n) + expr('eye-right-' + n)
ceja2 = lambda n: expr('eyebrows-left-' + n) + expr('eyebrows-right-' + n)
morfos_v = {
    'op': resto_op,
    'sm': expr('mouth-corner-puller', .85),
    'sad': expr('mouth-depression', .7),
    'pk': expr('mouth-pursing', .55) + expr('mouth-protusion', .45),
    'gr': expr('mouth-retraction', .55) + expr('mouth-part-later', .35),
    'sk': solo(expr('mouth-corner-puller', .8), 1),
    'bd': ceja2('down') * .9,
    'bw': ceja2('inner-up') * .9,
    'blR': expr('eye-right-closure'), 'blL': expr('eye-left-closure'),   # 'R' del juego es x+, el derecho de MakeHuman
    'sq': par2('slit') * .8,
    'wi': par2('opened-up') * .8,
    'to': expr('mouth-parling', .5),
}
# el ojo derecho de MakeHuman queda en x+ después de girar: se comprueba y si no, se cruzan
if (np.abs(morfos_v['blR']).sum(1) * (P[:, 0] < 0)).sum() > (np.abs(morfos_v['blR']).sum(1) * (P[:, 0] > 0)).sum():
    morfos_v['blR'], morfos_v['blL'] = morfos_v['blL'], morfos_v['blR']
MF = {k_: (v_ * agr[:, None])[Lv] * piel[:, None] for k_, v_ in morfos_v.items()}
# boca abierta: basta el giro de la mandíbula (lo que sobraba de "mouth-open" rasgaba las comisuras)
MF['op'] = MF['op'] * 0
MF['pk'][Ltipo == 1] = (0, .003, .010); MF['pk'][Ltipo == 2] = (0, -.0045, .012)
for k_ in ('blR', 'blL'): MF[k_] = MF[k_] * 1.12   # cierre completo
# el párpado cerrado nunca se mete en el ojo
for k_, sd in (('blR', 1), ('blL', -1)):
    e = E * [sd, 1, 1]
    for f_ in (.5, 1.0):
        q = Lp + MF[k_] * f_; v_ = q - e; l = np.linalg.norm(v_, axis=1)
        m = piel & (np.linalg.norm(MF[k_], axis=1) > .0006) & (l < RO * 1.07) & (v_[:, 2] < 0)
        MF[k_][m] += v_[m] * ((RO * 1.07 / np.maximum(l[m], 1e-6)) - 1)[:, None] / f_
ceja_dy = float(np.percentile(np.abs(ceja2('up')[cab, 1])[np.abs(ceja2('up')[cab, 1]) > 1e-5], 92))

# ---------------- textura ----------------
def img(i):
    bv = j['bufferViews'][j['images'][i]['bufferView']]
    return np.asarray(Image.open(io.BytesIO(bn[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB').resize((2048, 2048), Image.LANCZOS)).astype(float)
col = img(0)
SZ = 2048
ou = np.clip((old['TEXCOORD_0'][skin_old] * SZ).astype(int), 0, SZ - 1)
base_c = np.median(col[ou[:, 1], ou[:, 0]] * np.clip(old['COLOR_0'][skin_old][:, :3], 0, 1), axis=0)
base_c = base_c * .3 + np.array([207, 160, 134.]) * .7
print('tono de piel', base_c.round())

# rasteriza la piel en el atlas: posición 3D, cavidad y labio en cada texel
pos = np.zeros((SZ, SZ, 3)); extra = np.zeros((SZ, SZ, 2)); hay = np.zeros((SZ, SZ), bool)
att = np.c_[Lp, cav[Lv], labio[Lv]]
uvp = UVN * SZ
for tri in T[piel[T[:, 0]]]:
    a_, b_, c_ = uvp[tri]
    x0, y0 = np.floor(np.minimum(np.minimum(a_, b_), c_)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a_, b_), c_)).astype(int)
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
    d = (b_[1] - c_[1]) * (a_[0] - c_[0]) + (c_[0] - b_[0]) * (a_[1] - c_[1])
    if abs(d) < 1e-9: continue
    l1 = ((b_[1] - c_[1]) * (xs - c_[0]) + (c_[0] - b_[0]) * (ys - c_[1])) / d
    l2 = ((c_[1] - a_[1]) * (xs - c_[0]) + (a_[0] - c_[0]) * (ys - c_[1])) / d
    l3 = 1 - l1 - l2
    m = (l1 >= -.02) & (l2 >= -.02) & (l3 >= -.02)
    if not m.any(): continue
    xi, yi = xs[m].astype(int), ys[m].astype(int)
    val = l1[m][:, None] * att[tri[0]] + l2[m][:, None] * att[tri[1]] + l3[m][:, None] * att[tri[2]]
    pos[yi, xi] = val[:, :3]; extra[yi, xi] = val[:, 3:]; hay[yi, xi] = True
Q = pos[hay]; CAV = extra[hay][:, 0]; LAB = extra[hay][:, 1]
print('texeles', len(Q))

def ruido(q, escala, semilla):
    g = q * escala + semilla * 17.3
    i = np.floor(g).astype(np.int64); f = g - i; f = f * f * (3 - 2 * f)
    def h(dx, dy, dz):
        n = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff
    mix = lambda a_, b_, t_: a_ + (b_ - a_) * t_
    return mix(mix(mix(h(0, 0, 0), h(1, 0, 0), f[:, 0]), mix(h(0, 1, 0), h(1, 1, 0), f[:, 0]), f[:, 1]),
               mix(mix(h(0, 0, 1), h(1, 0, 1), f[:, 0]), mix(h(0, 1, 1), h(1, 1, 1), f[:, 0]), f[:, 1]), f[:, 2])

C = np.tile(base_c, (len(Q), 1))
def tinte(mask, color, k):
    global C
    m = np.clip(mask * k, 0, 1)[:, None]; C = C * (1 - m) + np.array(color, float) * m
def cerca(p, r, sx=1.0): return G(np.linalg.norm((Q - p) * [sx, 1, .7], axis=1), r)
# zonas de una cara viva: frente más amarilla, centro rojizo, contorno de ojos algo más frío
tinte(ss(E[1] + .02, E[1] + .045, Q[:, 1]), base_c * [1.0, 1.0, .90], .55)
for sd in (1, -1):
    tinte(cerca([sd * .040, E[1] - .030, B['cacheteR'][2]], .021), [196, 122, 104], .10)
    tinte(cerca(E * [sd, 1, 1] + [0, -.016, -.004], .012, .6), [164, 112, 112], .30)
    tinte(cerca(E * [sd, 1, 1] + [0, .008, -.010], .010, .6), [176, 120, 108], .28)
    tinte(ss(.070, .082, sd * Q[:, 0]), [200, 116, 102], .22)   # orejas
tinte(cerca(nariz, .014), [192, 112, 98], .14)
tinte(cerca(np.array([0, .016, sup(0, .016)[2]]), .016), [196, 128, 108], .25)
# variación de la piel a varias escalas, pecas y puntitos
n1, n2, n3, n4 = ruido(Q, 70, 1), ruido(Q, 190, 2), ruido(Q, 520, 3), ruido(Q, 1300, 4)
C *= 1 + ((n1 - .5) * .045)[:, None] * np.array([.6, 1.0, 1.1]) + ((n2 - .5) * .04)[:, None] + ((n3 - .5) * .028)[:, None] + ((n4 - .5) * .018)[:, None]
C[:, 0] *= 1 + (ruido(Q, 120, 8) - .5) * .06
pec = ss(.74, .86, ruido(Q, 620, 5)) * (cerca(nariz + [0, .012, .012], .034, .6) + .12)
tinte(pec, [150, 96, 70], .42)
n5 = ruido(Q, 300, 11); n6 = ruido(Q, 950, 12)
tinte(ss(.62, .82, ruido(Q, 150, 13)), [204, 118, 102], .20)     # rosados desparejos
tinte(ss(.64, .84, ruido(Q, 210, 14)), [188, 140, 96], .18)      # tostados de sol
tinte(ss(.79, .90, n5) * (cerca(nariz + [0, .006, .016], .046, .45) + .10), [152, 100, 74], .22)   # pecas apenas sobre nariz y pómulos
C *= 1 - (.13 * ss(.70, .92, n6))[:, None] * np.array([.7, 1.0, 1.0])   # poros
# labios
lab = ss(.25, .75, LAB)
tinte(lab, [182, 108, 102], .72)
C *= 1 - (lab * .16 * ss(.35, .8, ruido(Q * [6, 1, 1], 260, 6)))[:, None]
tinte(G(np.abs(Q[:, 1] - boca_y), .0016) * ss(boca_w + .002, boca_w - .004, np.abs(Q[:, 0])) * (Q[:, 2] < nariz[2] + .05), [92, 42, 44], .55)
# sombra suave en los huecos
C *= (1 - .34 * np.clip(CAV, 0, 1))[:, None] * np.array([1, 1, 1]) + (.10 * np.clip(CAV, 0, 1))[:, None] * np.array([.9, .2, .1])

# cejas: pelo por pelo, peinado hacia afuera
def pelos(mask_pts, segs, grosor, color, k):
    global C
    idx = np.where(mask_pts)[0]
    d = np.full(len(idx), 9.0)
    for a_, b_ in segs:
        ab = b_ - a_; L = max(ab @ ab, 1e-12)
        cer = np.where(np.abs(Q[idx, 0] - a_[0]) < .009)[0]
        if not len(cer): continue
        ap = Q[idx[cer]] - a_; t_ = np.clip(ap @ ab / L, 0, 1)
        d[cer] = np.minimum(d[cer], np.linalg.norm(ap - t_[:, None] * ab, axis=1) * (1 + .8 * t_))
    m = ss(grosor, grosor * .25, d) * k
    C[idx] = C[idx] * (1 - m[:, None]) + np.array(color, float) * m[:, None]
ceja_col = [78, 48, 32]
for sd in (1, -1):
    segs = []
    for i in range(330):
        u = rng.random(); x = .0085 + u * .046
        arco = ce_y - .0004 + .0030 * np.sin(np.pi * min(1, u * .82)) - .002 * max(0, u - .75) * 4 - .0016 * max(0, 1 - u / .45)
        alto = .0036 * (1 - .55 * u)
        y = arco + rng.normal(0, alto * .5)
        a_ = sup(sd * x, y)
        ang_ = .55 - .55 * min(1, u / .3) - .35 * max(0, u - .55) / .45 + rng.normal(0, .18)
        largo = .0045 + rng.random() * .0028
        b_ = sup(sd * (x + np.cos(ang_) * largo), y + np.sin(ang_) * largo)
        segs.append((a_, b_))
    zona = (np.abs(Q[:, 1] - ce_y) < .012) & (sd * Q[:, 0] > .002) & (sd * Q[:, 0] < .066) & (Q[:, 2] < E[2] + .008)
    tinte((zona * G(np.abs(Q[:, 1] - ce_y - .0012 + .0030 * ss(.026, .008, sd * Q[:, 0])), .0040) * ss(.006, .016, sd * Q[:, 0]) * ss(.058, .042, sd * Q[:, 0])), ceja_col, .55)
    pelos(zona, segs, .00062, ceja_col, .92)
# margen de los párpados: línea donde nacen las pestañas
for sd in (1, -1):
    e = E * [sd, 1, 1]; dl_ = np.linalg.norm(Q - e, axis=1)
    bordeoj = ss(RO * 1.20, RO * 1.07, dl_) * (Q[:, 2] < e[2] - RO * .35)
    tinte(bordeoj * ss(-.002, .003, Q[:, 1] - e[1]), [66, 36, 30], .62)
    tinte(bordeoj * ss(.002, -.003, Q[:, 1] - e[1]), [150, 82, 78], .45)

pelo_col = np.array([64, 45, 33.])
def linea_pelo(x, z):   # altura donde empieza el pelo: más alta en la frente, baja por las sienes y la nuca
    frente_ = E[1] + .060 - .010 * ss(.030, .062, np.abs(x))
    lado = E[1] + .060 - .085 * ss(.055, .085, np.abs(x)) * ss(-.055, -.02, z)
    atras = E[1] - .078
    return np.where(z > .02, np.minimum(lado, atras + .06 * (1 - ss(.02, .07, z))), np.minimum(frente_, lado))
hp = Q[:, 1] - linea_pelo(Q[:, 0], Q[:, 2]) + (ruido(Q, 260, 9) - .5) * .013 + (ruido(Q * [4.0, .5, 2.0], 380, 15) - .5) * .014
oreja = (np.abs(Q[:, 0]) > .074) & (Q[:, 1] < E[1] + .025) & (Q[:, 1] > E[1] - .055) & (Q[:, 2] > -.045)
m_pelo = ss(-.012, .012, hp) * ~oreja
patilla = ss(.066, .074, np.abs(Q[:, 0])) * ss(-.066, -.052, Q[:, 2]) * ss(-.032, -.044, Q[:, 2]) * ss(-.012, .012, Q[:, 1] - E[1] + (ruido(Q, 300, 16) - .5) * .016) * ss(E[1] + .07, E[1] + .045, Q[:, 1])
m_pelo = np.maximum(m_pelo, patilla * .85)
hebra = ruido(Q * [3.0, .55, 1.0], 420, 10)
C = C * (1 - m_pelo[:, None] * .96) + (pelo_col * (.55 + .9 * hebra)[:, None]) * (m_pelo[:, None] * .96)
C = np.clip(C, 0, 255)
region = np.zeros((SZ, SZ, 3)); region[hay] = C
def dilata(c, a_, it):
    a_ = a_.astype(float); c = c * a_[..., None]
    for _ in range(it):
        sa = np.zeros_like(a_); sc = np.zeros_like(c)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ra = np.roll(a_, (dx, dy), (0, 1)); sa += ra; sc += np.roll(c, (dx, dy), (0, 1)) * ra[..., None]
        m = (a_ == 0) & (sa > 0); c[m] = sc[m] / sa[m][:, None]; a_[m] = 1
    return c, a_ > 0
X1, Y1 = int(.70 * SZ), int(.75 * SZ)
region, lleno = dilata(region[:Y1, :X1], hay[:Y1, :X1], 14)
region[~lleno] = base_c
col[:Y1, :X1] = region
# rincones para dientes (y 0.60–0.74) y pestañas
def rect(x0, x1, y0, y1): return (slice(int(y0 * SZ), int(y1 * SZ)), slice(int(x0 * SZ), int(x1 * SZ)))
col[rect(.72, .83, .60, .74)] = (192, 180, 164)
col[rect(.72, .76, .48, .52)] = (170, 96, 96)
col[rect(.72, .76, .54, .58)] = (60, 38, 28)
col[rect(.78, .82, .54, .58)] = (116, 90, 72)

nor = img(1) if len(j.get('images', [])) > 1 else None
rug = img(2) if len(j.get('images', [])) > 2 else None
if nor is not None:
    nor[:Y1, :X1] = (128, 128, 255); nor[rect(.72, .83, .54, .74)] = (128, 128, 255); nor[rect(.72, .76, .48, .52)] = (128, 128, 255)
    # poros y pliegues finos en relieve: la luz rasante de la nieve los marca
    H = np.zeros((SZ, SZ)); H[hay] = ruido(Q, 430, 21) * .6 + ruido(Q, 900, 22) * .4 - 1.1 * ss(.70, .92, n6) + 1.2 * lab * ruido(Q * [6, 1, 1], 260, 6)
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5
    dentro = hay & np.roll(hay, 1, 0) & np.roll(hay, -1, 0) & np.roll(hay, 1, 1) & np.roll(hay, -1, 1)
    nv3 = np.stack([-gx * 1.3, gy * 1.3, np.ones_like(gx)], 2); nv3 /= np.linalg.norm(nv3, axis=2)[..., None]
    px = np.clip(nv3 * 127 + 128, 0, 255); nor[dentro] = px[dentro]
if rug is not None:
    rr = np.full((SZ, SZ), np.nan); v_ = np.full(len(Q), 158.0); v_ -= 8 * lab + 12 * cerca(nariz, .016); v_ += (n3 - .5) * 40
    rr[hay] = v_; rr = np.where(np.isnan(rr), 158, rr)
    rug[:Y1, :X1] = 0; rug[:Y1, :X1, 1] = rr[:Y1, :X1]; rug[rect(.72, .83, .60, .74)] = (0, 200, 0)

# ---------------- piezas que se suman: pestañas y lo que se salva de la cabeza vieja ----------------
Cn = np.ones((len(Lp), 3)); Cn[Ltipo > 0] = (.68, .64, .60); Cn[Ltipo == 3] = (.66, .40, .40)
# la cara de adentro de los labios va oscura: si no, la luz que sube de la nieve la dejaba como una raya blanca
zona_b = np.where((Ltipo == 0) & (np.abs(Lp[:, 1] - boca_y) < .0042) & (np.abs(Lp[:, 0]) < boca_w + .006) & (Lp[:, 2] < nariz[2] + .07))[0]
for i_ in zona_b:
    zf = Lp[zona_b][np.abs(Lp[zona_b, 0] - Lp[i_, 0]) < .0028, 2].min()
    hondo = ss(.0012, .0040, Lp[i_, 2] - zf)
    Cn[i_] = 1 - hondo * np.array([.62, .76, .76])
# y más adentro, todo el saco de la boca
saco = np.where((Ltipo == 0) & (np.abs(Lp[:, 1] - boca_y) < .016) & (np.abs(Lp[:, 0]) < boca_w + .006) & (Lp[:, 2] < nariz[2] + .09))[0]
for i_ in saco:
    zf = Lp[saco][np.abs(Lp[saco, 0] - Lp[i_, 0]) < .0028, 2].min()
    hondo = ss(.0095, .0125, Lp[i_, 2] - zf)
    Cn[i_] = np.minimum(Cn[i_], 1 - hondo * np.array([.66, .80, .80]))
Lp = Lp + np.where(Ltipo > 0, .0062, 0)[:, None] * np.array([0, 0, 1.0])
Lp[Ltipo == 2, 0] *= .86
# al hablar la boca se veía vacía: los dientes de arriba asoman un poco bajo el labio, los de abajo suben apenas y la lengua queda detrás
Lp[Ltipo == 1] += [0, -.0042, -.0012]; Lp[Ltipo == 2] += [0, .0015, -.0012]
if (Ltipo == 3).any():
    zt = Lp[Ltipo == 3, 2].min(); Lp[Ltipo == 3] += [0, .0010, max(0.0, float(Lp[Ltipo == 2, 2].min()) + .006 - zt)]
# las muelas quedan en la sombra: solo se ven claros los dientes de adelante
for t_ in (1, 2):
    m_ = Ltipo == t_
    if m_.any(): Cn[m_] *= (1 - .72 * ss(.006, .016, Lp[m_, 2] - Lp[m_, 2].min()))[:, None]
P_, N_, UV_, C_, T_ = [Lp], [N], [UVN], [Cn], [T]
M_ = {k_: [MF[k_]] for k_ in MF}
W_ = {k_: [W[k_]] for k_ in nom}
total = len(Lp)
def agrega(pp, nn, uu, cc, tt, pesos, morf=None):
    global total
    P_.append(pp); N_.append(nn); UV_.append(uu); C_.append(cc); T_.append(tt + total)
    for k_ in MF: M_[k_].append(morf[k_] if morf is not None else np.zeros((len(pp), 3)))
    for k_ in nom: W_[k_].append(pesos.get(k_, np.zeros(len(pp))))
    total += len(pp)

# pestañas: pelos curvos que salen del borde de cada párpado (las tiras guía de MakeHuman marcan el borde)
for sd in (1, -1):
    for tira, largo, sube in (('eyelashes-2', 1.0, .55), ('eyelashes-1', .5, -.35)):
        g_ = next(n_ for n_ in names if n_.endswith(tira) and (a_juego(V[verts_de(n_)]).mean(0)[0] * sd) > 0)
        vs = verts_de(g_); pts = P[vs]; e = E * [sd, 1, 1]
        d_ = np.linalg.norm(pts - e, axis=1)
        bins = np.linspace(pts[:, 0].min(), pts[:, 0].max(), 15)
        raiz = []
        for x0, x1 in zip(bins[:-1], bins[1:]):
            m = (pts[:, 0] >= x0 - 1e-6) & (pts[:, 0] <= x1 + 1e-6)
            if m.any(): raiz.append(np.where(m)[0][np.argmin(d_[m])])
        skin_i = np.where(piel)[0]
        pp, tt, cc, origen = [], [], [], []
        for a_, b_ in zip(raiz[:-1], raiz[1:]):
            for f_ in (0, .34, .67):
                r = pts[a_] * (1 - f_) + pts[b_] * f_
                q = skin_i[np.argmin(((Lp[skin_i] - r) ** 2).sum(1))]; r = Lp[q] * .7 + r * .3
                fuera = (r - e) / np.linalg.norm(r - e)
                L = largo * (.0048 + .0016 * rng.random())
                punta = r + fuera * L * .75 + np.array([sd * (abs(r[0]) - abs(e[0])) * .18, sube * L * .7, 0])
                lado = np.cross(fuera, [0, 1, 0]); lado /= np.linalg.norm(lado); gr = .00030 * (largo * .6 + .4)
                med = r + fuera * L * .5 + np.array([0, sube * L * .15, 0])
                n0 = len(pp)
                pp += [r - lado * gr, r + lado * gr, med - lado * gr * .6, med + lado * gr * .6, punta]
                origen += [q] * 5
                for x_, y_, z_ in ((0, 1, 2), (1, 3, 2), (2, 3, 4)): tt += [(n0 + x_, n0 + y_, n0 + z_), (n0 + x_, n0 + z_, n0 + y_)]
        origen = np.array(origen)
        agrega(np.array(pp), np.tile([0, .5, -.86], (len(pp), 1)), np.tile([.74, .56], (len(pp), 1)), np.full((len(pp), 3), .55), np.array(tt),
               {k_: W[k_][origen] for k_ in nom}, {k_: MF[k_][origen] for k_ in MF})

# mechones: hebras finas que nacen en el cuero cabelludo y caen hacia la frente y las sienes
def linea_p(p):
    x, z = p[0], p[2]
    frente_ = E[1] + .060 - .010 * ss(.030, .062, abs(x)); lado = E[1] + .060 - .085 * ss(.055, .085, abs(x)) * ss(-.055, -.02, z)
    return min(frente_, lado) if z <= .02 else min(lado, E[1] + .06 * (1 - ss(.02, .07, z)) - .06 * ss(.02, .07, z))
cuero = [i for i in np.where(piel)[0] if Lp[i][1] > linea_p(Lp[i]) - .001 and not (abs(Lp[i][0]) > .072 and Lp[i][1] < E[1] + .03 and Lp[i][2] > -.045)]
tri_c = np.array([t for t in T if piel[t[0]] and all(Lp[v][1] > linea_p(Lp[v]) - .004 for v in t) and not any(abs(Lp[v][0]) > .072 and Lp[v][1] < E[1] + .03 and Lp[v][2] > -.045 for v in t)])
area = np.linalg.norm(np.cross(Lp[tri_c[:, 1]] - Lp[tri_c[:, 0]], Lp[tri_c[:, 2]] - Lp[tri_c[:, 0]]), axis=1)
NH = 4200 if TS >= 2048 else 1500
pick = rng.choice(len(tri_c), NH, p=area / area.sum())
pp, nn, tt, cc, ww = [], [], [], [], []
for ti in pick:
    a_, b_, c_ = tri_c[ti]; r1, r2 = np.sqrt(rng.random()), rng.random(); w_ = (1 - r1, r1 * (1 - r2), r1 * r2)
    r = Lp[a_] * w_[0] + Lp[b_] * w_[1] + Lp[c_] * w_[2]; nrm = N[a_] * w_[0] + N[b_] * w_[1] + N[c_] * w_[2]; nrm /= np.linalg.norm(nrm)
    cae = np.array([.55 * np.sign(r[0] + .012) * .6 + rng.normal(0, .25), -.55, -.75 if r[2] < .0 else .45])
    cae -= nrm * (cae @ nrm); cae /= max(np.linalg.norm(cae), 1e-6)
    L = (.011 + .010 * rng.random()) * (1.35 if NH < 2000 else 1.0)
    med = r + cae * L * .55 + nrm * .0038; punta = r + cae * L + nrm * (.0030 + .002 * rng.random())
    lado = np.cross(cae, nrm); lado /= max(np.linalg.norm(lado), 1e-6); gr = .00085 if NH >= 2000 else .0013
    n0 = len(pp)
    pp += [r - lado * gr, r + lado * gr, med - lado * gr * .75, med + lado * gr * .75, punta]
    nn += [nrm] * 5
    tono = .85 + .55 * rng.random()
    cc += [np.clip(np.array([.60, .55, .50]) * tono * k_, 0, .68) for k_ in (.55, .55, .9, .9, 1.1)]
    for x_, y_, z_ in ((0, 1, 2), (1, 3, 2), (2, 3, 4)): tt += [(n0 + x_, n0 + y_, n0 + z_), (n0 + x_, n0 + z_, n0 + y_)]
agrega(np.array(pp), np.array(nn), np.tile([.80, .56], (len(pp), 1)), np.array(cc), np.array(tt), {'cabeza': np.ones(len(pp))})

# fondo oscuro de la boca: sin él, por entre los labios se veía la nieve de atrás
xs_ = np.linspace(-(boca_w + .011), boca_w + .011, 7); ys_ = np.array([boca_y - .012, boca_y, boca_y + .012])
zb = float(sup(0, boca_y)[2]) + .040
bp = np.array([[x, y, zb + 6.0 * x * x] for y in ys_ for x in xs_])
bt = []
for r in range(2):
    for c_ in range(6):
        a_, b_, c2, d_ = r * 7 + c_, r * 7 + c_ + 1, (r + 1) * 7 + c_ + 1, (r + 1) * 7 + c_
        bt += [(a_, b_, c2), (a_, c2, d_), (a_, c2, b_), (a_, d_, c2)]
low = np.r_[np.full(7, .55), np.full(7, .3), np.zeros(7)]   # el fondo sigue a la mandíbula a medias
agrega(bp, np.tile([0, 0, -1.0], (21, 1)), np.tile([.775, .67], (21, 1)), np.tile([.16, .07, .07], (21, 1)), np.array(bt), {'mandibula': low, 'cabeza': 1 - low})

# mechones de la nuca: asoman bajo el forro del casco, como los de antes
atras_i = np.where(piel & (Lp[:, 2] > .012) & (Lp[:, 1] > E[1] - .092) & (Lp[:, 1] < E[1] - .040) & (N[:, 2] > .35))[0]
pp, nn, tt, cc, origen = [], [], [], [], []
if len(atras_i):
    for _ in range(1900 if TS >= 2048 else 700):
        q = rng.choice(atras_i); r = Lp[q] + rng.normal(0, .0022, 3) * [1, 1, 0]; nr = N[q]
        cae = np.array([rng.normal(0, .16), -1.0, rng.normal(.05, .08)]); cae -= nr * (cae @ nr); cae /= np.linalg.norm(cae)
        L = .012 + .016 * rng.random(); med_ = r + cae * L * .55 + nr * .0042; punta = r + cae * L + nr * (.0032 + .002 * rng.random())
        lado = np.cross(cae, nr); lado /= max(np.linalg.norm(lado), 1e-6); gr = .0016 if TS >= 2048 else .0026
        n0 = len(pp); pp += [r + nr * .0012 - lado * gr, r + nr * .0012 + lado * gr, med_ - lado * gr * .7, med_ + lado * gr * .7, punta]
        nn += [nr] * 5; origen += [q] * 5; tono = 1.0 + .45 * rng.random()
        cc += [np.clip(np.array([.62, .55, .48]) * tono * k_, 0, .68) for k_ in (.7, .7, 1.0, 1.0, 1.2)]
        for x_, y_, z_ in ((0, 1, 2), (1, 3, 2), (2, 3, 4)): tt += [(n0 + x_, n0 + y_, n0 + z_), (n0 + x_, n0 + z_, n0 + y_)]
    origen = np.array(origen)
    agrega(np.array(pp), np.array(nn), np.tile([.80, .56], (len(pp), 1)), np.array(cc), np.array(tt), {k_: W[k_][origen] for k_ in nom})
print('nuca', len(atras_i))

# correa del casco: de cada orejera, pegada a la mandíbula, hasta bajo el mentón; se mueve con la piel que toca
piel_i = np.where(piel)[0]
menton_i = piel_i[(np.abs(Lp[piel_i, 0]) < .004) & (Lp[piel_i, 2] < nariz[2] + .05) & (Lp[piel_i, 1] < boca_y - .022)]
ch = Lp[menton_i[np.argmin(Lp[menton_i, 1])]]
tp = T[piel[T[:, 0]]]; ra = Lp[tp[:, 0]]; re1 = Lp[tp[:, 1]] - ra; re2 = Lp[tp[:, 2]] - ra
def afuera(o, r):   # el punto más externo de la piel en la dirección de r, mirado desde o
    d = r - o; d = d / np.linalg.norm(d); pv = np.cross(d, re2); det = (pv * re1).sum(1); det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    tv = o - ra; u = (pv * tv).sum(1) / det; qv = np.cross(tv, re1); v = (qv @ d) / det; t = (re2 * qv).sum(1) / det
    t = t[(u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (t > 0)]
    return o + d * (t.max() + .0036) if len(t) else r
pp, cc, tt, origen = [], [], [], []
for sd in (1, -1):
    ctrl = np.array([[sd * .082, E[1] - .040, -.022], [sd * .064, ch[1] + .028, ch[2] + .048], [sd * .032, ch[1] + .004, ch[2] + .020], [0, ch[1] - .002, ch[2] + .012]])
    cen = np.array([0, E[1] - .030, -.012])
    pts = []
    for t_ in np.linspace(0, 1, 30):
        u = 1 - t_
        r = u ** 3 * ctrl[0] + 3 * u * u * t_ * ctrl[1] + 3 * u * t_ * t_ * ctrl[2] + t_ ** 3 * ctrl[3]
        if t_ > .08: r = afuera(cen, r)
        q = piel_i[np.argmin(((Lp[piel_i] - r) ** 2).sum(1))]
        pts.append((r, N[q], q))
    n0 = len(pp)
    for i_, (r, n_, q) in enumerate(pts):
        d_ = pts[min(i_ + 1, len(pts) - 1)][0] - pts[max(i_ - 1, 0)][0]
        lado = np.cross(d_, n_); lado /= max(np.linalg.norm(lado), 1e-9)
        pp += [r - lado * .0030, r + lado * .0030]; origen += [q, q]
    for i_ in range(len(pts) - 1):
        a_, b_, c2, d_ = n0 + 2 * i_, n0 + 2 * i_ + 1, n0 + 2 * i_ + 3, n0 + 2 * i_ + 2
        tt += [(a_, b_, c2), (a_, c2, d_), (a_, c2, b_), (a_, d_, c2)]
origen = np.array(origen)
agrega(np.array(pp), N[origen], np.tile([.74, .56], (len(pp), 1)), np.full((len(pp), 3), .16), np.array(tt),
       {k_: W[k_][origen] for k_ in nom}, {k_: MF[k_][origen] for k_ in MF})

# pelo, forro y cuello de la cabeza vieja
sel = es_forro | es_cuello
re_ = np.full(len(sel), -1); re_[sel] = np.arange(sel.sum())
tt = old['T'][sel[old['T']].all(1)]; tt = re_[tt]
op_ = old['POSITION'][sel].copy()
es_c = es_cuello[sel]
nuevo_p = casco_t(op_)
nuevo_p[es_forro[sel]] += [0, 0, .010]
cuello_c = np.array([0, 0, -.012])
nuevo_p[es_c] = (op_[es_c] - cuello_c) * [.86, 1.0, .86] + cuello_c + [0, -.012, 0]
oj_i = old['JOINTS_0'][sel].astype(int); ow = old['WEIGHTS_0'][sel]
pesos = {k_: np.zeros(len(nuevo_p)) for k_ in nom}
for c_ in range(4):
    for a_, nm in enumerate(jn):
        m = (oj_i[:, c_] == a_) & (ow[:, c_] > 0)
        if not m.any(): continue
        pesos[nm if nm in ('fleco', 'nuca') else 'cabeza'] = pesos.get(nm if nm in ('fleco', 'nuca') else 'cabeza', np.zeros(len(nuevo_p)))
        pesos[nm if nm in ('fleco', 'nuca') else 'cabeza'][m] += ow[m, c_]
for k_ in ('fleco', 'nuca'):
    hu(k_, casco_t(mundo(k_)[None])[0], 'cabeza')
    if k_ not in nom: nom.append(k_); W_[k_] = [np.zeros(len(x)) for x in P_]; W[k_] = np.zeros(len(Lp))
agrega(nuevo_p, old['NORMAL'][sel][:, :3], old['TEXCOORD_0'][sel], old['COLOR_0'][sel][:, :3], tt, pesos)

P2 = np.concatenate(P_); N2 = np.concatenate(N_); U2 = np.concatenate(UV_); C2 = np.concatenate(C_); T2 = np.concatenate(T_)
# el pelo y el cráneo quedan siempre por dentro del casco (un casco aplasta el pelo): se lanza un rayo desde el centro de la cabeza
def mete(puntos, casco_p, tri, holgura):
    o = np.array([0, E[1] + .025, cn[2]]); sel_ = np.where(puntos[:, 1] > E[1] - .01)[0]
    a_ = casco_p[tri[:, 0]]; e1 = casco_p[tri[:, 1]] - a_; e2 = casco_p[tri[:, 2]] - a_; tv = o - a_; qv = np.cross(tv, e1); tt_ = (e2 * qv).sum(1)
    n_ = 0
    for i0 in range(0, len(sel_), 2000):
        ix = sel_[i0:i0 + 2000]; d = puntos[ix] - o; L = np.linalg.norm(d, axis=1); d = d / L[:, None]
        pv = np.cross(d[:, None, :], e2[None, :, :]); det = (pv * e1).sum(2); det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        u = (pv * tv).sum(2) / det; v = (d @ qv.T) / det; t = tt_ / det
        t = np.where((u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (t > .03), t, np.inf).min(1)
        m = np.isfinite(t) & (L > t - holgura)
        puntos[ix[m]] = o + d[m] * np.maximum(t[m] - holgura, .02)[:, None] - d[m] * np.minimum((L - t + holgura)[m], .02)[:, None] * .08
        n_ += int(m.sum())
    return n_
casco_nuevo = casco_t(casco['POSITION'][:, :3])
nuevos = len(P2) - len(nuevo_p)   # cabeza, pestañas y mechones (lo viejo va al final)
parte = P2[:nuevos]; print('metidos bajo el casco', mete(parte, casco_nuevo, casco['T'], .007)); P2[:nuevos] = parte
M2 = {k_: np.concatenate(M_[k_]) for k_ in MF}
A = np.stack([np.concatenate(W_[k_]) for k_ in nom], 1)
idx = np.argsort(-A, 1)[:, :4]; val = np.take_along_axis(A, idx, 1)
val /= np.maximum(val.sum(1, keepdims=True), 1e-9); idx[val < .004] = 0; val[val < .004] = 0; val /= np.maximum(val.sum(1, keepdims=True), 1e-9)
v8 = np.floor(val * 255 + .5); v8[:, 0] += 255 - v8.sum(1)
print('vértices', len(P2), 'triángulos', len(T2))

# ---------------- GLB ----------------
BIN = bytearray(); bv = []; ac = []
def view(b, tg=None):
    while len(BIN) % 4: BIN.append(0)
    d = dict(buffer=0, byteOffset=len(BIN), byteLength=len(b)); BIN.extend(b)
    if tg: d['target'] = tg
    bv.append(d); return len(bv) - 1
def acc(a_, ty, ct, norm=False, mm=False, tg=34962):
    st = a_.shape[1] if a_.ndim > 1 else 1; k_ = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'SCALAR': 1, 'MAT4': 16}[ty]
    d = dict(componentType=ct, count=len(a_), type=ty)
    b_ = view(a_.tobytes(), tg)
    if a_.ndim > 1 and st > k_: bv[b_]['byteStride'] = st * a_.itemsize
    d['bufferView'] = b_
    if norm: d['normalized'] = True
    if mm: d['min'] = a_[:, :k_].min(0).tolist(); d['max'] = a_[:, :k_].max(0).tolist()
    ac.append(d); return len(ac) - 1
q16 = lambda a_: np.round(np.clip(a_, -1, 1) * 32767).astype('<i2'); q8 = lambda a_: np.round(np.clip(a_, -1, 1) * 127).astype('i1'); pad = lambda a_: np.c_[a_, np.zeros(len(a_), a_.dtype)]
def malla(P_, N_, UV_, C_, T_, skin=None, morph=None):
    at = dict(POSITION=acc(pad(q16(P_)), 'VEC3', 5122, True, True), NORMAL=acc(pad(q8(N_)), 'VEC3', 5120, True),
              TEXCOORD_0=acc(np.round(np.clip(UV_, 0, 1) * 65535).astype('<u2'), 'VEC2', 5123, True),
              COLOR_0=acc(np.c_[np.clip(C_, 0, 1) * 255 + .5, np.full(len(P_), 255)].astype('u1'), 'VEC4', 5121, True))
    if skin: at['JOINTS_0'] = acc(skin[0].astype('u1'), 'VEC4', 5121); at['WEIGHTS_0'] = acc(skin[1].astype('u1'), 'VEC4', 5121, True)
    big = len(P_) >= 65536
    pr = dict(attributes=at, indices=acc(T_.astype('<u4' if big else '<u2').ravel(), 'SCALAR', 5125 if big else 5123, tg=34963), material=0); me = dict(primitives=[pr])
    if morph:
        pr['targets'] = []
        for k_, d in morph.items():
            i = np.where(np.linalg.norm(d, axis=1) > 4e-5)[0]
            if not len(i): i = np.array([0])
            q = q16(d[i]); pr['targets'].append(dict(POSITION=len(ac)))
            ac.append(dict(componentType=5122, normalized=True, count=len(P_), type='VEC3', min=np.minimum(q.min(0), 0).tolist(), max=np.maximum(q.max(0), 0).tolist(),
                           sparse=dict(count=len(i), indices=dict(bufferView=view(i.astype('<u2').tobytes()), componentType=5123), values=dict(bufferView=view(q.tobytes())))))
        me['extras'] = dict(targetNames=list(morph)); me['weights'] = [0] * len(morph)
    return me
C_casco = casco['COLOR_0'][:, :3]
oj_p = ojo['POSITION'][:, :3]; oj_r = np.linalg.norm(oj_p, axis=1).max()
ms = [malla(P2, N2, U2, C2, T2, (idx, v8), M2),
      malla(casco_nuevo, casco['NORMAL'][:, :3], casco['TEXCOORD_0'], C_casco, casco['T']),
      malla(oj_p * (RO * .985 / oj_r), ojo['NORMAL'][:, :3], ojo['TEXCOORD_0'], ojo['COLOR_0'][:, :3], ojo['T'])]
nd = [dict(name='cara4', mesh=0, skin=0), dict(name='casco4', mesh=1), dict(name='ojo4', mesh=2)]
id_ = {k_: 3 + i for i, k_ in enumerate(nom)}
for k_ in nom: nd.append(dict(name='c_' + k_, translation=[float(x) for x in (B[k_] - (B[par[k_]] if par[k_] else 0))]))
for k_ in nom:
    if par[k_]: nd[id_[par[k_]]].setdefault('children', []).append(id_[k_])
ib = np.stack([np.block([[np.eye(3), -B[k_][:, None]], [np.zeros((1, 3)), 1]]).T.ravel() for k_ in nom]).astype('<f4')
ex = dict(ang=[round(float(an), 4), 0.0, 0.0], ceja=round(ceja_dy, 5), ojo=[float(x) for x in E], er=float(RO), nuevo=1)
def web(a_, s, q):
    b_ = io.BytesIO(); Image.fromarray(np.clip(a_, 0, 255).astype('u1')).resize((s, s), Image.LANCZOS).save(b_, 'WEBP', quality=q, method=6); return b_.getvalue()
ims = [web(col, TS, 92)]
if TS >= 2048 and nor is not None and rug is not None: ims += [web(nor, 2048, 86), web(rug, 1024, 84)]
J = dict(asset=dict(version='2.0', generator='ski-beta cabeza nueva (base MakeHuman CC0)'), scene=0, scenes=[dict(nodes=[0, 1, 2, 3], extras=ex)], nodes=nd, meshes=ms,
         skins=[dict(joints=[id_[k_] for k_ in nom], inverseBindMatrices=acc(ib, 'MAT4', 5126, tg=None))])
ims = [dict(mimeType='image/webp', bufferView=view(b_)) for b_ in ims]
mt = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=1 if len(ims) > 1 else .6), name='cara4n')
if len(ims) > 1: mt['normalTexture'] = dict(index=1); mt['pbrMetallicRoughness']['metallicRoughnessTexture'] = dict(index=2)
J.update(images=ims, textures=[dict(source=i, sampler=0) for i in range(len(ims))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
         materials=[mt], accessors=ac, bufferViews=bv, extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])
while len(BIN) % 4: BIN.append(0)
J['buffers'] = [dict(byteLength=len(BIN))]; js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(OUT, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(BIN)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(BIN), 0x004E4942) + bytes(BIN))
print(OUT, (28 + len(js) + len(BIN)) // 1024, 'KB', ex)
