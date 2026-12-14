# Tomas v2: un niño bajito (el juego lo escala a 0.74), sin barba, cara redonda, plumon rojo, bufanda amarilla,
# casco blanco con antiparras naranjas subidas. Piezas con los pivotes de mkTomas (ver personaje.py).
from wasd_model import *
import personaje as P

options(tris=9000, density=560, max_atlas=1024)
P.cuerpo(dict(jacket='#d9372b', trim='#ffd24a', pants='#1c2a48', boot='#eef1f5', glove='#ffd24a', ski='#d9372b', ski2='#f4f6fa', puff=1.08, ski_len=1.35, patch=1))

mSk = material('plain', '#f3c4a2', wear=0, dirt=0.15, rough=0.55)
mH = material('plain', '#f2f4f8', wear=0.25, dirt=0.3, rough=0.3)
mHair = material('fur', '#6b3f22', scale=3, wear=0, dirt=0.2)
mG = material('plain', '#1a1d24', rough=0.4)
mL = material('plain', '#ff9a1a', rough=0.08, wear=0, dirt=0)
mY = material('cloth', '#ffd24a', scale=3, wear=0, dirt=0.2)

C = (0, 0, 1.765)
head = blob('head', [ball(C, (0.19, 0.18, 0.2)), ball((0, 0.05, 1.67), (0.15, 0.13, 0.1)),
                     ball((0.085, 0.1, 1.69), 0.07), ball((-0.085, 0.1, 1.69), 0.07),
                     *limb([(0, 0, 1.5), (0, 0, 1.6)], 0.06)], res=0.012, mat=mSk)
cheek = lambda p, n: smoothstep(0.045, 0.0, np.minimum(np.linalg.norm(p - np.array([0.1, 0.14, 1.69]), axis=1), np.linalg.norm(p - np.array([-0.1, 0.14, 1.69]), axis=1)))
tint(head, '#f08a7a', where=cheek, amount=0.55)
frk = lambda p, n: (np.sin(p[:, 0] * 410) * np.sin(p[:, 2] * 380 + p[:, 0] * 90) > 0.93) * smoothstep(0.06, 0.02, np.abs(np.abs(p[:, 0]) - 0.08)) * smoothstep(0.05, 0.0, np.abs(p[:, 2] - 1.715)) * (n[:, 1] > 0.4)
tint(head, '#b5673e', where=frk, amount=0.55)   # pecas
nose = sphere('nose', (0.026, 0.024, 0.022), at=(0, 0.19, 1.71), mat=mSk)
brows = [box('brow%d' % s, (0.05, 0.014, 0.012), at=(s * 0.072, 0.165, 1.815), rot=(0, s * 8, 0), bevel=0.005, mat=mHair) for s in (1, -1)]
hair = blob('hair', [ball((0.0, 0.13, 1.86), (0.11, 0.06, 0.04)), ball((0.09, 0.11, 1.85), 0.045), ball((-0.1, 0.1, 1.845), 0.04),
                     ball((0.17, 0.02, 1.79), (0.03, 0.06, 0.06)), ball((-0.17, 0.02, 1.79), (0.03, 0.06, 0.06))], res=0.01, mat=mHair)
prof = [(0.222, -0.03), (0.218, 0.07), (0.18, 0.16), (0.1, 0.215), (0.0, 0.232), (0.0, 0.212), (0.09, 0.196), (0.163, 0.148), (0.199, 0.066), (0.202, -0.03)]
helm = lathe('helmet', prof, at=(0, -0.012, 1.8), rot=(22, 0, 0), sides=32, mat=mH)
ridge = tube('ridge', [(0, 0.17, 1.98), (0, 0.06, 2.04), (0, -0.08, 2.03), (0, -0.19, 1.95)], 0.016, sides=8, mat=mY)
pads = [sphere('pad%d' % s, (0.03, 0.06, 0.07), at=(s * 0.2, -0.005, 1.75), mat=mH) for s in (1, -1)]
strap = lathe('strap', [(0.221, 0.075), (0.229, 0.085), (0.229, 0.12), (0.221, 0.13)], at=(0, -0.012, 1.8), rot=(22, 0, 0), sides=32, mat=mG)
gf = box('gframe', (0.2, 0.05, 0.075), at=(0, 0.195, 1.935), rot=(20, 0, 0), bevel=0.02, mat=mG)
gl = sphere('glens', (0.088, 0.02, 0.03), at=(0, 0.218, 1.94), rot=(20, 0, 0), mat=mL)
# bufanda amarilla que cuelga atras del casco (como el Tomas de siempre)
sc = tube('scarf', [(0.05, -0.17, 1.84), (0.07, -0.23, 1.74), (0.09, -0.25, 1.64)], [0.03, 0.028, 0.02], sides=8, mat=mY)
head = join('head', [head, nose, *brows, hair, helm, ridge, *pads, strap, gf, gl, sc])
part(head, (0, 0, 1.54))

P.ojos('#5a3a22', z=1.765, y=0.152, dx=0.072)
P.boca((0, 0.152, 1.645))
