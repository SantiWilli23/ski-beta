"""Casco, antiparras, correa y pelo: superficies paramétricas (sin Blender). Cada pieza -> dict(P, UV, T); UV en el atlas del equipo (ver TILE)."""
import numpy as np
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
# atlas del equipo: casco arriba (u = vuelta, v = de la punta al borde), azulejos abajo
TILE = dict(casco=(0, 0, 1, .5), tela=(0, .5, .25, .25), cinta=(.25, .5, .25, .25), lente=(.5, .5, .5, .25), goma=(0, .75, .125, .25), pelo=(.125, .75, .25, .25), metal=(.375, .75, .125, .125), claro=(.375, .875, .125, .125), oreja=(.5, .75, .25, .25), piel=(.75, .75, .25, .25))
def tuv(k, u, v, m=.012):
    x, y, w, h = TILE[k]; return np.c_[x + w * (m + np.clip(u, 0, 1) * (1 - 2 * m)), y + h * (m + np.clip(v, 0, 1) * (1 - 2 * m))]
def grid(P, UV, flip=False):   # P [n, m, 3]
    n, m = P.shape[:2]; i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel(); T = np.concatenate([np.c_[i, i + 1, i + m], np.c_[i + 1, i + m + 1, i + m]])
    if flip: T = T[:, ::-1]
    return dict(P=P.reshape(-1, 3), UV=UV.reshape(-1, 2), T=T)
def join(L):
    o = 0; P, U, T = [], [], []
    for m in L: P.append(m['P']); U.append(m['UV']); T.append(m['T'] + o); o += len(m['P'])
    return dict(P=np.concatenate(P), UV=np.concatenate(U), T=np.concatenate(T))
def tube(path, ra, rb, up, k, ns=8, cap=True, uvs=(0, 1), taper=None, vrep=1.0):
    """tubo de sección elíptica (ra a lo ancho, rb a lo alto = dirección `up` por punto)"""
    path = np.asarray(path, float); n = len(path); d = np.gradient(path, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    up = np.broadcast_to(np.asarray(up, float), path.shape); s = np.cross(d, up); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-12; u2 = np.cross(s, d)
    a = np.linspace(0, 2 * np.pi, ns + 1); tp = np.ones(n) if taper is None else np.asarray(taper); ra = np.broadcast_to(ra, n) * tp; rb = np.broadcast_to(rb, n) * tp
    P = path[:, None] + s[:, None] * (np.cos(a)[None, :, None] * ra[:, None, None]) + u2[:, None] * (np.sin(a)[None, :, None] * rb[:, None, None])
    u = np.broadcast_to(np.abs(np.linspace(-1, 1, ns + 1))[None], (n, ns + 1)); v = np.broadcast_to(np.linspace(uvs[0], uvs[1], n)[:, None], (n, ns + 1))
    g = grid(P, tuv(k, u.ravel(), v.ravel()).reshape(n, ns + 1, 2)); L = [g]
    if cap:
        for e, fl in ((0, True), (-1, False)):
            c = np.r_[path[e][None], P[e]]; T = np.array([[0, i + 1, i + 2] for i in range(ns)]); T = T[:, ::-1] if fl else T
            L.append(dict(P=c, UV=np.repeat(tuv(k, np.array([.5]), np.array([uvs[0 if e == 0 else 1]])), len(c), 0), T=T))
    return join(L)
def box(c, ax, half, k, bev=.25):   # caja con cantos redondeados (superelipsoide)
    n, m = 9, 13; ph = np.linspace(-np.pi / 2, np.pi / 2, n); th = np.linspace(0, 2 * np.pi, m); e = bev
    f = lambda x: np.sign(x) * np.abs(x) ** e; cp, sp = f(np.cos(ph)), f(np.sin(ph)); ct, st = f(np.cos(th)), f(np.sin(th))
    X = np.stack([np.outer(cp, ct), np.outer(cp, st), np.outer(sp, np.ones(m))], -1) * np.asarray(half); ax = np.asarray(ax, float); ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    U = np.stack(np.broadcast_arrays(np.linspace(0, 1, m)[None], np.linspace(0, 1, n)[:, None]), -1); return grid(X @ ax + np.asarray(c), tuv(k, U[..., 0].ravel(), U[..., 1].ravel()).reshape(n, m, 2), flip=True)
class Casco:
    """a = medio ancho, b = alto sobre yc, cf/cb = fondo adelante/atrás. borde(θ) = altura del borde de la carcasa; bajo(θ) = altura del borde de la almohadilla."""
    def __init__(s, a, b, cf, cb, yc, z0, borde, bajo, n=2.35, cae=.34, hc=.17):
        s.__dict__.update(a=a, b=b, cf=cf, cb=cb, yc=yc, z0=z0, borde=borde, bajo=bajo, n=n, cae=cae, hc=hc)
    def k(s, y, g=0):
        b = s.b + g; u = np.clip((y - s.yc) / b, 0, 1); d = np.clip(s.yc - y, 0, None) / s.hc
        return np.where(y >= s.yc, (1 - u ** s.n) ** (1 / s.n), 1 - s.cae * d ** 2)
    def pt(s, th, y, g=0.0):
        k = s.k(y, g); c = np.cos(th); return np.stack([(s.a + g) * k * np.sin(th), y, s.z0 - (np.where(c > 0, s.cf, s.cb) + g) * k * c], -1)
    def nrm(s, th, y, g=0.0):
        e = 1e-3; A = s.pt(th + e, y, g) - s.pt(th - e, y, g); y1 = np.minimum(y + e, s.yc + s.b + g - 1e-5); B = s.pt(th, y1, g) - s.pt(th, y1 - 2 * e, g); n = np.cross(B, A); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        o = s.pt(th, y, g) - np.array([0, s.yc, s.z0]); f = np.sign((n * o).sum(-1, keepdims=True)); return n * np.where(f == 0, 1, f)
    def carcasa(s, nt, ns, desp=None, grosor=.012):
        th = np.linspace(-np.pi, np.pi, nt + 1); t = np.linspace(0, 1, ns); yb = s.borde(th)
        # del polo al borde: ángulo en la cúpula y luego recto hacia abajo
        L1 = 1.25 * s.b; tot = L1 + (s.yc - yb); q = t[:, None] * tot[None]; y = np.where(q < L1, s.yc + s.b * np.cos(np.clip(q / L1, 0, 1) * np.pi / 2) ** 1.0, s.yc - (q - L1)); y = np.minimum(y, s.yc + s.b * .99999)
        TH = np.broadcast_to(th[None], y.shape); P = s.pt(TH, y); N = s.nrm(TH, y); N[0] = [0, 1, 0]
        if desp is not None: P = P + N * desp(TH, y, t[:, None])[..., None]
        U = np.stack([np.broadcast_to(((th + np.pi) / (2 * np.pi))[None], y.shape), np.broadcast_to(t[:, None], y.shape)], -1); uv = tuv('casco', U[..., 0].ravel(), U[..., 1].ravel(), .002).reshape(*y.shape, 2)
        j = max(2, int(np.argmin(np.abs(t - .40)))); s.RT = max(s.a, s.cf, s.cb) * 1.0; R0 = s.pt(TH, y); cp = tuv('piel', (R0[..., 0] / s.RT / 2 + .5).ravel(), ((R0[..., 2] - s.z0) / s.RT / 2 + .5).ravel(), .0).reshape(*y.shape, 2)
        L = [grid(P[:j + 1], cp[:j + 1]), grid(P[j:], uv[j:])]     # la tapa va con UV plana para que la franja no se estire en la punta
        # canto redondeado y cara de adentro
        yb2 = yb; Q = []; nb = N[-1]
        for f, dn in ((0, 0), (.25, .0045), (.55, .006), (.85, .004), (1, 0), (1, -.03)): Q.append(P[-1] - nb * grosor * f - np.array([0, dn, 0]))
        Q = np.array(Q); L.append(grid(Q, tuv('goma', np.broadcast_to(np.linspace(0, 1, len(Q))[:, None], Q.shape[:2]).ravel(), np.broadcast_to((np.linspace(0, 1, nt + 1))[None], Q.shape[:2]).ravel()).reshape(*Q.shape[:2], 2)))
        return join(L)
    def almohadilla(s, nt, ns, inf=.013, dentro=-.004, th0=.62):   # orejeras y nuca, de tela acolchada: salen de adentro de la carcasa
        out = []
        th = np.linspace(th0, 2 * np.pi - th0, nt); y0 = s.borde(np.where(th > np.pi, th - 2 * np.pi, th)) + .014; y1 = s.bajo(np.where(th > np.pi, th - 2 * np.pi, th)); u = np.linspace(0, 1, ns)
        Y = y0[None] + (y1 - y0)[None] * u[:, None]; TH = np.broadcast_to(th[None], Y.shape); pf = np.sin(np.clip(u, 0, 1) * np.pi * .92 + .1)[:, None] ** .7; ed = ss(0, .10, (th - th0) / (2 * np.pi - 2 * th0)) * ss(0, .10, (2 * np.pi - th0 - th) / (2 * np.pi - 2 * th0))
        acol = .0022 * np.abs(np.sin(TH * 13)) ** .5
        P = s.pt(TH, Y) + s.nrm(TH, Y) * (dentro + inf * pf * (.35 + .65 * ed[None]) + acol * pf - .008)[..., None]
        uv = tuv('tela', np.broadcast_to(((th - th0) / (2 * np.pi - 2 * th0) * 6 % 1)[None], Y.shape).ravel(), np.broadcast_to(u[:, None], Y.shape).ravel()).reshape(*Y.shape, 2); out.append(grid(P, uv))
        N = s.nrm(th, y1); Q = np.array([P[-1] - N * f - np.array([0, d, 0]) for f, d in ((0, 0), (.006, .004), (.014, .004), (.022, 0), (.026, -.03))]); out.append(grid(Q, tuv('tela', np.broadcast_to(((th - th0) / 5 * 6 % 1)[None], Q.shape[:2]).ravel(), np.full(Q.shape[:2], .96).ravel()).reshape(*Q.shape[:2], 2)))
        return join(out)
    def dirf(s, th): v = s.pt(np.array([0.0]), np.array([s.yc]))[0] - s.pt(np.array([th]), np.array([s.yc]))[0]; return v / np.linalg.norm(v)
    def faja(s, f_y, alto, th0, th1, n, g, k, rep=8, grosor=.003, m=5):   # cinta pegada a la carcasa
        th = np.linspace(th0, th1, n); w = np.where(th > np.pi, th - 2 * np.pi, th); yc = f_y(w); h = np.broadcast_to(alto, n); v = np.linspace(-1, 1, m); prof = grosor * np.sqrt(np.clip(1 - v ** 6, 0, 1))
        Y = yc[None] - v[:, None] * h[None]; TH = np.broadcast_to(th[None], Y.shape); P = s.pt(TH, Y) + s.nrm(TH, Y) * (g + prof - .0015)[:, None, None]; u = (np.linspace(0, 1, n) * rep) % 1.0001
        return grid(P, tuv(k, np.broadcast_to(u[None], Y.shape).ravel(), np.broadcast_to(((v + 1) / 2)[:, None], Y.shape).ravel()).reshape(*Y.shape, 2))
    def antiparra(s, yg, ancho, alto, nt, nv, lift=.022, nariz=.012, giro=0.0):
        """lente curva + marco + faldón de espuma, sobre la frente del casco. ancho en radianes."""
        def outline(a):   # superelipse con muesca de nariz
            c, d = np.cos(a), np.sin(a); e = .55; x = np.sign(c) * np.abs(c) ** e; y = np.sign(d) * np.abs(d) ** (e + .12); y = np.where(y < 0, y * (1 - nariz / alto * np.exp(-(x / .2) ** 2)), y); return x, y
        def at(x, y, g):
            th = x * ancho; Y = yg + y * alto + giro * np.abs(x) ** 2; return s.pt(th, Y) + s.nrm(th, Y) * np.broadcast_to(g, th.shape)[..., None]
        a = np.linspace(0, 2 * np.pi, nt + 1); x, y = outline(a); r = np.linspace(0, 1, nv)[:, None]
        X, Y = x[None] * r, y[None] * r; L = [grid(at(X, Y, lift + .006 * (1 - r ** 2) * np.ones_like(X)), tuv('lente', (X.ravel() + 1) / 2, (1 - Y.ravel()) / 2).reshape(*X.shape, 2))]
        pr = [(.985, .000), (1.0, .0045), (1.045, .006), (1.085, .002), (1.10, -.006), (1.085, -.013), (1.10, -.024)]; F = np.array([at(x * (1 + (q - 1) * .6), y * (1 + (q - 1) * 1.5), lift + d) for q, d in pr])
        L.append(grid(F, tuv('goma', np.broadcast_to(np.linspace(0, .9, len(pr))[:, None], F.shape[:2]).ravel(), np.broadcast_to((a / (2 * np.pi))[None], F.shape[:2]).ravel()).reshape(*F.shape[:2], 2)))
        return join(L)
