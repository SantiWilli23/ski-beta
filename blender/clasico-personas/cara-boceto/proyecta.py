import numpy as np, cv2, json
from scipy.spatial.transform import Rotation
from lib import *
foto = cv2.imread('cara_boceto.png'); p = np.load('cam.npy'); X = np.load('lm_x.npy'); res = np.load('lm_res.npy')
FOC, CX, CY = 5000.0, 440, 520
R = Rotation.from_rotvec(p[:3]).as_matrix() @ np.diag([-1., -1., 1.]); t = p[3:6]
def proj(Q): C = Q @ R.T + t; return C[:, :2] / C[:, 2:] * FOC + [CX, CY], C[:, 2]
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
# ---- deformacion suave (RBF gaussiana) para que ojos, nariz, boca, cejas y menton caigan donde estan en la foto
Z = proj(X)[1]; D = np.c_[res * (Z / FOC)[:, None], np.zeros(len(X))] @ R
for i in (22, 23): D[i] *= .3                                    # orejas: casi sin mover (van dentro del casco)
D = np.clip(D, -.009, .009)
for i in range(6): D[i] *= min(1, .0028 / (np.linalg.norm(D[i]) + 1e-9))   # ojos: poco, o el globo atraviesa el parpado
for i in range(6, 12): D[i] *= .45
for i in (19, 20): D[i] *= .25                                  # labios: si no, se cruzan y asoman los dientes
anc = np.array([(0, 1.47, -.12), (0, 1.40, -.02), (.09, 1.35, -.08), (-.09, 1.35, -.08), (0, 1.18, -.12), (.07, 1.22, -.08), (-.07, 1.22, -.08), (0, 1.445, -.19)])
Xa = np.r_[X, anc]; Da = np.r_[D, np.zeros((len(anc), 3))]; SIG = .024
K = np.exp(-((Xa[:, None] - Xa[None]) ** 2).sum(-1) / SIG ** 2); Wc = np.linalg.solve(K + np.eye(len(Xa)) * .12, Da)
def mueve(Q): k = np.exp(-((Q[:, None] - Xa[None]) ** 2).sum(-1) / SIG ** 2); return (k @ Wc) * ss(-.07, -.13, -(-Q[:, 2:3]) )[:, :] if False else (k @ Wc) * ss(.07, .13, -Q[:, 2:3])
def normales(P, F):
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; f = np.cross(b - a, c - a); n = np.zeros_like(P); [np.add.at(n, F[:, i], f) for i in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
# ---- mascara de la foto: cara, barba y oreja; sin casco, fondo ni cuello de la chaqueta
M = np.zeros(foto.shape[:2], np.uint8)
cv2.fillPoly(M, [np.array([(150,215),(250,175),(420,152),(640,156),(800,185),(835,300),(850,470),(825,600),(790,720),(745,880),(650,975),(520,1000),(380,955),(250,880),(160,780),(112,660),(70,610),(10,560),(10,330),(70,330),(95,380),(100,240)])], 255)
M = cv2.GaussianBlur(M, (0, 0), 14).astype(np.float32) / 255
# ojos: se tapan con piel (el globo del ojo tiene su propia textura)
E = np.zeros(foto.shape[:2], np.uint8)
for c, rx, ry, an in (((415, 343), 70, 30, 3), ((750, 356), 74, 30, -3)): cv2.ellipse(E, c, (rx, ry), an, 0, 360, 255, -1)
sin_ojos = cv2.inpaint(foto, E, 14, cv2.INPAINT_TELEA)
Eb = (cv2.GaussianBlur(E, (0, 0), 3).astype(np.float32) / 255)[..., None]
par = np.median(foto[285:300, 395:440].reshape(-1, 3), axis=0)[None, None]   # al pestañear se ve esta parte: piel de parpado, no la sombra de las pestañas
sin_ojos = sin_ojos * .15 + np.maximum(par, [86, 106, 158]) * .85
img = foto * (1 - Eb) + sin_ojos * Eb
# quitar parte de la luz horneada en la foto (el juego pone la suya)
lum = img.mean(2); suave = cv2.GaussianBlur(lum * M, (0, 0), 60) / (cv2.GaussianBlur(M, (0, 0), 60) + 1e-6); med = lum[M > .9].mean()
img = np.clip(img * np.clip((med / (suave + 1)) ** .45, .8, 1.3)[..., None], 0, 255).astype(np.float32)
for lv in ('u', 'b'):
    J, P, N, UV, F = carga(lv); tex = cv2.imread(f'w/{lv}_tex0.png').astype(np.float32); TX = tex.shape[0]
    d = mueve(P); es_ojo = (UV[:, 0] > .128) & (UV[:, 0] < .274) & (UV[:, 1] > .85)
    for sg in (-1, 1):   # cada globo se mueve entero
        m = es_ojo & (np.sign(P[:, 0]) == sg); cen = P[m].mean(0); borde = (~es_ojo) & (np.linalg.norm(P - (cen + [0, 0, -.012]), axis=1) < .017)
        d[m] = d[borde].mean(0) + [0, 0, .0007]
    masc = np.fromfile(f'w/{lv}_cuerpo__MASC.f32', np.float32)[:len(P)]
    # barba corta del boceto: a los lados no llega hasta atras y la mejilla queda limpia sobre la linea de la barba
    lado = ss(.04, .056, np.abs(P[:, 0])); delante = ss(-.106, -.124, P[:, 2]); patilla = ss(-.152, -.130, P[:, 2]); linea = np.maximum(ss(1.322, 1.296, P[:, 1]), patilla)
    masc2 = masc * (1 - lado + lado * delante * linea); masc2.astype(np.float32).tofile(f'w/{lv}_cuerpo__MASC_n.f32')
    P2 = P + d; piel = UV[:, 1] < .853
    # las normales originales se conservan y solo se les suma lo que giro la superficie (sin juntar labio de arriba con el de abajo)
    key = np.round(np.c_[P * 20000, N * 3]).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True)
    def nor(Q):
        n = normales(Q, F); acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, n); n = acc[inv]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    n0, n1_ = nor(P), nor(P2); sg_ = 1 if (n0 * N).sum(1)[piel].mean() > 0 else -1
    N2 = np.where(piel[:, None], N + sg_ * (n1_ - n0), N); N2 /= np.linalg.norm(N2, axis=1, keepdims=True) + 1e-9
    # z-buffer desde la camara de la foto
    uvc, zc = proj(P2); _, zbuf, _ = raster(uvc, zc, F, zc[:, None].astype(np.float32), foto.shape[1], foto.shape[0])
    Fs = F[piel[F].all(1)]
    buf, _, cov = raster(UV * TX, np.zeros(len(UV)), Fs, np.c_[P2, N2, masc2, masc, P], TX, TX)
    idx = cv2.distanceTransformWithLabels((~cov).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)[1]
    ys, xs = np.nonzero(cov); lut = np.zeros((idx.max() + 1, 2), int); lut[idx[ys, xs]] = np.c_[ys, xs]; buf = buf[lut[idx][..., 0], lut[idx][..., 1]]
    Q = buf[..., :3].reshape(-1, 3).astype(float); Nn = buf[..., 3:6].reshape(-1, 3).astype(float); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    ojo_cam = -R.T @ t
    def mira(Q_, N_):
        uv, z = proj(Q_); v = ojo_cam - Q_; v /= np.linalg.norm(v, axis=1, keepdims=True); fac = (N_ * v).sum(1)
        mx = uv[:, 0].astype(np.float32).reshape(TX, TX); my = uv[:, 1].astype(np.float32).reshape(TX, TX)
        col = cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); msk = cv2.remap(M, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        zb = cv2.remap(zbuf, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=1e9)
        vis = (z.reshape(TX, TX) < zb + .006).astype(np.float32); vis = cv2.GaussianBlur(vis, (0, 0), 3 * TX / 2048)
        return col, fac.reshape(TX, TX).astype(np.float32), ss(.18, .62, fac.reshape(TX, TX)) * msk * vis
    c1, f1, w1 = mira(Q, Nn); c2, f2, w2 = mira(Q * [-1, 1, 1], Nn * [-1, 1, 1])
    a = ss(-.22, .12, f1 - f2); a1, a2 = a * w1, (1 - a) * w2 + (1 - w1) * w2 * a
    conf = np.clip(a1 + a2, 0, 1).astype(np.float32); col = (c1 * a1[..., None] + c2 * a2[..., None]) / (a1 + a2 + 1e-6)[..., None]
    k_ = TX / 2048; G = lambda a_, r_: cv2.GaussianBlur(np.asarray(a_, np.float32), (0, 0), r_ * k_)
    Po = buf[..., 8:11].astype(np.float32); m2 = buf[..., 6].astype(np.float32); m0 = buf[..., 7].astype(np.float32)
    vv, uu = np.mgrid[0:TX, 0:TX].astype(np.float32) / TX
    conf *= ss(-.118, -.142, Po[..., 2]); conf[vv > .853] = 0; conf = G(conf, 7) * (vv < .853)
    # un poco menos de naranja y de azul en la barba: el juego ya pone luz fria
    gr = col.mean(2, keepdims=True); barba_f = ss(.1, .6, m0)[..., None]; col = gr + (col - gr) * (1 - .45 * barba_f - .12 * (1 - barba_f))
    # ---- zonas del atlas original
    V = tex.max(2); boca_in = (np.abs(uu - .5) < .075) & (np.abs(vv - .63) < .035)
    pelo = G((V < 100) & (m0 < .03) & (vv < .853) & ~((np.abs(uu - .5) < .3) & (vv > .2)), 5)
    # ---- piel donde la foto no llega: el color de la foto se extiende suave hacia afuera y conserva el grano de la piel original
    bueno = ((conf > .9) & (m0 < .03) & (col.mean(2) > 95) & ((np.abs(Po[..., 0]) > .035) | (Po[..., 1] > 1.405))).astype(np.float32)
    med_ = np.median(col[bueno > 0], axis=0); num = np.zeros_like(col); den = np.zeros((TX, TX, 1), np.float32)
    for r_, w_ in ((10, 1), (30, .05), (90, .002)):
        g_ = G(bueno, r_)[..., None]; num += G(col * bueno[..., None], r_) * w_; den += g_ * w_
    lisa = (num + med_ * 2e-5) / (den + 2e-5)
    lo = G(tex, 12); det = np.clip(tex / (lo + 1), .9, 1.1).mean(2, keepdims=True); det = np.where((m0 < .03)[..., None], det, 1)
    rng = np.random.default_rng(11); ru = rng.random((TX, TX)).astype(np.float32)
    def nz(sx, sy): n_ = cv2.GaussianBlur(ru, (0, 0), sigmaX=sx * k_, sigmaY=sy * k_); return (n_ - n_.mean()) / n_.std()
    fino, hebra, mancha = nz(1.2, 1.2), nz(1.0, 5.5), nz(14, 14)
    piel_ = lisa * (1 + .018 * fino + .02 * mancha)[..., None] * det
    # ---- barba corta canosa fuera de la foto, con hebras y del mismo tono que la barba de la foto
    dentro = (conf > .8) & (m0 > .6) & (np.abs(Po[..., 0]) > .035); mb = np.median(col[dentro], axis=0); sb = col[dentro].mean(1).std(); print('barba foto', mb, sb)
    pelos = mb * .74 + (hebra * sb * .42 + np.clip(hebra - 1.3, 0, 1.5) * 24 + mancha * 4)[..., None]
    cubre = ss(.10, .62, m2 + hebra * .07).astype(np.float32)[..., None]
    base = piel_ * (1 - cubre * .9) + np.clip(pelos, 12, 210) * cubre * .9
    cpelo = np.array([34, 32, 33], np.float32) + np.clip(nz(1, 7) * 11, -14, 46)[..., None]
    base = base * (1 - pelo[..., None]) + cpelo * pelo[..., None]
    out = base * (1 - conf[..., None]) + col * conf[..., None]
    # el labio por dentro (no sale en la foto): mismo rosado, y oscuro donde empieza la boca
    lab = np.median(col[(conf > .9) & (np.abs(uu - .5) < .035) & (np.abs(vv - .657) < .008)], axis=0); print('labio', lab)
    osc = G(boca_in & (V < 110), 2)[..., None]; bi = G(boca_in & (conf < .7), 4)[..., None] * (1 - conf[..., None])
    out = out * (1 - bi) + lab * .8 * bi; out = out * (1 - osc) + tex * .6 * osc
    # franja de abajo: los trozos de cuello toman el tono nuevo; ojo, dientes y muestras lisas quedan como estaban
    fr = vv >= .853; cuello = fr & ((uu < .125) | ((uu > .5) & (uu < .752))); out[fr] = tex[fr]
    gan = med_ / (np.median(tex[cuello], axis=0) + 1); out[cuello] = tex[cuello] * gan
    # ojos cafe oscuro
    y0, x1 = int(TX * .853), int(TX * .275); x0 = int(TX * .128); oj = out[y0:, x0:x1]; s_ = cv2.cvtColor(np.clip(oj, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); iris = cv2.GaussianBlur(((s_[..., 1] > 90)).astype(np.float32), (0, 0), 1)[..., None]
    out[y0:, x0:x1] = oj * (1 - iris * .55)
    cv2.imwrite(f'w/{lv}_tex0_nuevo.png', np.clip(out, 0, 255).astype(np.uint8))
    # posiciones nuevas (en coordenadas locales del archivo), color de vertice de la piel casi blanco
    s, tr = np.array(J['s']), np.array(J['t']); ((P2 - tr) / s).astype(np.float32).tofile(f'w/{lv}_cuerpo_POSITION_n.f32')
    N2.astype(np.float32).tofile(f'w/{lv}_cuerpo_NORMAL_n.f32')
    C = np.fromfile(f'w/{lv}_cuerpo_COLOR_0.f32', np.float32).reshape(-1, 3); pm = np.abs(C - [.80, .76, .74]).max(1) < .03; C[pm] = (.86, .84, .83); C.tofile(f'w/{lv}_cuerpo_COLOR_0_n.f32')
    Jp, Pp, Np, UVp, Fp = carga(lv, 'pelo'); Pp2 = Pp + mueve(Pp)
    cj = (Pp[:, 1] > 1.40) & (Pp[:, 2] < -.19); Pp2[cj] = [0, 1.36, -.12]          # las cejas ya van pintadas desde la foto: las tarjetas de pelo se esconden dentro de la cabeza
    ((Pp2 - np.array(Jp['t'])) / np.array(Jp['s'])).astype(np.float32).tofile(f'w/{lv}_pelo_POSITION_n.f32')
    print('cejas escondidas', cj.sum(), 'de', len(Pp))
    Cp = np.fromfile(f'w/{lv}_pelo_COLOR_0.f32', np.float32).reshape(-1, 3); lu = Cp.mean(1, keepdims=True); (np.where(lu > .004, lu * .55, Cp) * np.ones((1, 3))).astype(np.float32).tofile(f'w/{lv}_pelo_COLOR_0_n.f32')
    print(lv, 'movido mm max', (np.linalg.norm(d, axis=1).max() * 1000).round(1), 'verts de piel', pm.sum())
    alto_ = (P[:, 1] > 1.41) | (P[:, 2] > -.13); print('zona del casco: se mueve como maximo mm', (np.linalg.norm(d[alto_], axis=1).max() * 1000).round(2), 'hacia afuera', ((d * N).sum(1)[alto_ & piel].max() * 1000).round(2))
    if lv == 'u':
        img_, _, _ = render(P2, N2, UV, F, out); cv2.imwrite('nico2_frente.png', img_)
        # la misma vista de la camara de la foto, para comparar
        buf2, _, cov2 = raster(uvc, zc, F, np.c_[UV, N2].astype(np.float32), foto.shape[1], foto.shape[0])
        u_ = np.clip(buf2[..., 0] * TX, 0, TX - 1).astype(int); v_ = np.clip(buf2[..., 1] * TX, 0, TX - 1).astype(int); im2 = out[v_, u_]; l = np.clip(buf2[..., 2:5] @ np.array([.35, .35, -.87]), 0, 1); im2 = im2 * (.5 + .6 * l[..., None]); im2[~cov2] = (150, 140, 130)
        cv2.imwrite('comp.png', np.hstack([foto, np.clip(im2, 0, 255).astype(np.uint8)]))
