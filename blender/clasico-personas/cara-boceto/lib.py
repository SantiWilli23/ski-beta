import numpy as np, json, cv2
def carga(lv, m='cuerpo'):
    J = json.load(open(f'w/{lv}.json'))[m]; f = lambda s: np.fromfile(f'w/{lv}_{m}_{s}.f32', np.float32).reshape(J[s])
    P = f('POSITION') * np.array(J['s'], np.float32) + np.array(J['t'], np.float32)
    UV = f('TEXCOORD_0'); N = f('NORMAL'); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    F = np.fromfile(f'w/{lv}_{m}_idx.u32', np.uint32).reshape(-1, 3)
    return J, P, N, UV, F
def raster(xy, depth, F, attrs, W, H):
    """xy: vertices en pixeles; depth: menor = mas cerca; devuelve buffer de atributos, z y cobertura"""
    buf = np.zeros((H, W, attrs.shape[1]), np.float32); z = np.full((H, W), 1e9, np.float32); cov = np.zeros((H, W), bool)
    for t in F:
        a, b, c = xy[t]; x0, y0 = np.floor(np.min(xy[t], 0)).astype(int); x1, y1 = np.ceil(np.max(xy[t], 0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-12 or x1 < x0 or y1 < y0: continue
        xx, yy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        w0 = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / det; w1 = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / det; w2 = 1 - w0 - w1
        m = (w0 >= -.001) & (w1 >= -.001) & (w2 >= -.001)
        if not m.any(): continue
        ys, xs = np.nonzero(m); w = np.stack([w0[m], w1[m], w2[m]], 1); d = w @ depth[t]; ys = ys + y0; xs = xs + x0; ok = d < z[ys, xs]
        z[ys[ok], xs[ok]] = d[ok]; buf[ys[ok], xs[ok]] = w[ok] @ attrs[t]; cov[ys[ok], xs[ok]] = True
    return buf, z, cov
# vista de frente: la camara esta delante (z negativo); la derecha del personaje (+x) queda a la izquierda de la imagen
K = 4200.0; W, H = 1000, 1200; X0, Y0 = 500, 520; YC = 1.34
def frente(P): return np.c_[X0 - P[:, 0] * K, Y0 - (P[:, 1] - YC) * K]
def render(P, N, UV, F, tex, cols=None):
    xy = frente(P); buf, z, cov = raster(xy, P[:, 2], F, np.c_[UV, N, P], W, H)
    th, tw = tex.shape[:2]; u = np.clip(buf[..., 0] * tw, 0, tw - 1).astype(int); v = np.clip(buf[..., 1] * th, 0, th - 1).astype(int)
    img = tex[v, u].astype(np.float32); n = buf[..., 2:5]
    l = np.clip(n @ np.array([.35, .35, -.87]), 0, 1); img = img * (.45 + .65 * l[..., None]); img[~cov] = (150, 140, 130)
    return np.clip(img, 0, 255).astype(np.uint8), buf[..., 5:8], cov
