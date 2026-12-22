import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
def capas(ID, C, im, n=7, alto=.0040):
    """una sola textura: el alfa es la altura de cada pelo; cada capa corta más arriba"""
    r = np.random.default_rng(9); h = im.shape[0]; a = gaussian_filter(r.normal(size=(h, h)), 1.0); s = np.sort(a[::3, ::3].ravel()); a = np.searchsorted(s, a) / len(s)
    lo = gaussian_filter(r.normal(size=(h, h)), 14); lo = lo / lo.std(); al = np.clip(a * .80 + .20 + lo * .05, 0, 1) * np.clip(im * 1.15, 0, 1) ** .8 * (im > .03)
    tono = (.45 + 1.0 * a ** 1.5) * (1 + .10 * lo + .10 * gaussian_filter(r.normal(size=(h, h)), 3) * 8); rgb = np.clip(np.array(C['pelo'], float)[None, None] * tono[..., None] * 1.25, 0, 255)
    f = f'tex/{ID}_barba.png'; Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8)).save(f); return [(f, alto * (k + 1) / n, .22 + .55 * (k + 1) / n) for k in range(n)]
