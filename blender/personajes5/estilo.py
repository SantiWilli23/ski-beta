"""Qué hace distinto a cada uno: pintura, casco, pelo, correa."""
import numpy as np, equipo as E
from cara import ss, EX, idx
hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
mix = lambda a, b, w: a * (1 - w[..., None]) + b * w[..., None]
sm = lambda s: ss(0, 1, s)
def interp(pts):   # altura según |azimut|, suave
    from scipy.interpolate import PchipInterpolator
    x, y = np.array(pts).T; f = PchipInterpolator(x, y); return lambda th: f(np.minimum(np.abs(th), np.pi))
def ojo_tex(c1, c2, borde, pupila=.36, iris=.50, raya=False, esc='#f3f1ec'):
    lim = np.pi * .62
    def f(u, v):
        x, y = (u - .5) * 2, (.5 - v) * 2; r = np.hypot(x, y) * lim; a = np.arctan2(y, x); R = iris; rr = r / R; rad = .5 + .5 * np.sin(a * 23 + 2 * np.sin(a * 7)) * np.sin(a * 41)
        C = np.broadcast_to(hx(esc), (*u.shape, 3)) * (1 - .12 * ss(R, 1.5, r))[..., None]; I = mix(hx(c1) * np.ones((*u.shape, 1)), hx(c2), ss(.25, .95, rr)); I = I * (.82 + .36 * rad)[..., None]; I = mix(I, I * 1.55 + .05, ss(.1, .9, -y / (R / lim) * .8) * ss(1, .7, rr))
        I = mix(I, hx(borde), ss(.80, .97, rr)); px = x * (3.4 if raya else 1); I = mix(I, hx('#07060a'), 1 - ss(pupila * R - .025, pupila * R + .02, np.hypot(px, y) * lim)); C = mix(C, I, 1 - ss(R - .02, R + .025, r))
        for cx, cy, s, w in ((-.34, .40, .17, 1), (.30, -.34, .08, .55)): C = mix(C, np.ones(3), w * (1 - ss(s * R * .75, s * R * 1.15, np.hypot(x * lim - cx * R, y * lim - cy * R))))
        return C
    return f
def pelo_mechon(p0, p1, p2, w, h, n, ns, up):
    t = np.linspace(0, 1, n)[:, None]; p = (1 - t) ** 2 * np.asarray(p0) + 2 * t * (1 - t) * np.asarray(p1) + t ** 2 * np.asarray(p2); tp = np.clip(1.08 - t[:, 0] ** 1.7, .02, 1) ** .8
    return E.tube(p, w, h, up, 'pelo', ns, True, (0, 1), tp)
def make(q, c, alta): return (tomas if q == 'tomas' else zorro)(c, alta)
def correa_base(fuera, ft, lados, abajo, ancho, n=33):
    """cinta que baja de una orejera, pasa bajo el mentón y sube a la otra; sigue la piel"""
    a, m = np.asarray(lados, float), np.asarray(abajo, float); t = np.linspace(-1, 1, n); s = np.abs(t)[:, None]; k1 = np.array([a[0] * .93, m[1] + (a[1] - m[1]) * .30, (a[2] + m[2]) / 2 + .004])
    p = (1 - s) ** 2 * m + 2 * s * (1 - s) * k1 + s ** 2 * a; p[:, 0] *= np.sign(t) + (t == 0); p = np.array([fuera(x, .0055) for x in p]); ker = np.array([1, 2, 3, 2, 1]) / 9.
    for _ in range(2): p[2:-2] = np.stack([np.convolve(p[:, i], ker, 'valid') for i in range(3)], -1)
    p = np.array([fuera(x, .0050) for x in p]); out = np.array([x - fuera(x, .03) for x in p]); out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    T = E.tube(p, ancho, .0022, out, 'cinta', 6, True); d = T['UV']; x, y, w, h = E.TILE['cinta']; T['UV'] = ft('cinta', (d[:, 0] - x) / w, (d[:, 1] - y) / h); return T, p, out
def pieza_ft(m, k, ft, src): x, y, w, h = E.TILE[src]; d = m['UV']; m['UV'] = ft(k, (d[:, 0] - x) / w, (d[:, 1] - y) / h); return m
def parpado_col(C, z, arriba, abajo):   # delineado: oscuro en el borde de arriba, rosado abajo
    for e, (B, U, L) in zip(z['eye'], z['ab']):
        d = z['P'] - e; r = np.linalg.norm(d, axis=-1); be = np.arctan2(d[..., 0], -d[..., 2]); a = np.arcsin(np.clip(d[..., 1] / (r + 1e-9), -1, 1)); eu, el = np.interp(be, B, U), np.interp(be, B, L); w = ss(1.45, 1.25, r / z['er']) * ss(.06, .22, eu - el) * (d[..., 2] < 0) * (np.abs(be) < 1.45); C = mix(C, hx(arriba), w * ss(.075, .03, a - eu) * ss(.0, .02, a - (eu + el) / 2)); C = mix(C, hx(abajo), .8 * w * ss(.06, .02, el - a) * ss(.0, .02, (eu + el) / 2 - a))
    return C
def tomas(c, alta):
    ey = c.eye['R'][1]; er = c.er; ex = c.eye['R'][0]
    borde = interp([(0, ey + .112), (.45, ey + .106), (.85, ey + .070), (1.15, ey + .012), (1.5, ey - .010), (2.1, ey - .022), (np.pi, ey - .038)])
    bajo = interp([(0, ey + .10), (.62, ey + .090), (.80, ey + .030), (1.0, ey - .060), (1.25, ey - .108), (1.7, ey - .112), (2.2, ey - .085), (np.pi, ey - .080)])
    K = E.Casco(.204, .222, .226, .212, 1.800, .010, borde, bajo)
    vent = lambda th, t: np.maximum.reduce([ss(1.25, .85, np.hypot((th - a) / .050, (t - b) / .062)) for a, b in ()] + [ss(1.12, .92, (np.abs((np.abs(th) - a) * np.sin(b * 1.9) / .070) ** 2.5 + np.abs((t - b) / .062) ** 2.5) ** .4) for a, b in ((.62, .27), (1.57, .29), (2.52, .27))])
    def desp(th, y, t):
        t = np.broadcast_to(t, th.shape); x = K.pt(th, y)[..., 0]; cresta = np.exp(-(x / .030) ** 4) * ss(0, .1, t); return .0055 * cresta - .010 * vent(th, t) + .004 * ss(.90, .97, t)
    def equipo():
        nt, ns = (96, 34) if alta else (40, 11); g = {}
        g['carcasa'] = K.carcasa(nt, ns, desp); g['orejeras'] = K.almohadilla(56 if alta else 26, 9 if alta else 5)
        th = np.linspace(-1.02, 1.02, 40 if alta else 16); y = borde(th); fr = K.pt(th, y) + K.nrm(th, y) * .004; vis = .024 * np.cos(np.clip(th / 1.02, -1, 1) * np.pi / 2) ** .6    # visera corta: el borde de adelante
        Pz = np.stack([fr + np.array([0, dy, 0]) - np.c_[0 * th, 0 * th, vis * s] for s, dy in ((0, .010), (.55, .008), (.92, .003), (1.0, -.001), (.92, -.005), (.5, -.004), (0, -.004))]); g['visera'] = E.grid(Pz, E.tuv('goma', np.full(Pz.shape[:2], .5).ravel(), np.zeros(Pz.shape[:2]).ravel() + .5).reshape(*Pz.shape[:2], 2))
        yg = ey + .170; g['antiparra'] = K.antiparra(yg, .78, .038, 60 if alta else 26, 7 if alta else 3)
        fy = lambda w: yg - .012 * ss(.7, 2.4, np.abs(w)) * 2; g['faja'] = K.faja(fy, .0165, .78, 2 * np.pi - .78, 72 if alta else 28, .0045, 'cinta', 14)
        g['clip'] = E.box(K.pt(np.array([np.pi]), np.array([fy(np.pi)]))[0] + [0, 0, .008], np.eye(3), (.026, .021, .006), 'goma')
        r = np.random.default_rng(11); L = []     # chasquilla y patillas que asoman del casco
        nf = 15 if alta else 9
        for i in range(nf):
            u = (i + .5) / nf * 2 - 1; th = u * .78 + r.normal(0, .03); y0 = borde(th) + .010; b = K.pt(np.array([th]), np.array([y0]), -.026)[0]; la = .038 + r.uniform(-.008, .010) - .010 * abs(u); sd = .034 * (1 if u > -.25 else -.8) + r.normal(0, .006)
            p2 = b + np.array([sd, -la, -.004 + .026 * abs(u) ** 2]); p1 = b + np.array([sd * .2, -la * .45, -.018]); L.append(pelo_mechon(b, p1, p2, .0165, .0065, 7 if alta else 4, 6 if alta else 4, [0, .3, -1]))
        for s in (1, -1):
            for i in range(4 if alta else 3): z = -.095 + i * .020; x = .150 + .006 * i; L.append(pelo_mechon([s * x, ey + .055, z], [s * (x + .012), ey + .015, z - .004], [s * (x + .002), ey - .030 - r.uniform(0, .014), z + r.uniform(-.004, .008)], .012, .006, 6 if alta else 3, 5 if alta else 4, [s, .1, -.3]))
            for i in range(5 if alta else 3): a = np.pi - s * (.12 + i * .20); b = K.pt(np.array([a]), np.array([bajo(np.array([a]))[0] + .012]), -.022)[0]; L.append(pelo_mechon(b, b + [0, -.022, .006], b + [s * .006, -.040 - r.uniform(0, .012), .004], .015, .007, 6 if alta else 3, 5 if alta else 4, [np.sin(a), 0, -np.cos(a)]))
        g['pelo'] = E.join(L); return g
    def atlas(n):
        from scipy.ndimage import gaussian_filter
        C = np.zeros((n, n, 3)); R = np.full((n, n), .6); v, u = np.mgrid[0:n, 0:n]; u = (u + .5) / n; v = (v + .5) / n
        def put(k, f, rg):
            x, y, w, h = E.TILE[k]; m = (slice(int(round(y * n)), int(round((y + h) * n))), slice(int(round(x * n)), int(round((x + w) * n)))); a, b = (u[m] - x) / w, (v[m] - y) / h; C[m] = f(a, b); R[m] = rg(a, b) if callable(rg) else rg
        def shell(a, t):
            th = a * 2 * np.pi - np.pi; yb = borde(th); L1 = 1.25 * K.b; q = t * (L1 + K.yc - yb); y = np.where(q < L1, K.yc + K.b * np.cos(np.clip(q / L1, 0, 1) * np.pi / 2), K.yc - (q - L1)); return cap(K.pt(th, np.minimum(y, K.yc + K.b * .9999)), th, t)
        def tapa(a, b):
            x, z = (a - .5) * 2 * K.RT, (b - .5) * 2 * K.RT + K.z0; f = np.where(z < K.z0, K.cf, K.cb); th = np.arctan2(x / K.a, -(z - K.z0) / f); k = np.clip(np.hypot(x / K.a, (z - K.z0) / f), 0, .999); y = K.yc + K.b * (1 - k ** K.n) ** (1 / K.n); L1 = 1.25 * K.b; t = np.arccos((y - K.yc) / K.b) / (np.pi / 2) * L1 / (L1 + K.yc - borde(th)); return cap(np.stack([x, y, z], -1), th, t)
        def cap(p, th, t):
            x = np.abs(p[..., 0]); c = hx('#dfe3e8') * np.ones((*x.shape, 1)); c = mix(c, hx('#1c2a48'), ss(.0375, .0355, x)); c = mix(c, hx('#f7bf2e'), ss(.0300, .0280, x))
            yy = p[..., 1]; o = yy - (ey + .038 + .10 * ss(-.02, .2, p[..., 2])); ln = ss(.011, .0095, np.abs(o)) * ss(.05, .07, x) * ss(.012, .016, p[..., 2]); c = mix(c, hx('#d9372b'), ln)
            for a0, b0 in ((1.40, 0),):    # estrella en el costado
                for sg in (1, -1): p0 = K.pt(np.array([sg * a0]), np.array([ey + .035]))[0]; X = -(p[..., 2] - p0[2]) * 1.0; Y = p[..., 1] - p0[1]; X = X * 1.12 + 1e3 * (p[..., 0] * sg < 0); rr = np.hypot(X, Y); an = np.arctan2(X, Y); k = np.abs(((an / (2 * np.pi) * 5) % 1) - .5) * 2; c = mix(c, hx('#d9372b'), ss(.001, -.0005, rr - (.0135 + .0190 * k ** 1.25)))
            c = mix(c, hx('#1b1f29'), vent(th, t) ** .5); return c * (1 - .10 * ss(.94, 1, t))[..., None]
        put('casco', shell, .24); put('piel', tapa, .24); fib = lambda a, b, s: .90 + .10 * np.sin(a * 6.283 * s) * np.sin(b * 6.283 * s)
        put('tela', lambda a, b: hx('#2b3550') * fib(a, b, 24)[..., None] * (1 - .35 * np.exp(-((np.abs((a * 3) % 1 - .5) - .5) / .04) ** 2))[..., None], .85)
        put('cinta', lambda a, b: mix(hx('#1d2230') * fib(a, b, 20)[..., None], hx('#f7bf2e'), ss(.17, .15, np.abs(b - .5)) * ss(.30, .28, np.abs(a - .5))), .7)
        def lente(a, b): c = mix(hx('#ffb52e') * np.ones((*a.shape, 1)), hx('#e2441c'), ss(.15, .95, b)); c = mix(c, hx('#ffe9a8'), .75 * ss(.05, .0, np.abs(b - .22 - .10 * a) - .035) * ss(.05, .3, a)); return mix(c, hx('#7a1c10'), .6 * ss(.85, 1, np.hypot((a - .5) * 2, (b - .5) * 2) ** 2 / 1.3))
        put('lente', lente, .08); put('goma', lambda a, b: hx('#1a1e28') * np.ones((*a.shape, 1)), .5); put('metal', lambda a, b: hx('#b4bac2') * np.ones((*a.shape, 1)), .35); put('claro', lambda a, b: hx('#dfe3e8') * np.ones((*a.shape, 1)), .3)
        put('pelo', lambda a, b: mix(hx('#7a4526'), hx('#3f210f'), .55 * (np.sin(a * 26) * .5 + .5) + .35 * ss(.5, 0, b)), .55); return C, R
    def piel(z):
        P, N, er = z['P'], z['N'], z['er']; x, y, zz = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x); n = z['noise']; C = hx('#dd9f7c') * np.ones((*x.shape, 1)); fr = ss(-.02, -.12, zz)
        ch = np.exp(-(((ax - .098) / .036) ** 2 + ((y - ey + .062) / .028) ** 2)); C = mix(C, hx('#d9655a'), .58 * ch * fr); C = mix(C, hx('#d8705f'), .50 * np.exp(-((x / .026) ** 2 + ((y - ey + .055) / .018) ** 2)) * ss(-.19, -.215, zz)); C = mix(C, hx('#cf8a6c'), .25 * ss(.0, .5, n(P, 60, 2)))
        C = mix(C, hx('#cf8a6c'), .35 * np.maximum(ss(1.30, 1.10, np.linalg.norm(P - z['eye'][0], axis=-1) / er), ss(1.30, 1.10, np.linalg.norm(P - z['eye'][1], axis=-1) / er)))
        r = np.random.default_rng(4); fw = np.zeros_like(x)      # pecas
        for _ in range(70):
            sg = r.choice([-1, 1]); a = sg * abs(r.normal(.062, .030)); b = ey - .052 + r.normal(0, .013) - .10 * max(0, abs(a) - .09); s = r.uniform(.0011, .0022); fw = np.maximum(fw, r.uniform(.35, .8) * ss(1.3, .6, np.hypot(x - a, y - b) / s))
        C = mix(C, hx('#a85f3c'), fw * fr * ss(1.12, 1.25, np.minimum(np.linalg.norm(P - z['eye'][0], axis=-1), np.linalg.norm(P - z['eye'][1], axis=-1)) / er))
        C = mix(C, hx('#c4574f'), .85 * ss(.30, .62, z['lip'])); C = mix(C, hx('#7a2a2c'), .9 * ss(.55, .25, z['ao']) * ss(.15, .4, z['lip']))
        C[z['isl']] = hx('#8a2c33'); R = .58 - .14 * ss(.3, .6, z['lip']); R[z['isl']] = .95
        C = parpado_col(C, z, '#3a1d14', '#c0705c')
        return C, R
    def cejas(frente, ft):   # cejas gruesas de verdad: siguen la frente
        out = []
        for s in (1, -1):
            n = 15 if alta else 8; u = np.linspace(0, 1, n); x = s * (.027 + .076 * u); y = ey + .046 + .016 * np.sin(u * np.pi * .74 + .25); h = [frente(a, b) for a, b in zip(x, y)]; p = np.array([k[0] for k in h]); nn = np.array([k[1] for k in h]); nn = (nn + nn.mean(0)) / 2; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            out.append(pieza_ft(E.tube(p + nn * .0010, .0080, .0042, nn, 'pelo', 8 if alta else 6, True, (0, 1), np.clip(np.sin(np.clip(u * .90 + .08, 0, 1) * np.pi), .10, 1) ** .6), 'pelo', ft, 'pelo'))
        return out
    def correa(fuera, ft):
        th = 1.28; a = K.pt(np.array([th]), np.array([ey - .100]), -.008)[0]; T, p, o = correa_base(fuera, ft, a, [0, ST['menton'][1] - .007, ST['menton'][2] + .020], .0085); n = len(p); L = [T]
        i = n // 2; L.append(pieza_ft(E.tube(p[i - 4:i + 5] + o[i - 4:i + 5] * .0015, .0135, .0050, o[i - 4:i + 5], 'cinta', 8, True, (0, 1), [.55, .85, .97, 1, 1, 1, .97, .85, .55]), 'hebilla', ft, 'cinta'))
        for j in (int(n * .80),): d = p[j + 1] - p[j - 1]; d /= np.linalg.norm(d); L.append(pieza_ft(E.box(p[j] + o[j] * .004, [np.cross(o[j], d), d, o[j]], (.0135, .017, .0055), 'goma'), 'hebilla', ft, 'goma'))
        return L
    m = c.N; i = np.nonzero((np.abs(m[:, 0]) < .012) & (m[:, 2] < -.10) & (m[:, 1] < ey - .13) & (m[:, 1] > ey - .23))[0]; men = m[i[np.argmin(m[i, 1] + .6 * m[i, 2])]]
    ST = dict(corte=1.50, cuello=.118, tapado=lambda p: p[1] > float(borde(np.arctan2(p[0], -p[2] + .01))) + .045 or (abs(p[0]) > .163 and p[2] > -.09 and p[1] > ey - .13) or (p[2] > -.035 and p[1] > float(bajo(np.arctan2(p[0], -p[2] + .01))) + .03), post=lambda P, k=None: P, equipo=equipo, atlas=atlas, piel=piel, cejas=cejas, correa=correa, menton=men,
        ojo=ojo_tex('#8a5226', '#5a2f14', '#2a140a', .40, .56), cinta='#1d2230', pelo='#5e3319', sombra=[.58, .34, .28], dientes={'helper-upper-teeth': [0, -.002, 0], 'helper-lower-teeth': [0, -.013, .006]})
    ST['fino'] = lambda q: (np.abs(q[:, 0]) < .062) & (q[:, 2] < -.12) & (q[:, 1] > men[1] + .028) & (q[:, 1] < ey)
    ST['to'] = lambda P, f: np.stack([0 * P[:, 0], .006 - .044 * ss(.45, 1, 1 - f[:, 2]), -.088 * ss(.0, 1, 1 - f[:, 2])], -1); print('menton', men); return ST
def surf(P, x, y):   # punto de la piel (cara de adelante) en (x, y)
    d = (P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2 + (P[:, 2] > -.05) * 1; i = np.argsort(d)[:6]; w = 1 / (d[i] + 1e-7); z = (P[i, 2] * w).sum() / w.sum(); return np.array([x, y, z])
def hocico(P, ey):   # estira la cara hacia adelante en un hocico y lo afina
    x, y, z = P.T; f = ss(-.085, -.15, z); wy = ss(ey + .004, ey - .058, y) * (1 - .30 * ss(ey - .105, ey - .165, y)) * ss(ey - .235, ey - .19, y); gx = np.exp(-(np.abs(x) / .058) ** 2.6); w = f * wy * gx
    Q = P.copy(); Q[:, 2] -= .098 * w; Q[:, 0] *= 1 - .16 * w; Q[:, 1] += .010 * w * ss(ey - .16, ey - .09, y); return Q
def zorro(c, alta):
    ey = c.eye['R'][1]; er = c.er
    borde = interp([(0, ey + .104), (.42, ey + .096), (.72, ey + .060), (.92, ey - .030), (1.08, ey - .110), (1.35, ey - .140), (2.0, ey - .135), (np.pi, ey - .125)]); bajo = lambda th: borde(th)
    K = E.Casco(.190, .206, .212, .200, 1.812, .012, borde, bajo, n=2.2, cae=.20, hc=.17)
    vent = lambda th, t: np.maximum.reduce([ss(1.12, .92, (np.abs((np.abs(th) - a) * np.sin(b * 1.9) / .055) ** 2.5 + np.abs((t - b) / .062) ** 2.5) ** .4) for a, b in ((.30, .20), (2.35, .26))])
    def desp(th, y, t):
        t = np.broadcast_to(t, th.shape); x = K.pt(th, y)[..., 0]; return .007 * np.exp(-(x / .022) ** 4) * ss(0, .1, t) * ss(.75, .6, t) - .010 * vent(th, t) + .0035 * ss(.55, .60, t) * ss(.7, 1.6, np.abs(th))
    def equipo():
        nt, ns = (104, 36) if alta else (44, 13); g = {}; g['carcasa'] = K.carcasa(nt, ns, desp, .014)
        n = 104 if alta else 40; th = np.linspace(-np.pi, np.pi, n); y = borde(th); p = K.pt(th, y) + K.nrm(th, y) * .0015 - np.array([0, .003, 0]); g['ribete'] = E.tube(p, .0062, .0062, K.nrm(th, y), 'claro', 7 if alta else 5, False)
        yg = ey + .150; g['antiparra'] = K.antiparra(yg, .80, .036, 60 if alta else 26, 7 if alta else 3, nariz=.014)
        fy = lambda w: yg - .016 * ss(.7, 2.4, np.abs(w)); g['faja'] = K.faja(fy, .0155, .78, 2 * np.pi - .78, 72 if alta else 28, .0045, 'cinta', 14); g['clip'] = E.box(K.pt(np.array([np.pi]), np.array([fy(np.pi)]))[0] + [0, 0, .008], np.eye(3), (.026, .020, .006), 'goma')
        r = np.random.default_rng(5); L = []; nf = 9 if alta else 6     # mechón de la frente
        for i in range(nf): u = (i + .5) / nf * 2 - 1; t0 = u * .42; b = K.pt(np.array([t0]), np.array([borde(t0) + .008]), -.022)[0]; la = .040 * (1 - .45 * abs(u)) + r.uniform(-.004, .006); L.append(pelo_mechon(b, b + [u * .006 + .004, -la * .5, -.017], b + [u * .02 + .012, -la, -.006], .0135, .006, 7 if alta else 4, 6 if alta else 4, [0, .3, -1]))
        g['pelo'] = E.join(L); return g
    def atlas(n):
        C = np.zeros((n, n, 3)); R = np.full((n, n), .6); v, u = np.mgrid[0:n, 0:n]; u = (u + .5) / n; v = (v + .5) / n
        def put(k, f, rg): x, y, w, h = E.TILE[k]; m = (slice(int(round(y * n)), int(round((y + h) * n))), slice(int(round(x * n)), int(round((x + w) * n)))); C[m] = f((u[m] - x) / w, (v[m] - y) / h); R[m] = rg
        def shell(a, t): th = a * 2 * np.pi - np.pi; yb = borde(th); L1 = 1.25 * K.b; q = t * (L1 + K.yc - yb); y = np.where(q < L1, K.yc + K.b * np.cos(np.clip(q / L1, 0, 1) * np.pi / 2), K.yc - (q - L1)); return cap(K.pt(th, np.minimum(y, K.yc + K.b * .9999)), th, t)
        def tapa(a, b): x, z = (a - .5) * 2 * K.RT, (b - .5) * 2 * K.RT + K.z0; f = np.where(z < K.z0, K.cf, K.cb); th = np.arctan2(x / K.a, -(z - K.z0) / f); k = np.clip(np.hypot(x / K.a, (z - K.z0) / f), 0, .999); y = K.yc + K.b * (1 - k ** K.n) ** (1 / K.n); L1 = 1.25 * K.b; t = np.arccos((y - K.yc) / K.b) / (np.pi / 2) * L1 / (L1 + K.yc - borde(th)); return cap(np.stack([x, y, z], -1), th, t)
        def cap(p, th, t):
            x = np.abs(p[..., 0]); c = hx('#1f1830') * np.ones((*x.shape, 1)); c = mix(c, hx('#3a2a63'), .8 * ss(1.80, 1.66, p[..., 1])); c = mix(c, hx('#5f1fa8'), ss(.0165, .0150, x) * ss(-.02, .0, t)); c = mix(c, hx('#0e0b16'), ss(.0055, .0045, np.abs(x - .0205)))
            q = p[..., 2] * .92 + (p[..., 1] - (ey + .02)) * .55; s_ = -p[..., 2] * .5 + (p[..., 1] - (ey + .02))     # tres zarpazos en cada costado
            for i, (o, la) in enumerate(((-.034, .048), (0, .064), (.034, .046))): e = np.abs(q - o - .02 - .25 * s_ ** 2 * 8 * .5); an = .0085 * np.clip(1 - (s_ / la) ** 2, 0, 1) ** .7; c = mix(c, hx('#8a2fd0'), ss(.0012, -.0002, e - an) * (np.abs(s_) < la) * (x > .09))
            return mix(c, hx('#08060c'), vent(th, t) ** .5)
        put('casco', shell, .30); put('piel', tapa, .30); fib = lambda a, b, s: .90 + .10 * np.sin(a * 6.283 * s) * np.sin(b * 6.283 * s); pl = lambda h: (lambda a, b: hx(h) * np.ones((*a.shape, 1)))
        put('tela', lambda a, b: hx('#241c3a') * fib(a, b, 24)[..., None], .85); put('cinta', lambda a, b: mix(hx('#120e1a') * fib(a, b, 20)[..., None], hx('#5f1fa8'), ss(.16, .14, np.abs((b - .5) + .25 * (np.abs(a - .5) - .25)))), .7)
        def lente(a, b): c = mix(hx('#a02fd8') * np.ones((*a.shape, 1)), hx('#4a1fb0'), ss(.1, .95, b)); c = mix(c, hx('#ffd9ff'), .7 * ss(.05, .0, np.abs(b - .22 - .10 * a) - .035) * ss(.05, .3, a)); return mix(c, hx('#1c0a4a'), .6 * ss(.85, 1, np.hypot((a - .5) * 2, (b - .5) * 2) ** 2 / 1.3))
        put('lente', lente, .08); put('goma', pl('#14111c'), .45); put('metal', pl('#b4bac2'), .35); put('claro', pl('#4c1a8c'), .5); put('pelo', lambda a, b: mix(hx('#d8661f'), hx('#8a3208'), .5 * (np.sin(a * 26) * .5 + .5) + .3 * ss(.5, 0, b)), .7); return C, R
    m = hocico(c.N, ey); i = np.nonzero((np.abs(m[:, 0]) < .012) & (m[:, 2] < -.10) & (m[:, 1] < ey - .13) & (m[:, 1] > ey - .24))[0]; men = m[i[np.argmin(m[i, 1] + .6 * m[i, 2])]]; i = np.nonzero((np.abs(m[:, 0]) < .01) & (m[:, 1] > ey - .12) & (m[:, 1] < ey - .02))[0]; na = m[i[np.argmin(m[i, 2])]]; print('menton', men, 'nariz', na)
    def piel(z):
        P, N = z['P'], z['N']; x, y, zz = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x); n = z['noise']; fl = np.stack([x * 1.0, y * .35, zz * .30], -1)
        hebra = np.clip(.5 + .85 * n(fl, 520, 3), 0, 1); mancha = np.clip(.5 + .6 * n(P, 45, 9), 0, 1); C = mix(hx('#b84a12') * np.ones((*x.shape, 1)), hx('#6f2506'), .60 * hebra); C = mix(C, hx('#cf6a24'), .25 * mancha)
        fr = ss(-.10, -.16, zz); b = n(fl, 300, 6) * .010; ly = ey - .060 - .012 * ss(.02, .06, ax) + .045 * ss(.085, .125, ax)    # blanco: hocico por los lados, mejillas y garganta
        w = np.maximum(ss(ly + .009, ly - .009, y + b) * ss(.012, .024, ax + b), ss(na[1] - .012, na[1] - .024, y + b)); W = mix(hx('#cfc4b4') * np.ones((*x.shape, 1)), hx('#8d7f70'), .62 * hebra); C = mix(C, W, w)
        C = mix(C, hx('#5a2208'), .55 * ss(.030, .008, ax) * ss(ey + .02, ey - .02, y) * ss(na[1] - .01, na[1] + .02, y) * fr * (1 - w))     # lomo del hocico más oscuro
        for e, (B, U_, L_) in zip(z['eye'], z['ab']):    # antifaz oscuro alrededor del ojo, con punta hacia la nariz y hacia afuera
            d = P - e; r = np.linalg.norm(d, axis=-1) / er; sg = np.sign(e[0]); k = r + .22 * (np.abs(d[..., 0]) / er) * 0 - .35 * ss(.2, 1.2, -sg * d[..., 0] / er) * ss(.3, -.6, d[..., 1] / er); C = mix(C, hx('#2a1008'), .92 * ss(1.30, 1.10, k) * (d[..., 2] < 0))
        cx = x - .052 - (y - ey) * .16; ci = ss(.0032, .0014, np.abs(cx + .0010 * np.sin(y * 900))) * ss(ey + .078, ey + .066, y) * ss(ey - .072, ey - .060, y) * (zz < -.05); C = mix(C, hx('#5a1a14'), .8 * ss(.0085, .003, np.abs(cx)) * ss(ey + .080, ey + .066, y) * ss(ey - .076, ey - .060, y) * (zz < -.05)); C = mix(C, hx('#d9a596'), .95 * ci)     # cicatriz que cruza el ojo izquierdo
        nz = np.sqrt((x / .034) ** 2 + ((y - na[1] - .003) / .024) ** 2 + ((zz - na[2]) / .040) ** 2); nn = ss(1.05, .93, nz); C = mix(C, hx('#16100f'), nn); R = .82 - .50 * nn
        C = mix(C, hx('#2b1512'), .90 * ss(.34, .55, z['lip'])); C = mix(C, hx('#170a09'), .8 * ss(.55, .25, z['ao']) * ss(.15, .4, z['lip'])); C[z['isl']] = hx('#8a2c33'); R[z['isl']] = .95; return parpado_col(C, z, '#120806', '#2a1008'), R
    def oreja(u, v):   # u<.5 afuera, u>.5 adentro
        k = np.sin(u * 160 + 4 * np.sin(v * 9)) * .5 + .5; af = mix(mix(hx('#d8651f') * np.ones((*u.shape, 1)), hx('#a9430f'), .5 * k), hx('#1a0f0d'), ss(.52, .74, v + .05 * k)); q = np.abs((u - .75) * 4); de = mix(hx('#8f4a3c') * np.ones((*u.shape, 1)), hx('#d99a86'), ss(.15, .62, q)); de = mix(de, hx('#e07a30'), ss(.70, .84, q)); de = mix(de, hx('#5a2a20'), .25 * k); return np.where((u < .5)[..., None], af, mix(de, hx('#1a0f0d'), ss(.80, .95, v)))
    def extra(fuera, frente, ft, pega):
        out = []; r = np.random.default_rng(3); na_, nb = (15, 11) if alta else (8, 6)
        for s in (1, -1):      # orejas: hoja curva con hueco adelante, salen por el casco con un anillo
            th = s * 1.02; yb = K.yc + K.b * .80; base = K.pt(np.array([th * 1.15]), np.array([yb]))[0] * [1, 1, 1] + [0, -.012, .012]; up = np.array([s * .34, 1, .10]); up /= np.linalg.norm(up); fw = np.array([s * .30, .05, -1]); fw -= up * (fw @ up); fw /= np.linalg.norm(fw); sd = np.cross(up, fw)
            H, W0 = .158, .056; t = np.linspace(0, 1, nb); a = np.linspace(0, 2 * np.pi, na_ * 2 - 1); w = W0 * (1 - t ** 2.1) ** .85 * (1 + .22 * np.sin(np.pi * t)); w[-1] = .001; Pz = []
            for ti, wi in zip(t, w): ca, sa = np.cos(a), np.sin(a); f = np.where(sa > 0, -.30 * np.sin(np.pi * np.clip(ti + .12, 0, 1)) * np.abs(sa) ** 1.5, sa * .52); Pz.append(base + up * H * ti + sd * s * (wi * ca)[:, None] + fw * (wi * f + .012 * np.sin(np.pi * ti))[:, None] - fw * (.03 * ti ** 2))
            Pz = np.array(Pz); ua = np.where(a <= np.pi, .5 + a / np.pi * .5, .5 - (a - np.pi) / np.pi * .5); g = E.grid(Pz, ft('oreja', np.broadcast_to(ua[None], Pz.shape[:2]).ravel(), np.broadcast_to(t[:, None], Pz.shape[:2]).ravel()).reshape(*Pz.shape[:2], 2)); A = [g]
            an = E.tube(Pz[0][:-1][list(range(0, len(a) - 1)) + [0]] * 1.0 + up * .010 + (Pz[0][:-1][list(range(0, len(a) - 1)) + [0]] - base) * .06, .0062, .0062, up, 'cinta', 6 if alta else 5, False); d = an['UV'] * 0; an['UV'] = ft('hebilla', d[:, 0] + .5, d[:, 1] + .5)
            for j in range(5 if alta else 3): q = (j - (2 if alta else 1)) / (2 if alta else 1); b = base + up * .016 + sd * q * .028 + fw * .004; A.append(pieza_ft(pelo_mechon(b, b + up * .030 + fw * .012 + sd * q * .004, b + up * (.066 - .014 * abs(q)) + sd * q * .002, .0085, .004, 6 if alta else 4, 5 if alta else 4, fw), 'claro', ft, 'pelo'))
            e = E.join(A); R_ = lambda ax_, ang: (lambda q: q * np.cos(ang) + np.cross(ax_, q) * np.sin(ang) + ax_ * (q @ ax_)[:, None] * (1 - np.cos(ang))); q = e['P'] - base; k = ss(0, .05, q @ up)[:, None]; out.append((e, {'eb': (R_(sd * 1.0, .62 * (1 if (np.cross(sd, up) @ fw) < 0 else -1))(q) - q) * k + (sd * 0), 'ew' + ('R' if s > 0 else 'L'): (R_(up, -.5 * s)(q) - q) * k})); out.append((an, {}))
            L = []       # melena de las mejillas, blanca con base naranja
            for f in range(2 if alta else 1):
                for i in range(7 if alta else 5): u_ = i / (6 if alta else 4); y = ey - .055 - .100 * u_; x = s * (.128 - .030 * u_ ** 1.5 - .010 * f); zz = -.105 - .022 * u_ - .012 * f; y += r.uniform(-.006, .006); zz += r.uniform(-.007, .007); b = fuera(np.array([x, y, zz]), -.002); la = r.uniform(.034, .062) * (1 - .15 * u_); ka = r.uniform(.45, .95); L.append(pelo_mechon(b, b + [s * la * .50, -la * .30, -.006], b + [s * la * ka, -la * r.uniform(.75, 1.05), r.uniform(-.006, .012)], .0150, .0075, 6 if alta else 4, 6 if alta else 4, [s * .5, .5, -.6]))
            me = pieza_ft(E.join(L), 'claro', ft, 'pelo'); out.append((me, {k: v * .8 for k, v in pega(me['P']).items()}))
            co = E.tube(np.array([[s * .0195, 0, 0], [s * .0197, -.010, -.001], [s * .0190, -.0235, .0015]]) + dien, .0050, .0050, [0, 0, -1], 'claro', 6, True, (0, 1), [1, .8, .06]); co['UV'] = ft('diente', np.full(len(co['P']), .5), np.full(len(co['P']), .3)); out.append((co, {}))
        return out
    def cejas(frente, ft):
        out = []
        for s in (1, -1):
            n = 15 if alta else 8; u = np.linspace(0, 1, n); x = s * (.020 + .080 * u); y = ey + .029 + .042 * u - .014 * u ** 3; h = [frente(a, b) for a, b in zip(x, y)]; p = np.array([k[0] for k in h]); nn = np.array([k[1] for k in h]); nn = (nn + nn.mean(0)) / 2; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            out.append(pieza_ft(E.tube(p + nn * .0015, 0.0125, .0085, nn, 'pelo', 8 if alta else 6, True, (0, 1), np.clip(np.sin(np.clip(u * .80 + .17, 0, 1) * np.pi), .10, 1) ** .6), 'pelo', ft, 'pelo'))
        return out
    def correa(fuera, ft):
        a = K.pt(np.array([1.12]), np.array([ey - .112]), -.010)[0]; T, p, o = correa_base(fuera, ft, a, [0, men[1] - .004, men[2] + .070], .0080); i = len(p) // 2; return [T, pieza_ft(E.tube(p[i - 4:i + 5] + o[i - 4:i + 5] * .0015, .0125, .0050, o[i - 4:i + 5], 'cinta', 8, True, (0, 1), [.55, .85, .97, 1, 1, 1, .97, .85, .55]), 'hebilla', ft, 'cinta')]
    ud = hocico(c.N, ey)[idx('helper-upper-teeth')]; q_ = np.abs(ud[:, 0] - .0195) < .008; dien = np.array([0, ud[q_, 1].min() + .0045, ud[q_, 2].min() - .0002])
    ST = dict(corte=1.50, cuello=.118, tapado=lambda p: p[1] > float(borde(np.arctan2(p[0], -p[2] + .01))) + .045 or (abs(p[0]) > .150 and p[2] > -.10) or (p[2] > -.02 and p[1] > ey - .115), post=lambda P, k=None: hocico(P, ey), equipo=equipo, atlas=atlas, piel=piel, cejas=cejas, correa=correa, extra=extra, menton=men, oreja=oreja, mas=['eb', 'ewR', 'ewL'],
        ojo=ojo_tex('#ffc21a', '#d9480a', '#2a0d02', .42, .50, raya=True, esc='#e9dfc4'), cinta='#2a1050', pelo='#3b1a0c', sombra=[.50, .30, .22], dientes={'helper-upper-teeth': [0, -.002, 0], 'helper-lower-teeth': [0, -.013, .006]}, pest=.8)
    ST['fino'] = lambda q: (np.abs(q[:, 0]) < .062) & (q[:, 2] < -.12) & (q[:, 1] > men[1] + .028) & (q[:, 1] < ey); ST['to'] = lambda P, f: np.stack([0 * P[:, 0], .006 - .044 * ss(.45, 1, 1 - f[:, 2]), -.088 * ss(.0, 1, 1 - f[:, 2])], -1); return ST
