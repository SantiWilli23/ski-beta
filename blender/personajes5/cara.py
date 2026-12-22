"""Forma de la cara: MakeHuman + estilo propio. shape(quien, expr) -> vértices en coordenadas del juego (m, mira a -Z)."""
import numpy as np, mh
V0, G = mh.base()
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
idx = lambda g: np.unique(np.concatenate([np.array(f) for f in G[g]]))
OJO = {'R': 'helper-r-eye', 'L': 'helper-l-eye'}
U = 'expression/units/caucasian/'
CFG = {
 'tomas': dict(macro={'macrodetails/caucasian-male-child': 1, 'macrodetails/universal-male-child-averagemuscle-averageweight': 1},
   cara={'head/head-round': .7, 'head/head-fat-incr': .3, 'cheek/{lr}-cheek-volume-incr': .8, 'nose/nose-point-up': .4, 'nose/nose-scale-vert-decr': .6, 'nose/nose-volume-incr': .5, 'eyes/{lr}-eye-bag-decr': 1.0,
         'eyes/{lr}-eye-scale-incr': .9, 'eyes/{lr}-eye-height1-incr': .8, 'eyes/{lr}-eye-height2-incr': 1.0, 'eyes/{lr}-eye-height3-incr': .8, 'chin/chin-width-decr': .25, 'chin/chin-height-decr': .1, 'mouth/mouth-angles-up': .5, 'mouth/mouth-lowerlip-volume-incr': .2,
         U + 'eye-{s}-opened-up': .45, U + 'mouth-corner-puller': .12}, liso=30,
   S=.205, ojoY=1.768, ancho=1.10, hondo=1.04, ojo=1.42, sep=.10),
 'zorro': dict(macro={'macrodetails/caucasian-male-young': .5, 'macrodetails/caucasian-male-child': .5, 'macrodetails/universal-male-child-averagemuscle-averageweight': .5, 'macrodetails/universal-male-young-averagemuscle-averageweight': .5},
   cara={'head/head-triangular': .4, 'cheek/{lr}-cheek-bones-incr': .5, 'eyes/{lr}-eye-scale-incr': .8, 'eyes/{lr}-eye-corner2-up': 1.0, 'eyes/{lr}-eye-corner1-down': .5, 'eyes/{lr}-eye-bag-decr': 1.0, 'eyes/{lr}-eye-height2-incr': .5, 'eyes/{lr}-eye-height3-incr': .4,
         'mouth/mouth-scale-horiz-incr': 1.0, 'mouth/mouth-lowerlip-volume-decr': .9, 'mouth/mouth-upperlip-volume-decr': .9, 'mouth/mouth-lowerlip-height-decr': .7, 'mouth/mouth-upperlip-height-decr': .7, 'mouth/mouth-angles-up': .4, 'nose/nose-scale-horiz-incr': .5, 'nose/nose-volume-incr': .8, 'nose/nose-hump-decr': .5, 'nose/nose-point-width-incr': .6, 'chin/chin-prominent-decr': .5,
         U + 'eye-{s}-opened-up': .2}, liso=30,
   S=.186, ojoY=1.785, ancho=1.08, hondo=1.0, ojo=1.32, sep=.12),
}
# expresiones: unidades de MakeHuman (se suman solas; cada una es un morph)
EX = {
 'op':   {'mouth-open': .95},
 'sm':   {'mouth-corner-puller': 1.05, 'mouth-upward-retraction': .5, 'cheek': 1, '~': 8, '*': 1.1, 'loR': .30, 'loL': .30},
 'sad':  {'mouth-depression': 1.0, 'mouth-compression': .25, '*': 1.5, '~': 1},
 'pk':   {'mouth-pursing': .9, 'mouth-protusion': .4, '*': 1.25},
 'gr':   {'mouth-parling': .9, 'mouth-retraction': .7, 'mouth-upward-retraction': .3},
 'sk':   {'mouth-elevation': .0, 'lado': 1},
 'bu':   {'eyebrows-{s}-up': 1.0, '*': 1.5},
 'bd':   {'eyebrows-{s}-down': 1.2, 'eyebrows-{s}-inner-up': -.5, '*': 1.25},
 'bw':   {'eyebrows-{s}-inner-up': 1.3, '*': 1.6},
 'hbR':  {'upR': .5}, 'hbL': {'upL': .5},
 'blR':  {'upR': 1.0, 'loR': 1.0}, 'blL': {'upL': 1.0, 'loL': 1.0},
 'sq':   {'upR': .16, 'upL': .16, 'loR': .9, 'loL': .9},
 'wi':   {'upR': -.22, 'upL': -.22, 'loR': -.35, 'loL': -.35},
}
class Cara:
    def __init__(s, q):
        s.C = C = CFG[q]; s.q = q; s.B = s.mhshape({}); P = s.B
        s.c0 = {k: (P[idx(g)].min(0) + P[idx(g)].max(0)) / 2 for k, g in OJO.items()}; s.r0 = np.ptp(P[idx(OJO['R'])][:, 0]) / 2
        s.mid = (s.c0['R'] + s.c0['L']) / 2
        s.eye = {k: s.warp(s.c0[k][None])[0] for k in OJO}; s.er = s.r0 * C['S'] * C['ojo'] * C['ancho'] ** .5
        s.D = 0; N = s.warp(P); s.D = s.abraza(s.liso(N)) - N; s.N = N + s.D; s.hueco()
    def liso(s, P):      # borra ojeras y arco de la frente (cara de niño): suaviza alrededor del ojo sin tocar el borde de los párpados, la nariz ni la boca
        n = s.C.get('liso', 0); Q = P.copy()
        if not n: return Q
        F = np.array(G['body']); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = np.unique(np.sort(E, 1), axis=0); dg = np.bincount(E.ravel(), minlength=len(P))
        w = np.zeros(len(P))
        for k in OJO: r = np.linalg.norm(P - s.eye[k], axis=1) / s.er; w = np.maximum(w, ss(1.12, 1.5, r) * (1 - ss(2.6, 3.4, r)))
        nz = np.linalg.norm((P - [0, s.C['ojoY'] - .065, -.24]) / [.045, .05, .06], axis=1); w *= ss(.8, 1.2, nz) * ss(s.C['ojoY'] - .12, s.C['ojoY'] - .085, P[:, 1])
        w[dg == 0] = 0
        for _ in range(n):
            A = np.zeros_like(Q); np.add.at(A, E[:, 0], Q[E[:, 1]]); np.add.at(A, E[:, 1], Q[E[:, 0]]); A /= np.maximum(dg, 1)[:, None]; Q += (A - Q) * (w * .6)[:, None]
        return Q
    def mhshape(s, e):
        V = V0.copy()
        for k, w in s.C['macro'].items(): mh.add(V, k, w)
        for k, w in s.C['cara'].items(): mh.both(V, k, w)
        for k, w in e.items(): mh.both(V, U + k, w)
        return V * np.array([-1., 1., -1.])
    def warp(s, P):
        C = s.C; Q = P.copy()
        for k in OJO:     # ojos más grandes y un poco más separados
            c = s.c0[k]; d = P - c; r = np.linalg.norm(d * np.array([1, 1, .8]), axis=1) / s.r0; w = 1 - ss(1.25, 3.0, r); Q += d * ((C['ojo'] - 1) * w)[:, None]; Q[:, 0] += np.sign(c[0]) * C['sep'] * s.r0 * w
        Q = (Q - s.mid) * C['S'] * np.array([C['ancho'], 1, C['hondo']])
        Q += np.array([0, C['ojoY'], -.135]); return Q
    def expr(s, e):   # unidades de MakeHuman + párpados propios ('up' cierre, 'lo' párpado de abajo, por lado) ; '*' = cuánto se exagera, '~' = suavizado del cambio
        e = dict(e); ex, sv, lid = e.pop('*', 1.0), e.pop('~', 0), {k: e.pop(k) for k in list(e) if k[:2] in ('up', 'lo') and k[2:] in 'RL'}
        ch, lado = e.pop('cheek', 0), e.pop('lado', 0)
        if lado: return s.N + (s.expr(EX['sm']) - s.N) * (ss(-.012, .030, s.N[:, 0]) * lado * 1.25)[:, None]
        d = s.warp(s.mhshape(e)) + s.D - s.N
        for _ in range(sv): d = d + (s.vec(d) - d) * .55
        if ch:
            for sg in (1, -1): q = s.N - np.array([sg * .088, s.C['ojoY'] - .070, -.175]); w = np.exp(-((q / [.036, .030, .06]) ** 2).sum(1)) * ch; d = d + np.array([sg * .002, .008, -.007]) * w[:, None]
        P = s.N + d * ex
        for k in 'RL':
            if lid.get('up' + k) or lid.get('lo' + k): P = s.parpado(P, k, lid.get('up' + k, 0), lid.get('lo' + k, 0))
        return P
    def vec(s, Q):
        if not hasattr(s, 'E_'): F = np.array(G['body']); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); s.E_ = np.unique(np.sort(E, 1), axis=0); s.dg_ = np.bincount(s.E_.ravel(), minlength=len(Q))
        A = np.zeros_like(Q); np.add.at(A, s.E_[:, 0], Q[s.E_[:, 1]]); np.add.at(A, s.E_[:, 1], Q[s.E_[:, 0]]); A /= np.maximum(s.dg_, 1)[:, None]; A[s.dg_ == 0] = Q[s.dg_ == 0]; return A
    def abraza(s, P):   # los párpados se apoyan en el ojo (radio 1,05)
        P = P.copy()
        for k in OJO: d = P - s.eye[k]; r = np.linalg.norm(d, axis=1) / s.er; m = (r < 1.75) & (d[:, 2] < 0) & (r > .5); r2 = np.where(r < 1.05, 1.05, 1.05 + (r - 1.05) * ss(1.0, 1.75, r)); r2 = np.where(d[:, 2] / s.er > -.25, np.maximum(r, r2), r2); P[m] = s.eye[k] + d[m] * (r2 / r)[m, None]
        return P
    def hueco(s):      # abertura de cada ojo: elevación del borde de arriba y de abajo según el azimut (rayos desde el centro del ojo)
        from mathutils.bvhtree import BVHTree; from mathutils import Vector
        b = BVHTree.FromPolygons([tuple(p) for p in s.N], G['body']); s.ab = {}
        for k in OJO:
            B = np.linspace(-1.5, 1.5, 61); al = np.linspace(-1.2, 1.2, 97); O = np.zeros((61, 97), bool)
            for i, be in enumerate(B):
                for j, a in enumerate(al): d = Vector((np.sin(be) * np.cos(a), np.sin(a), -np.cos(be) * np.cos(a))); h = b.ray_cast(Vector(s.eye[k]) + d * s.er * .9, d, s.er * 1.2); O[i, j] = h[0] is None
            j0 = 48; ok = O[:, j0 - 6:j0 + 7].any(1); up = np.full(61, np.nan); lo = up.copy()
            for i in np.nonzero(ok)[0]: q = al[O[i]]; up[i], lo[i] = q.max(), q.min()
            g = np.nonzero(ok)[0]; i0, i1 = g.min(), g.max(); m = np.isfinite(up); up = np.interp(B, B[m], up[m]); lo = np.interp(B, B[m], lo[m]); f = np.clip(np.minimum((B - B[i0]) / .12, (B[i1] - B) / .12), 0, 1) ** .5; mid = (up + lo) / 2; s.ab[k] = (B, mid + (up - mid) * f, mid + (lo - mid) * f)
    def parpado(s, P, k, cu, cl):
        d = P - s.eye[k]; r = np.linalg.norm(d, axis=1); m = (r < 2.6 * s.er) & (d[:, 2] < .15 * s.er); q = d[m]; rr = r[m]; B, U_, L_ = s.ab[k]; be = np.arctan2(q[:, 0], -q[:, 2]); a = np.arcsin(np.clip(q[:, 1] / rr, -1, 1)); eu, el = np.interp(be, B, U_), np.interp(be, B, L_); tg = el + .16 * (eu - el)
        lat = 1 - ss(1.35, 1.7, np.abs(be)); rad = 1 - ss(1.5, 2.5, rr / s.er); up = a > tg
        wu = (1 - ss(.08, .72, a - eu)) * lat * rad; wl = (1 - ss(.08, .7, el - a)) * lat * rad
        a2 = np.where(up, a - (eu - tg + .02) * cu * wu, a + (tg - el) * cl * wl); r2 = np.where(rr < 1.35 * s.er, np.maximum(rr, 1.05 * s.er), rr); out = P.copy(); ca = np.cos(a2); out[m] = s.eye[k] + np.stack([np.sin(be) * ca, np.sin(a2), -np.cos(be) * ca], -1) * r2[:, None]; return out
