"""Texturas de piel, ojo, barba y cejas. python pinta.py a"""
import sys, os, numpy as np, cfg
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, distance_transform_edt
ID = sys.argv[1]; C = cfg.P[ID]; D = np.load(f'build/{ID}.npz'); TX = int(os.environ.get('TX', 2048)); rng = np.random.default_rng({'a': 3, 'b': 5, 'c': 8, 'd': 12, 'e': 17}[ID])
T, L, UV, N, ao, lip, P = D['T'], D['L'], D['UV'], D['N'], D['ao'], D['lip'], D['S_base']; NT, MOU, MW, CH, EY = D['NT'], D['MOU'], float(D['MW']), D['CH'], D['eyes']
# ---- ráster en UV de posición, normal, ao, labio
AT = np.c_[P, N, ao, lip]; buf = np.zeros((TX, TX, AT.shape[1]), np.float32); cov = np.zeros((TX, TX), bool)
uvp = UV[L] * TX; uvp[..., 1] = TX - uvp[..., 1]
for t in range(len(T)):
    a, b, c = uvp[t]; x0, y0 = np.floor(uvp[t].min(0) - 1).astype(int); x1, y1 = np.ceil(uvp[t].max(0) + 1).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, TX - 1), min(y1, TX - 1)
    det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(det) < 1e-9 or x1 < x0 or y1 < y0: continue
    xx, yy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
    w0 = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / det; w1 = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / det; w2 = 1 - w0 - w1
    m = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
    if not m.any(): continue
    ys, xs = np.nonzero(m); w = np.stack([w0[m], w1[m], w2[m]], 1)
    buf[ys + y0, xs + x0] = w @ AT[T[t]]; cov[ys + y0, xs + x0] = True
idx = distance_transform_edt(~cov, return_distances=False, return_indices=True); buf = buf[idx[0], idx[1]]   # dilata los bordes
X, Y, ZZ = buf[..., 0], buf[..., 1], buf[..., 2]; NX, NY, NZ = buf[..., 3], buf[..., 4], buf[..., 5]; AO, LP = buf[..., 6], buf[..., 7]
front = np.clip((-NZ - .05) / .35, 0, 1)
g = lambda cx, cy, sx, sy: np.exp(-((X - cx) / sx) ** 2 - ((Y - cy) / sy) ** 2)
gs = lambda cx, cy, sx, sy: g(cx, cy, sx, sy) + g(-cx, cy, sx, sy)
def noise(sig, k): n = gaussian_filter(rng.normal(size=(TX, TX)).astype(np.float32), sig * TX / 2048, mode='wrap'); return n / n.std() * k
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
col = np.ones((TX, TX, 3), np.float32) * np.array(C['piel'], np.float32) / 255
mul = lambda c, k: col.__imul__(1 - k[..., None] * (1 - np.array(c, np.float32)))
def mix(c, k):
    global col; k = np.clip(k, 0, 1)[..., None]; col = col * (1 - k) + np.array(c, np.float32) / 255 * k
r = C['rubor']; ey, ex = EY[0][1], abs(EY[0][0])
mul((1.0, .70, .66), r * .75 * gs(.040, ey - .040, .022, .017) * front)      # mejillas
mul((1.0, .72, .68), r * .75 * g(0, NT[1], .013, .013) * front)              # nariz
mul((1.0, .80, .76), r * .5 * g(0, CH[1] + .012, .02, .012))
mul((.96, .74, .70), r * 1.0 * np.clip((np.abs(X) - .082) / .012, 0, 1))       # orejas
mul((.90, .80, .80), .45 * gs(ex, ey - .013, .017, .006) * front)             # ojeras suaves
mul((.93, .84, .80), .55 * gs(ex, ey + .010, .020, .007) * front)             # párpado
if ID == 'b': mul((.90, .80, .74), .55 * front * ss(.02, .045, np.abs(Y - ey - .004)) * ss(1.24, 1.27, Y))  # bronceado con la marca de las antiparras
col *= (1 + noise(26, .016) + noise(7, .012) + noise(1.3, .012))[..., None]; col[..., 0] *= 1 + noise(15, .008)
# ---- pecas
if C['pecas']:
    im = Image.new('L', (TX, TX)); dr = ImageDraw.Draw(im); w = (gs(.034, ey - .030, .026, .014) + .8 * g(0, ey - .025, .02, .012) + .15 * front) * front * (Y < ey + .01) * cov
    pr = w.ravel() / w.sum(); k = rng.choice(pr.size, C['pecas'], p=pr)
    for q in k:
        yy, xx = divmod(q, TX); rr = rng.uniform(1.2, 3.4) * TX / 2048; dr.ellipse([xx - rr, yy - rr * rng.uniform(.7, 1.1), xx + rr, yy + rr], fill=int(rng.uniform(110, 220)))
    fk = np.asarray(im.filter(ImageFilter.GaussianBlur(.9 * TX / 2048)), np.float32) / 255; mix(np.array(C['piel']) * np.array([.66, .50, .42]), fk * 1.0)
# ---- proyección frontal: cejas y barba como pelos dibujados
SC = 9000; W_, H_ = 2200, 2700; X0, Y1 = -W_ / 2 / SC, 1.445
pt = lambda x, y: ((x - X0) * SC, (Y1 - y) * SC)
def samp(im):
    a = np.asarray(im, np.float32) / 255; u = np.clip((X - X0) * SC, 0, W_ - 1.01); v = np.clip((Y1 - Y) * SC, 0, H_ - 1.01); i, j = u.astype(int), v.astype(int); fu, fv = u - i, v - j
    return (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fv) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fv
br = Image.new('L', (W_, H_)); bd = ImageDraw.Draw(br); sh = Image.new('L', (W_, H_)); sd = ImageDraw.Draw(sh)
ck = C['ceja']; by = ey + .0262
def cejac(t): return by + .0055 * np.sin(np.clip(t, 0, 1) * 2.35) - .0035 * max(0, t - .7) * 2.2     # arco
for sg in (-1, 1):
    pts = []
    for t in np.linspace(0, 1, 40):
        th = (.0042 * ck) * (1 - .75 * t ** 1.8) * (0.55 + .45 * min(1, t / .12)); pts.append((sg * (.0115 + .040 * t), cejac(t), th))
    sd.polygon([pt(x, y + h * .9) for x, y, h in pts] + [pt(x, y - h * .9) for x, y, h in pts[::-1]], fill=255)
    for _ in range(int(560 * ck ** .5)):
        t = rng.beta(1.05, 1.15); th = (.0042 * ck) * (1 - .75 * t ** 1.8) * (0.55 + .45 * min(1, t / .12)); o = rng.uniform(-1, 1); x, y = sg * (.0115 + .040 * t), cejac(t) + o * th
        an = np.radians(78 - 66 * min(1, t * 1.5) - o * 22 + rng.normal(0, 7)); ln = rng.uniform(.0045, .0075) * (1 - .3 * t); q = []
        for s in np.linspace(0, 1, 6): q.append(pt(x + sg * ln * s * np.cos(an - s * .5), y + ln * s * np.sin(an - s * .5)))
        bd.line(q, fill=int(rng.uniform(170, 255)), width=int(rng.choice([3, 4, 5])))
cej = samp(br.filter(ImageFilter.GaussianBlur(1.0))) * front; cejs = samp(sh.filter(ImageFilter.GaussianBlur(14))) * front
pel = np.array(C['pelo'], np.float32)
mix(pel * .7 + np.array(C['piel']) * .10, cejs * .60); mix(pel * .55, cej * .95)
# ---- labios
lk = ss(.16, .42, LP + noise(2.2, .012)); mix(np.array(C['labio'], np.float32) , lk * .80)
if ID == 'c': mix((172, 100, 94), lk * .55 * ss(0, .006, MOU[1] - Y))        # labio de abajo más claro
col *= (1 - .10 * lk * (np.sin(X * 5200 + noise(9, 1.2)) * .5 + .5))[..., None]
# ---- barba (máscara en 3D): mandíbula, bigote y mentón, libre bajo el labio
ax = np.abs(X); jaw = ss(-.004, .016, (MOU[1] + .004 + np.clip(ax - .030, 0, .06) * 1.05) - Y) * ss(CH[1] - .034, CH[1] - .012, Y)     # línea de la mejilla y cuello
cheek = 1 - ss(.0, .012, np.clip(.052 - ax, 0, 1) * (Y > MOU[1] - .002) - .0) * 0
mus = ss(0, .003, Y - MOU[1] - .0045 + 0) * ss(0, .004, MOU[1] + .0165 - .10 * ax - Y) * ss(0, .006, MW + .012 - ax)
lados = ss(0, .006, ax - MW - .002) * ss(-.004, .016, MOU[1] + .012 - Y + 1.05 * np.clip(ax - .034, 0, 1)) * ss(CH[1] - .034, CH[1] - .012, Y)
bm = np.maximum(np.maximum(mus, lados), jaw * ss(0, .004, MOU[1] - .0095 - Y)); bm *= 1 - lk; bm *= 1 - np.clip(g(0, MOU[1] - .0125, .012, .0022), 0, 1) * .0
bm *= ss(-.075, -.10, ZZ) * (ax < .1); bm = np.clip(bm, 0, 1)
bm[int(TX * .853):] = 0
if C.get('chiva'):
    yc, hh = (MOU[1] - .0135 + CH[1] - .002) / 2, (MOU[1] - .0135 - CH[1] + .010) / 2; el = (ax / .0205) ** 2.4 + (np.abs(Y - yc) / hh) ** 2.4; borde = noise(5, .05) + noise(1.5, .06)
    mu2 = ss(.0025, .0055, Y - MOU[1] - .004) * ss(0, .005, MOU[1] + .0185 - .16 * ax - Y) * ss(0, .007, MW + .010 - ax + borde * .02) * ss(-.001, .003, np.abs(X) - .0008)
    bm = np.clip(np.maximum(mu2, ss(1.12, .72, el + borde)) * (1 - lk), 0, 1) * ss(-.075, -.10, ZZ); bm[int(TX * .853):] = 0
if C.get('sombra'): mix(pel * .55 + np.array(C['piel']) * .18, bm * C['sombra'] * np.clip(.48 + noise(.9, .42), 0, 1))
if C['barba']: mix(pel * .8 + np.array(C['piel']) * .20, bm * ((.62 if C.get('chiva') else .80) + noise(1.0, .10)))
elif C.get('sombra'): pass
elif ID == 'a': mix(np.array(C['piel']) * np.array([.86, .84, .86]), bm * .16)
else: mix(np.array(C['piel']) * .62, bm * .22 * (1 + noise(1.0, .3)))
# ---- interior de boca y fosas
dark = ss(.42, .10, AO); inb = dark * (Y < NT[1] + .02) * (np.abs(X) < .04); mix((70, 22, 22), inb * .95); mix((44, 13, 13), ss(MOU[2] + .010, MOU[2] + .016, ZZ) * ss(MW + .003, MW - .002, np.abs(X)) * (AO < .62) * (Y > CH[1] + .004) * (Y < NT[1] + .02) * (ZZ < MOU[2] + .16)); col *= (.62 + .38 * ss(0, .8, AO) )[..., None]
lagr = np.zeros_like(X)
for e in EY: lagr += np.exp(-(((X - np.sign(e[0]) * (ex - .0165)) / .0022) ** 2 + ((Y - ey + .0012) / .0022) ** 2))
mix((196, 110, 100), lagr * .6 * front)
u0, u1 = [int(q * TX) for q in D['BOCA']]; col[int(TX * .853):, u0:u1] = np.array([.115, .035, .035])
pc = ss(-.075, -.040, ZZ) * ss(1.262, 1.285, Y + noise(3, .003)) * (AO > -1); pc = np.maximum(pc, ss(ey + .075, ey + .085, Y)); mix(pel * .62, pc * (.93 + noise(1.2, .05)))   # cuero cabelludo con pelo (nuca)
os.makedirs('tex', exist_ok=True); Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(f'tex/{ID}_piel.png')
# ---- normal: poros, arruguitas del labio y pelos de ceja
h = noise(1.6, 1.0) * .55 + noise(4, .5) * (1 - lk) + lk * np.sin(X * 5200 + noise(9, 1.2)) * 1.2 + cej * 1.2 + bm * C['barba'] * noise(.9, 1.4); h = gaussian_filter(h, .8)
gx = np.gradient(h, axis=1); gy = np.gradient(h, axis=0); k = .16; n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).resize((TX // 2, TX // 2), Image.LANCZOS).save(f'tex/{ID}_nor.png')
Image.fromarray((bm * 255).astype(np.uint8)).save(f'tex/{ID}_bm.png')
# ---- ojo (proyección frontal, r = 1 en el ecuador)
n_ = 768; yy, xx = np.mgrid[0:n_, 0:n_]; xx = (xx + .5) / n_ * 2 - 1; yy = 1 - (yy + .5) / n_ * 2; rr = np.hypot(xx, yy); an = np.arctan2(yy, xx)
iris = np.array(C['iris'], np.float32) / 255; e = np.ones((n_, n_, 3), np.float32) * np.array([.90, .875, .85]); e *= (1 - .22 * ss(.55, 1.0, rr))[..., None]; e[..., 1:] *= (1 - .10 * ss(.5, .95, rr))[..., None]
nr = 260; fib = rng.normal(size=nr); fib = np.interp((an + np.pi) / 2 / np.pi * nr, np.arange(nr), gaussian_filter(fib, .8, mode='wrap')); RI, RP = .46, .185
ic = iris * (1.05 + .22 * fib)[..., None] * (1 + .55 * ss(RI * .95, RP * 1.1, rr))[..., None]; ic = ic * (1 - .72 * ss(RI * .80, RI * 1.0, rr))[..., None]; ic *= (1 - .30 * ss(-.05, .45, yy))[..., None]
k = ss(RI + .025, RI - .02, rr)[..., None]; e = e * (1 - k) + np.clip(ic, 0, 1) * k; k = ss(RP + .02, RP - .02, rr)[..., None]; e = e * (1 - k) + .012 * k
k = ss(.055, .03, np.hypot(xx + .13, yy - .15))[..., None]; e = e * (1 - k) + .95 * k
Image.fromarray((np.clip(e, 0, 1) * 255).astype(np.uint8)).save(f'tex/{ID}_ojo.png'); print(ID, 'pintado')
