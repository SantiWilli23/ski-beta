"""Vestuarios de Zorro adulto: principe (momento 1), chaqueta (2), cazador (3). Cada función arma sus piezas y devuelve lo que entrega base.hornea."""
import numpy as np, base as B
from base import ss, hx, lin, J, bi, ALTA, EJE, pon, tuv, hacia, tri
R_ = lambda a: np.array(a, float)
OROS, NEGRO, VIOLETA = '#bd8a2c', '#15151a', '#5a24c4'
PELO = dict(base=hx('#5c2412'), medio=hx('#8a3a1a'), punta=hx('#c4bbae'))
PELO2 = dict(base=hx('#4a1d10'), medio=hx('#743017'), punta=hx('#8d877f'))
BOTA = lambda a, b, c: dict(Boots=(a, 'liso'), BootSole=('#101013', 'goma'), BootStrap=(b, 'liso'), Metal=(c, 'metal'), SkiOrange=(b, 'liso'))
ETAPA = dict(principe=1, chaqueta=2, cazador=3)
espalda = lambda P: P[:, 2] > EJE(P[:, 1])
def cuerpo(reg, k):
    """malla del traje (baja y fina) separada del cuerpo según reg; arrugas k"""
    P, F, W = B.traje_malla(); P = B.infla(P, F, W, 0, reg); lo = B.subdiv(P, F, W, 1 if ALTA else 0); hi = B.subdiv(P, F, W, 2); h = B.pliegues(hi[0], hi[2], 1) * k(hi[0], hi[2]); hp = hi[0] + B.normales(hi[0], tri(hi[1])) * h[:, None]
    lp = lo[0] + B.normales(lo[0], tri(lo[1])) * (B.pliegues(lo[0], lo[2], 1) * k(lo[0], lo[2]) * .8)[:, None] if ALTA else lo[0]
    return (lp, tri(lo[1]), lo[2]), (hp, tri(hi[1])), B.Tronco(hp, tri(hi[1]), hi[2])
brazo = lambda W: W[:, [bi[k + s] for k in ('sh', 'el', 'mu') for s in 'RL']].sum(1)
pierna = lambda W: W[:, [bi[k + s] for k in ('hp', 'kn', 'ft') for s in 'RL']].sum(1)
def talla(cint, tor=.015, man=.014, pan=.005, ab=None):
    def f(P, W):
        b = brazo(W); arr = ss(cint - .03, cint + .06, P[:, 1]); d = pan * (1 - arr) + arr * (tor * (1 - b) + man * b)
        if ab: fr = ~espalda(P); d = d - .011 * fr * arr * (1 - b) * ss(ab(P[:, 1]) + .012, ab(P[:, 1]) - .012, np.abs(P[:, 0]))
        return d
    return f
def cuello(y0, y1, r0, r1, ab, col, forro, k='liso', borde=None, frente=.03, n=None):
    """cuello parado: ab = media abertura adelante (rad)"""
    n = n or (30 if ALTA else 14); th = np.linspace(ab, 2 * np.pi - ab, n + 1); W = lambda P: (lambda w: (w.__setitem__((slice(None), bi['pec']), .6), w.__setitem__((slice(None), bi['cue']), .4), w)[2])(np.zeros((len(P), B.nB)))
    def capa(des, filas): return np.array([[[np.sin(a) * (r0 + (r1 - r0) * v + des), y0 + (y1 - y0) * v - frente * (.35 + .65 * v) * (.5 + .5 * np.cos(a)), -.012 - .018 * v - np.cos(a) * (r0 + (r1 - r0) * v + des) * 1.05] for a in th] for v in filas])
    for G, c, sg in ((np.concatenate([capa(0, np.linspace(0, 1, 5)), capa(-.005, [1.0])]), col, 1), (capa(-.0055, np.linspace(1, 0, 4)), forro, -1)): g = B.E.grid(G, np.zeros(G.shape[:2] + (2,))); P = g['P']; ref = (P - [0, 0, -.02]) * [sg, 0, sg]; ref[:, 1] += .02; pon(P, hacia(P, g['T'], ref), W(P), c, k)
    if borde:
        for vv in (0.0, .93): G = np.concatenate([capa(.0025, [vv, vv + .07])]); g = B.E.grid(G, np.zeros(G.shape[:2] + (2,))); P = g['P']; pon(P, hacia(P, g['T'], P * [1, 0, 1]), W(P), borde, 'metal')
        for a0 in (ab, 2 * np.pi - ab): p = np.array([[np.sin(a0) * (r0 + (r1 - r0) * v), y0 + (y1 - y0) * v - frente * (.35 + .65 * v) * (.5 + .5 * np.cos(a0)), -.012 - .018 * v - np.cos(a0) * (r0 + (r1 - r0) * v) * 1.05] for v in (0, .5, 1)]); g = B.E.tube(p, .004, .004, [1, 0, 0], 'tela', 6, True); pon(g['P'], hacia(g['P'], g['T'], g['P'] - p.mean(0)), W(g['P']), borde, 'metal')
ZORRO = (lambda h: h + [(-x, y) for x, y in h[::-1] if x > 0])([(0, -1.02), (.13, -.92), (.24, -.66), (.34, -.50), (.62, -.40), (.50, -.30), (.88, -.12), (.74, -.02), (1.0, .20), (.80, .30), (.84, .72), (.74, 1.22), (.44, .82), (.30, .60), (.14, .52), (.08, .66), (0, .56)])
OJO = [(.15, -.10), (.34, .02), (.62, .28), (.56, .06), (.40, -.10), (.26, -.15)]; NARIZ = [(-.10, -.72), (.10, -.72), (.06, -.84), (-.06, -.84)]
OJOS = [OJO, [(-x, y) for x, y in OJO[::-1]], NARIZ]
ESTRELLA = [(np.sin(i * np.pi / 5) * (1 if i % 2 == 0 else .42), np.cos(i * np.pi / 5) * (1 if i % 2 == 0 else .42)) for i in range(10)]
def garra(L, w, s, n=9):
    r = np.random.default_rng(s); y = np.linspace(-1, 1, n); a = w * (1 - np.abs(y) ** 2.2) + .002; iz = [(-a[i] * r.uniform(.6, 1.3) + .10 * y[i] ** 2 * 0, y[i] * L) for i in range(n)]; de = [(a[i] * r.uniform(.6, 1.3), y[i] * L) for i in range(n)]; return iz + de[::-1]
def bordado(fondo, oro):
    f, o = hx(fondo), hx(oro)
    def t(u, v):
        z = 6.28318; w = .5 + .20 * np.sin(z * 2 * u); L = [np.abs(v - w) < .050, (np.abs(v - .10) < .055), (np.abs(v - .90) < .055)]
        for c in range(4): cu = (c + .5) / 4 + .0; cv = .5 - .17 * (1 if c % 2 == 0 else -1); q = np.hypot((u - cu) * 5.5, v - cv); L += [(q < .15) & (q > .085), q < .035]
        for c in range(8): cu = c / 8 + .0625; cv = .5 + .20 * np.sin(z * 2 * cu); L.append(((u - cu) * 5.5 + (v - cv) * .6) ** 2 / .012 + ((v - cv) - (u - cu) * 3.0) ** 2 / .05 < 1)
        m = np.any(L, 0).astype(float); h = (.86 + .14 * np.sin(v * 260 + u * 900))[..., None]; return f * (1 - m[..., None]) + o * h * m[..., None], np.where(m > 0, .36, .72), m * .75
    return t
def cuero(col, cos):
    c, k = hx(col), hx(cos)
    def t(u, v):
        n = B.ruido(np.c_[u.ravel() * 30, v.ravel() * 5, 0 * u.ravel()], 2.2, 3).reshape(u.shape); m = ((np.abs(v - .12) < .035) | (np.abs(v - .88) < .035)) & (np.sin(u * 190) > -.2); b = np.minimum(v, 1 - v); q = c * (.80 + .22 * n + .25 * ss(.10, 0, b))[..., None]; return np.where(m[..., None], k, q), np.where(m, .7, .46), 0 * u
    return t
def bandas(S, pes, sd, y_l, rep, anc, k='borda', col='#ffffff', nu=8, ruedo=True, u0=0., des=.004):
    """ribete del faldón: por el borde de adelante y por el ruedo"""
    p, _ = S(sd, 0, np.linspace(0, 1, 9)); L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); n = max(1, round(L / rep)); m = 4 if ALTA else 2; du = lambda v: anc / np.linalg.norm(np.diff(S(sd, np.array([0, .1]), v)[0], axis=0)) * .1
    def pieza(U, V, uu, vv): P, th = S(sd, U, V, des); P = P.reshape(-1, 3); g = B.E.grid(P.reshape(U.shape + (3,)), np.zeros(U.shape + (2,))); ref = P * [1, 0, 1]; pon(P, hacia(P, g['T'], ref), pes(sd, th, V), col, k, UV=tuv(k, uu.ravel(), vv.ravel(), len(P)))
    for i in range(n):
        v = np.linspace(i / n, (i + 1) / n, m + 1); d = np.array([du(x) for x in v]); U = np.stack([d * q for q in (0, .5, 1)], 1); pieza(U, np.repeat(v[:, None], 3, 1), np.repeat(np.linspace(0, 1, m + 1)[:, None], 3, 1), np.repeat(np.array([[0, .5, 1]]), m + 1, 0))
    if ruedo:
        p, _ = S(sd, np.linspace(0, 1, 15), 1.); L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); n = max(1, round(L / rep)); h = anc / y_l
        for i in range(n): u = np.linspace(i / n, (i + 1) / n, m + 1); U = np.repeat(u[None], 3, 0); pieza(U, np.repeat(np.array([[1 - h], [1 - h / 2], [1.0]]), m + 1, 1), U * 0 + np.linspace(0, 1, m + 1), np.repeat(np.array([[0], [.5], [1.]]), m + 1, 1))
def panos(S, pes, forro, k_f='liso', dientes=0, col=None):
    """malla del faldón (baja, fina) para hornear, y el forro aparte"""
    A, Hh = [], []; o = oh = 0
    for sd in (1, -1):
        for nu, nv, L in ((26 if ALTA else 13, 18 if ALTA else 9, A), (90, 64, Hh)):
            U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); P, th = S(sd, U, V); g = B.E.grid(P, np.zeros(U.shape + (2,))); q = P.reshape(-1, 3); T = hacia(q, g['T'], q * [1, 0, 1]); L.append((q, T, pes(sd, th, V)))
        U, V = np.meshgrid(np.linspace(0, 1, 26 if ALTA else 13), np.linspace(0, 1, 18 if ALTA else 9)); P, th = S(sd, U, V, -.007); g = B.E.grid(P, np.zeros(U.shape + (2,))); q = P.reshape(-1, 3); pon(q, hacia(q, g['T'], q * [-1, 0, -1]), pes(sd, th, V), forro, k_f)
    j = lambda L: (np.concatenate([q[0] for q in L]), np.concatenate([L[0][1], L[1][1] + len(L[0][0])]), np.concatenate([q[2] for q in L])); a, h = j(A), j(Hh); return a, h[:2]
def piel(sup, pal, n, larg, anc, cy=0., gr=1., ini=0, **k):
    """cuello de piel sobre los hombros, abierto adelante"""
    from scipy.interpolate import CubicSpline
    m = [(.070, 1.425, -.150), (.105, 1.515, -.128), (.165, 1.605, -.070), (.182, 1.632, .010), (.125, 1.645, .078), (0, 1.645, .098)]; m = m[ini:]; C = R_(m + [(-x, y, z) for x, y, z in m[-2::-1]]) + [0, cy, 0]; r = R_([.034, .046, .056, .058, .058, .060])[ini:]; r = np.r_[r, r[-2::-1]] * gr; t = np.linspace(0, 1, len(C)); f, g = CubicSpline(t, C), CubicSpline(t, r)
    def W(P): w = sup.pesos(P, 10); b = brazo(w); q = np.clip(b * .35, 0, .3); W = np.zeros_like(w); W[:, bi['shR']] = q * (P[:, 0] > 0); W[:, bi['shL']] = q * (P[:, 0] <= 0); W[:, bi['pec']] = 1 - q; return W
    B.pelaje(f, lambda x: float(g(x)), pal, W, n, larg, anc, **k)
def hebilla(sup, x, y, w, h, col, g=.0045, dz=.016, W=None):
    p, n = sup.xy(x, y); p = p[0] + [0, 0, -dz]; W = W or (lambda P: sup.pesos(P))
    for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))): q = R_([p + [a[0], a[1], 0], p + [b[0], b[1], 0]]); d = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]); q[0] -= d * g; q[1] += d * g; T = B.E.tube(q, g, g * 1.1, [0, 0, 1], 'tela', 6 if ALTA else 4, True); pon(T['P'], hacia(T['P'], T['T'], T['P'] - q.mean(0) - d * ((T['P'] - q.mean(0)) @ d)[:, None]), W(T['P']), col, 'metal')
    B.boton(p + [w * .3, 0, 0], [0, 0, -1], g * 1.6, col, W)
def neutro():
    """cuerpo de prueba: traje negro liso"""
    B.botas(BOTA('#1b1c22', '#2a2140', '#8f97a5')); B.guantes(dict(Gloves=('#17171c', 'cuero'), GloveSeam=('#3a2a5c', 'cuero'))); B.cola(PELO); B.bastones(dict(cana='#1b1c22', puno='#0e0e11', roseta='#17171c', anillo='#5b2fa8')); B.esquis(dict(tapa='#17171d', borde='#0f0f13', franja='#5b2fa8', base='#1a1a20', fij='#1d1e25'))
    lo, hi, sup = cuerpo(lambda P, W: np.zeros(len(P)), lambda P, W: 1)
    def pinta(P, N, i, ao, W): c = np.ones_like(P) * hx('#26262e'); c *= (.82 + .10 * B.ruido(P, 30, 2))[:, None]; c *= (.45 + .55 * np.clip(ao * 1.1, 0, 1))[:, None]; return c, np.full(len(P), .62), np.zeros(len(P)), np.zeros(len(P))
    return B.hornea([(lo, hi)], pinta)
linea = lambda d, w: ss(w, w * .35, np.abs(d))   # costura: 1 en la línea
def tela(P, f=30, s=2, a=.05): return 1 + a * B.ruido(P, f, s) + .03 * B.ruido(P, 6, s + 1)
SOMB = lambda ao, a=.45: (a + (1 - a) * np.clip(ao * 1.12, 0, 1))[:, None]
AB = lambda y: np.interp(y, [1.10, 1.22, 1.40, 1.52], [.060, .060, .070, .088])   # borde del abrigo sobre el pecho
CINT = 1.19
def principe():
    """momento 1: abrigo blanco largo, bordado de oro sobre negro, faja violeta y piel de armiño"""
    B.PINTA['borda'] = bordado('#17161b', '#c8952f'); B.botas(BOTA('#1a1a1f', '#26252c', '#d9a83c')); B.guantes(dict(Gloves=('#1a1a1f', 'cuero'), GloveSeam=('#d9a83c', 'metal'))); B.cola(PELO); B.bastones(dict(cana='#ececf0', puno='#15151a', roseta='#15151a', anillo=OROS)); B.esquis(dict(tapa='#e9e9ee', borde='#15151a', franja='#c9973a', base='#1a1a20', fij='#1d1e25'))
    lo, hi, sup = cuerpo(talla(CINT, .016, .015, .005, AB), lambda P, W: .55 + .85 * brazo(W) - .3 * pierna(W)); PS = lambda P: sup.pesos(P)
    ys = np.linspace(1.545, CINT + .03, 12)
    for s in (1, -1): B.cinta(sup, np.c_[s * (AB(ys) + .020), ys], .036, '#ffffff', 'borda', .0075, .035, rep=.10)
    for y in (1.455, 1.385, 1.315):   # alamares
        for s in (1, -1): p, n = sup.xy(s * .052, y); B.boton(p[0] + n[0] * .003, n[0], .0105, OROS, PS)
        B.cinta(sup, [(-.050, y), (.050, y)], .009, OROS, 'metal', .006, .03)
    S, pes = B.faldon(sup, CINT + .012, lambda th: np.interp(th, [0, .5, 3.1], [.600, .600, .575]), lambda th: .20 + .03 * np.cos(2 * th), lambda v: .44 + .10 * v, lambda v: np.pi - .02 - .30 * ss(.06, .5, v), hol=.012, k_an=.008)
    pan = panos(S, pes, '#2b1258', 'tela'); [bandas(S, pes, s, .60, .10, .036) for s in (1, -1)]
    B.aro(sup, CINT - .032, CINT + .045, .027, VIOLETA, 'tela', onda=.0028, m=5); B.aro(sup, CINT - .006, CINT + .020, .0335, NEGRO, 'cuero', m=1); hebilla(sup, .0, CINT + .007, .020, .021, OROS, dz=.036)
    B.puno(sup, .66, .93, .011, .012, '#ffffff', 'borda', rep=3); cuello(1.590, 1.705, .080, .098, .34, NEGRO, VIOLETA, 'liso', OROS)
    for s in (1, -1): B.calco(sup, [[(0, 1.18), (.62 * s, 1.55), (1.02 * s, .95), (.92 * s, .20), (.40 * s, -.55), (.12 * s, -.9)]], .082, (s * .060, 1.555), VIOLETA, 'tela', .012, -1)   # solapa violeta
    arm = lambda x, tl, r: np.repeat(hx('#f4f3f6')[None], len(tl), 0) if np.ndim(r) == 0 and r < .90 else hx('#f4f3f6') * (1 - ss(.15, .45, tl))[:, None] + hx('#1a191d') * ss(.15, .45, tl)[:, None]   # armiño: blanco con puntas negras
    piel(sup, arm, 2000 if ALTA else 640, .060, .015 if ALTA else .022, gr=1.08, sal=(.35, .7), raiz=.72)
    B.calco(sup, [ZORRO], .088, (0, 1.44), OROS, 'metal', .005, 1, .22, OJOS); hombros(sup, OROS, NEGRO)
    def pinta(P, N, i, ao, W):
        b, p = brazo(W), pierna(W); n = len(P); c = np.ones((n, 3)) * hx('#a6a8b4') * tela(P)[:, None]; rg = np.full(n, .66); mt = np.zeros(n); rel = np.zeros(n); f = i == 0; es = espalda(P); lat = np.arctan2(np.abs(P[:, 0]), -(P[:, 2] - EJE(P[:, 1])))
        chal = f & ~es & (b < .5) & (P[:, 1] > CINT) & (np.abs(P[:, 0]) < AB(P[:, 1])); c[chal] = hx('#23222a') * tela(P[chal])[:, None]    # chaleco negro
        pj = f & (P[:, 1] < CINT); c[pj] = hx('#8f919d') * tela(P[pj])[:, None]
        for s in 'RL':   # franja negra con vivo de oro por el costado de la pierna y de la manga
            for a, q, w_ in (('hp', 'kn', .030), ('kn', 'ft', .024)): t, r, g = B.tramo(P, a + s, q + s); d = (g - np.pi / 2) * r; m = f & (W[:, [bi[a + s], bi[q + s]]].sum(1) > .5) & (P[:, 1] < CINT) & (np.sign(P[:, 0]) == (1 if s == 'R' else -1)); c[m & (np.abs(d) < w_)] = hx('#1b1a20'); o = m & (np.abs(np.abs(d) - w_) < .0032); c[o] = hx(OROS); mt[o] = .7; rg[o] = .4
        cos = f & (b < .6) & es & (P[:, 1] > CINT); l = linea(P[:, 0], .0035) * cos; rel -= .0025 * l; c *= (1 - .35 * l)[:, None]
        z = f & (P[:, 1] > CINT) & (b < .6); l = linea(lat - 1.62, .02) * z * (P[:, 1] < 1.46); rel -= .002 * l; c *= (1 - .3 * l)[:, None]
        for s in 'RL': t, r, g = B.tramo(P, 'el' + s, 'mu' + s); m = f & (W[:, [bi['el' + s], bi['mu' + s]]].sum(1) > .5) & (t > .84); c[m] = hx('#17161b')
        v = i == 1; c[v] *= .985; return c * SOMB(ao, .50), rg, mt, rel
    return B.hornea([(B.destapa(lo, CINT - .05, .78), hi), pan], pinta)
def hombros(sup, c1, c2, k1='metal'):
    """insignia en el brazo: escudo con galones"""
    t = lambda s, u, w: J['sh' + s] + (J['el' + s] - J['sh' + s]) * u
    for s, sg in (('R', 1), ('L', -1)):
        d = J['el' + s] - J['sh' + s]; d /= np.linalg.norm(d); o = np.cross(d, [0, 0, 1.]); o *= np.sign(o[0]) * sg; fw = np.cross(o, d); m = sup.W[:, bi['sh' + s]] + sup.W[:, bi['el' + s]] > .5
        for k, (pol, col, h) in enumerate((([(-1, .9), (0, .62), (1, .9), (1, .1), (0, -1.1), (-1, .1)], c2, .003), ([(-.82, .68), (0, .42), (.82, .68), (.82, .42), (0, .14), (-.82, .42)], c1, .006), ([(-.82, .22), (0, -.05), (.82, .22), (.80, -.02), (0, -.80), (-.80, -.02)], c1, .006))):
            pol = R_(pol) * .040; Q = pol if k else pol; c0 = J['sh' + s] + d * .115; P, N = [], []
            dens = np.concatenate([Q[i] + (np.roll(Q, -1, 0)[i] - Q[i]) * np.linspace(0, 1, 3, endpoint=False)[:, None] for i in range(len(Q))]); dens = np.r_[dens, [[0, dens[:, 1].mean() * .3 + .0]]] if k == 0 else dens
            from scipy.spatial import Delaunay
            D = Delaunay(dens).simplices; D = D[B.dentro(dens[D].mean(1), Q)]
            bv = B.Tronco.__new__(B.Tronco)
            for x, y in dens: p = c0 + fw * x - d * y + o * .2; hit = BR(sup).ray_cast(B.Vector(p), B.Vector(-o)); q, n = (hit[0], hit[1]) if hit[0] else (p - o * .15, o); n = np.array(n); n *= np.sign(n @ o); P.append(np.array(q) + n * h); N.append(n)
            P, N = R_(P), R_(N); pon(P, hacia(P, D, N), sup.pesos(P), col, 'metal' if k else 'liso', N=N)
_b = {}
def BR(sup):
    if id(sup) not in _b: _b[id(sup)] = B.bvh([(sup.P, sup.T)])
    return _b[id(sup)]
def chaqueta():
    """momento 2: chaqueta negra y violeta, cuello alto forrado en piel oscura, zorro grande en la espalda"""
    B.botas(BOTA('#1b1c22', '#2a2140', '#8f97a5')); B.guantes(dict(Gloves=('#17171c', 'cuero'), GloveSeam=('#4a2a8c', 'cuero'))); B.cola(PELO2); B.bastones(dict(cana='#1b1c22', puno='#0e0e11', roseta='#17171c', anillo='#6a2fe0')); B.esquis(dict(tapa='#17171d', borde='#0f0f13', franja='#5b2fb8', base='#1a1a20', fij='#1d1e25'))
    Y0 = 1.17; lo, hi, sup = cuerpo(talla(Y0, .018, .017, .010), lambda P, W: .8 + .7 * brazo(W) - .1 * pierna(W)); PS = lambda P: sup.pesos(P); VI = '#6a2be0'
    S, pes0 = B.faldon(sup, Y0 + .03, lambda th: np.interp(th, [0, 1.6, 2.5, 3.14], [1.020, 1.025, 1.060, 1.135]), lambda th: .06, lambda v: 0 * v, lambda v: np.pi + 0 * v, hol=.006, k_an=.003)
    def pes(sd, th, v): W = pes0(sd, th, v); s = 'R' if sd > 0 else 'L'; q = .30 * ss(.2, 1, v.ravel()); W[:] = 0; W[:, bi['hp' + s]] = q * ss(0, .5, np.sin(th.ravel())); W[:, bi['pv']] = 1 - W.sum(1); return W
    pan = panos(S, pes, '#241046'); [bandas(S, pes, s, .16, .10, .020, 'liso', '#0f0f13', ruedo=True) for s in (1, -1)]
    B.cinta(sup, [(0, 1.60), (0, 1.17)], .013, VI, 'brillo', .005, .05); p, n = sup.xy(0, 1.56); B.boton(p[0] + n[0] * .004, n[0], .010, '#9aa0ad', PS)
    for s in (1, -1): B.cinta(sup, [(s * .165, 1.445), (s * .010, 1.360)], .010, VI, 'brillo', .004, .04)
    B.calco(sup, [ESTRELLA], .032, (-.088, 1.450), VI, 'brillo', .004, -1, .5); B.calco(sup, [ZORRO], .118, (0, 1.405), VI, 'brillo', .005, 1, .22, OJOS); hombros(sup, '#6a2be0', '#0f0f13')
    B.puno(sup, .78, .955, .008, .004, '#101014', 'liso'); cuello(1.580, 1.735, .086, .112, .42, '#1c1b23', '#2c1458', 'liso', None, .05)
    neg = lambda x, tl, r: hx('#2b2830') * (1 - tl)[:, None] + hx('#5b5663') * tl[:, None]
    piel(sup, neg, 1300 if ALTA else 420, .048, .0135 if ALTA else .021, cy=.004, gr=.80, ini=1, sal=(.45, .8), semilla=8)
    def pinta(P, N, i, ao, W):
        b, p = brazo(W), pierna(W); n = len(P); c = np.ones((n, 3)) * hx('#25242c') * tela(P)[:, None]; rg = np.full(n, .70); mt = np.zeros(n); rel = np.zeros(n); f = i == 0; es = espalda(P); lat = np.arctan2(np.abs(P[:, 0]), -(P[:, 2] - EJE(P[:, 1]))); tr = f & (b < .5) & (P[:, 1] > Y0)
        lad = (tr | (i == 1)) & (np.abs(lat - 1.62) < .24 + .10 * ss(1.2, 1.45, P[:, 1])) & (P[:, 1] < 1.50); c[lad] = hx('#4a1fa6') * tela(P[lad])[:, None]
        for s in 'RL':
            for a, q in (('sh', 'el'), ('el', 'mu')): t, r, g = B.tramo(P, a + s, q + s); m = f & (W[:, [bi[a + s], bi[q + s]]].sum(1) > .5) & (np.cos(g + np.pi / 2) > .80); c[m] = hx('#4a1fa6') * tela(P[m])[:, None]
            t, r, g = B.tramo(P, 'hp' + s, 'kn' + s); m = f & (P[:, 1] < Y0) & (np.sign(P[:, 0]) == (1 if s == 'R' else -1)); d = (g - np.pi / 2) * r; o = m & (np.abs(d) < .006); c[o] = hx('#5a24c4')
            t, r, g = B.tramo(P, 'hp' + s, 'kn' + s); q = m & (np.abs(t - 1) < .16) & (np.cos(g) > .25); c[q] = hx('#17161b') * tela(P[q])[:, None]; rel += .0022 * q * np.abs(np.sin(t * 60))
        pj = f & (P[:, 1] < Y0) & (c[:, 2] < .25); c[pj] *= .80
        can = tr & (P[:, 1] > 1.50); c[can] *= .86; l = linea(P[:, 1] - 1.50 - .05 * np.abs(P[:, 0]) * es, .004) * tr * es; rel -= .0025 * l
        ac = (tr) * np.sin(P[:, 1] * 6.28318 / .062); rel += .0016 * np.where(np.abs(P[:, 0]) > .02, ac, 0) * ss(1.50, 1.44, P[:, 1]) * ~lad; return c * SOMB(ao, .42), rg, mt, rel
    return B.hornea([(lo, hi), pan], pinta)
def cazador():
    """momento 3: el mismo abrigo del príncipe, negro, roto y con garras violetas en la espalda"""
    B.PINTA['cinto'] = cuero('#4a2418', '#8a6a4a'); B.PINTA['emb'] = cuero('#201f24', '#3a3942'); B.botas(BOTA('#19191d', '#1f1a22', '#6b7079')); B.guantes(dict(Gloves=('#141417', 'cuero'), GloveSeam=('#26232c', 'cuero'))); B.cola(dict(base=hx('#451a0e'), medio=hx('#702a14'), punta=hx('#7d756b'))); B.bastones(dict(cana='#141418', puno='#0c0c0e', roseta='#141418', anillo='#3a1f6e')); B.esquis(dict(tapa='#121216', borde='#0b0b0e', franja='#3f2180', base='#141418', fij='#1a1a20'))
    lo, hi, sup = cuerpo(talla(CINT, .021, .019, .006, AB), lambda P, W: 1.0 + .9 * brazo(W) - .3 * pierna(W)); PS = lambda P: sup.pesos(P); rng = np.random.default_rng(9)
    ang = np.linspace(0, np.pi, 34); jag = rng.uniform(-.030, .034, 34) + np.where(rng.random(34) < .22, .075, 0)
    S, pes = B.faldon(sup, CINT + .012, lambda th: .515 + .01 * np.cos(3 * th), lambda th: .235 + .03 * np.cos(2 * th), lambda v: .40 + .16 * v, lambda v: np.pi - .02 - .38 * ss(.06, .5, v), hol=.014, k_an=.012, semilla=4, roto=lambda th: np.interp(th, ang, jag))
    pan = panos(S, pes, '#2a124e', 'tela'); ys = np.linspace(1.36, CINT + .03, 8)
    for s in (1, -1):
        B.cinta(sup, np.c_[s * (AB(ys) + .012), ys], .022, '#1b1a1f', 'cuero', .007, .04)
        B.calco(sup, [[(0, 1.55), (.55 * s, 1.75), (1.32 * s, 1.10), (1.02 * s, .62), (1.22 * s, .42), (.10 * s, -1.05), (-.02 * s, -.2)]], .090, (s * .058, 1.450), '#232228', 'cuero', .013, -1, .30)   # solapa ancha
        for y in (1.335, 1.265): p, n = sup.xy(s * .112, y); B.boton(p[0] + n[0] * .002, n[0], .0115, '#a2a6b0', PS)
        for v in (.14, .34, .54): p, th = S(s, .075, v, .002); q = p.reshape(3); W1 = pes(s, th, np.array(v)); B.boton(q, [q[0], 0, q[2]], .0115, '#a2a6b0', lambda P, W1=W1: np.repeat(W1, len(P), 0))
    B.cinta(sup, [(0, 1.60), (0, 1.17)], .010, '#7d828d', 'metal', .004, .05)
    B.aro(sup, CINT - .012, CINT + .036, .024, '#ffffff', 'cinto', m=1, rep=3, incl=.0); hebilla(sup, 0, CINT + .012, .026, .031, '#b9bdc7', .005, .030)
    for a, b in ((.16, .62),):   # punta del cinturón colgando
        V = np.linspace(.03, .40, 6); U = np.stack([.10 + .02 * V, .19 + .02 * V], 1); P, th = S(-1, U, np.repeat(V[:, None], 2, 1), .010); g = B.E.grid(P, np.zeros((6, 2, 2))); q = P.reshape(-1, 3); uu = np.repeat(np.linspace(0, .5, 6)[:, None], 2, 1).ravel(); pon(q, hacia(q, g['T'], q * [1, 0, 1]), pes(-1, th, np.repeat(V[:, None], 2, 1)), '#ffffff', 'cinto', UV=tuv('cinto', uu, np.tile([0, 1], 6), 12))
    p, th = S(1, .42, .10, .022); g = B.caja(p.reshape(3), [.020, .042, .030], .25); W1 = pes(1, th, np.array(.12)); pon(g['P'], B.arregla(g['P'], g['T']), np.repeat(W1, len(g['P']), 0), '#4a2418', 'cuero')
    B.puno(sup, .66, .93, .013, .010, '#ffffff', 'emb', rep=2); cuello(1.590, 1.715, .080, .100, .22, '#1a191e', '#0f0f12', 'cuero', None)
    neg = lambda x, tl, r: hx('#232127') * (1 - tl)[:, None] + (hx('#5d5964') if r > .3 else hx('#8a8590')) * tl[:, None]
    piel(sup, neg, 2000 if ALTA else 640, .078, .016 if ALTA else .024, gr=1.12, sal=(.5, .95), semilla=3)
    for j, (x, L, w) in enumerate(((.070, .085, .011), (0, .125, .015), (-.070, .090, .011))): B.calco(sup, [garra(1, w / L, 20 + j)], L, (x, 1.415 + .012 * (j == 0)), '#6a2be0', 'brillo', .0035, 1, .16, gira=-.30)
    def pinta(P, N, i, ao, W):
        b, p = brazo(W), pierna(W); n = len(P); r1, r2, r3 = B.ruido(P, 14, 11), B.ruido(P, 40, 12), B.ruido(P, 5, 13); c = np.ones((n, 3)) * hx('#28262a') * tela(P)[:, None]; rg = np.full(n, .72) + .12 * r1; mt = np.zeros(n); rel = np.zeros(n); f = i == 0; es = espalda(P); v = i == 1
        ch = f & ~es & (b < .5) & (P[:, 1] > CINT) & (np.abs(P[:, 0]) < AB(P[:, 1])); c[ch] = hx('#17161a') * tela(P[ch])[:, None]; rel += ch * .0014 * np.sin(P[:, 1] * 6.28318 / .040)
        pj = f & (P[:, 1] < CINT); c[pj] = hx('#1b1a1e') * tela(P[pj])[:, None]
        for s in 'RL': t, r, g = B.tramo(P, 'hp' + s, 'kn' + s); m = pj & (np.sign(P[:, 0]) == (1 if s == 'R' else -1)) & (np.abs(t - .52) < .035); c[m] = hx('#0d0d10'); rel += .004 * m
        ab_ = (v | (f & ~ch & ~pj)); g = ss(.35, .75, r1 + .35 * r2) * ab_; c = c * (1 - .55 * g)[:, None] + hx('#565058') * (.55 * g)[:, None]; rg += .12 * g    # cuero gastado
        q = ss(.95, .52, P[:, 1]) * v; c *= (1 - .45 * q * (.6 + .4 * r3))[:, None]; e = v & (r2 + r3 * .6 > .80 + 1.6 * (P[:, 1] - .52)); c[e] = c[e] * .72 + hx('#8d8a90') * .20      # ruedo quemado, ceniza y nieve
        cos = (f & (b < .6) & es & (P[:, 1] > CINT)); l = linea(P[:, 0], .004) * cos; rel -= .003 * l; l2 = linea(P[:, 1] - 1.545, .004) * cos; rel -= .003 * l2; c *= (1 - .4 * np.maximum(l, l2))[:, None]; return c * SOMB(ao, .40), np.clip(rg, .3, .9), mt, rel
    return B.hornea([(B.destapa(lo, CINT - .05, .78), hi), pan], pinta)

def tomas():
    """Tomás, unos 5 años: chaqueta lisa de instructor, rodilleras cosidas al pantalón y estrella grande en la espalda"""
    RJ, AM, AZ, BL = '#c42a20', '#e0a21a', '#1b2745', '#d9dbe0'
    B.botas({**BOTA('#d5d8de', '#b8281f', '#8f97a5'), 'SkiOrange': (AZ, 'liso')}); B.guantes(dict(Gloves=(AM, 'cuero'), GloveSeam=(AZ, 'cuero'))); B.bastones(dict(cana='#26365e', puno='#15151a', roseta='#15151a', anillo=AM)); B.esquis(dict(tapa='#c42a20', borde='#e4e6ea', franja='#e4e6ea', base='#1a1a20', fij='#1d1e25'))
    Y0 = 1.000; lo, hi, sup = cuerpo(talla(Y0, .026, .022, .013), lambda P, W: .55 + .35 * brazo(W)); PS = lambda P: sup.pesos(P)
    S, pes0 = B.faldon(sup, Y0 + .03, lambda th: .835 + .012 * np.cos(2 * th), lambda th: .10, lambda v: 0 * v, lambda v: np.pi + 0 * v, hol=.008, k_an=.0025)
    def pes(sd, th, v): W = pes0(sd, th, v); s = 'R' if sd > 0 else 'L'; q = .45 * ss(.2, 1, v.ravel()); W[:] = 0; W[:, bi['hp' + s]] = q * ss(0, .5, np.sin(th.ravel())); W[:, bi['pv']] = 1 - W.sum(1); return W
    pan = panos(S, pes, AZ); [bandas(S, pes, s, .19, .10, .020, 'liso', AZ, ruedo=True) for s in (1, -1)]
    B.cinta(sup, [(0, 1.385), (0, 1.01)], .013, AZ, 'goma', .005, .05); p, n = sup.xy(0, 1.36); B.boton(p[0] + n[0] * .004, n[0], .010, '#9aa0ad', PS)
    B.calco(sup, [ESTRELLA], .034, (-.080, 1.265), AM, 'liso', .004, -1, .5); B.calco(sup, [ESTRELLA], .092, (0, 1.180), AM, 'liso', .005, 1, .22)
    B.puno(sup, .74, .97, .005, .003, AZ, 'liso'); cuello(1.360, 1.500, .092, .116, .0, RJ, AM, 'liso', None, .030)
    def pinta(P, N, i, ao, W):
        b, p = brazo(W), pierna(W); n = len(P); c = np.ones((n, 3)) * hx(RJ) * tela(P)[:, None]; rg = np.full(n, .74); mt = np.zeros(n); rel = np.zeros(n); f = i == 0; es = espalda(P); lat = np.arctan2(np.abs(P[:, 0]), -(P[:, 2] - EJE(P[:, 1]))); tr = f & (b < .5) & (P[:, 1] > Y0)
        db = np.zeros(n)
        for s in 'RL': t, r, g = B.tramo(P, 'sh' + s, 'el' + s); la = np.sign(P[:, 0]) == (1 if s == 'R' else -1); db[la] = (.26 * .236 - t * .236)[la]
        q = ss(.2, .8, b); dh = (P[:, 1] - 1.268 + .010 * es) * (1 - q) + db * q; hom = f & (dh > 0); c[hom] = hx(AZ) * tela(P[hom])[:, None]      # canesú azul que baja por el hombro
        l = linea(dh, .009) * f; c = c * (1 - l)[:, None] + hx(AM) * l[:, None]
        for s in 'RL':   # franja de la manga y pantalón
            t, r, g = B.tramo(P, 'sh' + s, 'el' + s); m = f & (W[:, [bi['sh' + s], bi['el' + s]]].sum(1) > .5) & (np.abs(t - .66) < .085); c[m] = hx(AM) * tela(P[m])[:, None]; m2 = f & (W[:, [bi['sh' + s], bi['el' + s]]].sum(1) > .5) & (np.abs(np.abs(t - .66) - .10) < .015); c[m2] = hx(BL)
        for s in 'RL': t, r, g = B.tramo(P, 'el' + s, 'mu' + s); m = f & (W[:, [bi['el' + s], bi['mu' + s]]].sum(1) > .5) & (t > .80); c[m] = hx(AZ)
        pj = f & (P[:, 1] < Y0) & (b < .5); c[pj] = hx(AZ) * tela(P[pj])[:, None]
        for s in 'RL':
            la = np.sign(P[:, 0]) == (1 if s == 'R' else -1); t, r, g = B.tramo(P, 'hp' + s, 'kn' + s); q = np.maximum(np.abs((P[:, 1] - J['kn' + s][1] - .012) / .078), np.abs(g / 1.02)); q = (np.abs((P[:, 1] - J['kn' + s][1] - .012) / .078) ** 4 + np.abs(g / 1.02) ** 4) ** .25; m = pj & la
            k = m & (q < 1); c[k] = hx('#0f1626') * tela(P[k])[:, None]; rg[k] = .55; rel += k * (.0030 + .0022 * np.abs(np.sin((P[:, 1] - J['kn' + s][1]) * 6.28318 / .052)) ** .6)      # rodillera cosida
            l = linea(q - 1.0, .055) * m; c = c * (1 - l)[:, None] + hx(AM) * l[:, None]; rel += .0012 * l
            d = (g - np.pi / 2) * r; o = m & (np.abs(d) < .007) & (q > 1.05); c[o] = hx(AM)
        l = linea(lat - 1.62, .02) * tr * (P[:, 1] < 1.28); rel -= .002 * l; c *= (1 - .3 * l)[:, None]; l = linea(P[:, 1] - 1.125, .005) * tr * (np.abs(P[:, 0]) > .02) * ~es; rel -= .002 * l; c *= (1 - .3 * l)[:, None]
        return c * SOMB(ao, .50), rg, mt, rel
    return B.hornea([(B.destapa(lo, Y0 + .012, .875, -1, 4), hi), pan], pinta)
