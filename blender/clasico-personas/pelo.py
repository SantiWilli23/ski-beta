import numpy as np
def hacer(ID, C, rng, sobre, mechones, PP, D, bh):
    L = []; ey = D['eyes'][0][1]
    def mecha(p0, dirs, largo, r, lift0, lift1, n=8, tono=None):
        p = np.array(p0, float); pts = []
        for i in range(n):
            t = i / (n - 1); pts.append(sobre(p, lift0 + (lift1 - lift0) * t)); d = dirs(t); p = pts[-1] + np.array(d) / np.linalg.norm(d) * largo / (n - 1)
        L.append((np.array(pts), r, tono or rng.uniform(.8, 1.25)))
    if ID == 'a':     # chasquilla desordenada hacia un lado + patillas y nuca
        for _ in range(330):
            x = rng.uniform(-.080, .066); y = ey + .052 + rng.uniform(0, .010) - .16 * max(0, abs(x) - .05); s = .55 + .7 * rng.random(); la = rng.uniform(.020, .040) * (1 - .25 * abs(x) / .066); k = rng.normal(0, .25)
            mecha((x, y, -.2), lambda t, k=k, s=s: (s * (1 - .3 * t) + k, -1 + .55 * t, 0), la, rng.uniform(.0013, .0028), .003, rng.uniform(.005, .016))
    if ID == 'b':     # pelo corto peinado hacia atrás: apenas asoma
        for _ in range(110):
            x = rng.uniform(-.06, .06); mecha((x, ey + .054 + rng.uniform(0, .008), -.2), lambda t, k=rng.normal(0, .3): (k, -1, 0), rng.uniform(.008, .016), rng.uniform(.001, .0018), .002, .005, 5)
    if ID == 'c':     # rulos
        for _ in range(380):
            x = rng.uniform(-.076, .076); y = ey + .036 + .012 * (1 - (x / .076) ** 2) + rng.uniform(-.006, .018); R = rng.uniform(.0038, .0068); c = sobre((x, y, -.2), .005 + rng.uniform(0, .012)); ph = rng.uniform(0, 6.28); vu = rng.uniform(1.0, 1.7); ax = rng.normal(size=3) * .5 + np.array([0, .3, 1]); ax /= np.linalg.norm(ax); u = np.cross(ax, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
            tt = np.linspace(0, vu * 6.28, 13); L.append((np.array([c + (u * np.cos(ph + t) + v * np.sin(ph + t)) * R + ax * (t / 6.28 - vu / 2) * .003 for t in tt]), rng.uniform(.0011, .0017), rng.uniform(.8, 1.6)))
    for sg in (-1, 1):  # patillas
        for _ in range(170):
            z = rng.uniform(-.178, -.100) if ID != 'b' else rng.uniform(-.130, -.100); y = ey + rng.uniform(.012, .055); mecha((sg * .09, y, z), lambda t, k=rng.normal(.25, .25): (0, -1, k), rng.uniform(.020, .040) if z > -.150 else rng.uniform(.012, .022), rng.uniform(.0012, .0024), .002, {'a': .009, 'b': .004, 'c': .006, 'd': .008, 'e': .006}[ID] * rng.uniform(.5, 1), 6)
    if ID == 'e':     # chasquilla lisa, larga, partida a un lado
        for _ in range(240):
            x = rng.uniform(-.080, .072); y = ey + .052 + rng.uniform(0, .010) - .16 * max(0, abs(x) - .05); sg = 1 if x > -.030 else -1; la = rng.uniform(.024, .040) * (1.35 if abs(x) > .045 else 1)
            mecha((x, y, -.2), lambda t, k=rng.normal(0, .10), sg=sg: (sg * (.75 - .2 * t) + k, -1, 0), la, rng.uniform(.0014, .0026), .003, rng.uniform(.004, .010))
    if ID == 'd':     # melena rubia hasta los hombros, por los lados y por detrás, y un par de mechones en la frente
        for _ in range(70):
            x = rng.choice([-1, 1]) * rng.uniform(.030, .078); mecha((x, ey + .050 + rng.uniform(0, .008), -.2), lambda t, sg=np.sign(x), k=rng.normal(0, .15): (sg * (1.1 - .7 * t) + k, -1, 0), rng.uniform(.022, .050), rng.uniform(.0014, .0026), .003, rng.uniform(.006, .014))
        for _ in range(900):
            a = rng.uniform(-2.10, 2.10); y0 = ey + .040 + rng.uniform(-.006, .012); y1 = rng.uniform(1.165, 1.232) + .012 * (abs(a) > 1.5); ph = rng.uniform(0, 6.28); w = rng.uniform(.001, .0045); R0 = .076 + rng.uniform(0, .010); R1 = .082 + rng.uniform(0, .020); pts = []; da = rng.normal(0, .12); nn = 12
            for i in range(nn):
                t = i / (nn - 1); y = y0 + (y1 - y0) * t; aa = a + da * t + w * 7 * np.sin(ph + t * 5); r_ = R0 + (R1 - R0) * np.sin(min(1, t * 1.25) * 1.57) - .014 * max(0, t - .6) + w * np.cos(ph + t * 5); p = np.array([r_ * np.sin(aa), y, -.062 + r_ * 1.10 * np.cos(aa)])
                l, n, _i, d_ = C['ropa'].find_nearest(tuple(p))
                if l is not None:
                    l, n = np.array(l), np.array(n); fuera = l - np.array([0, l[1], -.10]); n = n if n @ fuera > 0 else -n; h = (p - l) @ n
                    if h < .004 and d_ < .05: p = p + n * (.004 + rng.uniform(0, .004) - h)
                pts.append(p)
            q = np.diff(np.array(pts), axis=0); q /= np.linalg.norm(q, axis=1, keepdims=True)
            if (q[1:] * q[:-1]).sum(1).min() < .75: continue
            L.append((np.array(pts), rng.uniform(.0014, .0027), rng.uniform(.62, 1.45)))
    for _ in range(620 if ID != 'd' else 0):  # nuca y detrás de las orejas
        a = rng.uniform(-1.25, 1.25); y = ey - rng.uniform(-.012, .088) + .02 * abs(a); L0 = {'a': .040, 'b': .020, 'c': .016, 'd': .040, 'e': .034}[ID] * rng.uniform(.6, 1.1)
        mecha((.10 * np.sin(a), y, -.07 + .10 * np.cos(a)), lambda t, k=rng.normal(0, .3): (k * np.cos(a), -1, .15), L0, rng.uniform(.0016, .0030), .002, {'a': .010, 'b': .004, 'c': .005, 'd': .008, 'e': .008}[ID] * rng.uniform(.5, 1), 5)
    mechones(L)
