# Tomas v3: niño bajito (el juego lo escala a 0.74). Cabeza grande, ojos grandes, casco blanco con antiparras, bufanda amarilla, plumon rojo.
from personaje3 import *
setup()
cuerpo(dict(jacket='#d9372b', trim='#ffd24a', pants='#1c2a48', boot='#eef1f5', glove='#ffd24a', ski='#d9372b', ski2='#f4f6fa', puff=1.08, ski_len=1.35, patch=1))
mSk = material('skin', '#f3c4a2', wear=0, dirt=0.12, rough=0.5, scale=3) if FULL else material('plain', '#f3c4a2', wear=0, dirt=0.15, rough=0.55)
mH = material('plain', '#f4f6fa', wear=0.2, dirt=0.25, rough=0.28)
mHair = material('fur', '#6b3f22', scale=3, wear=0, dirt=0.2)
mG = material('plain', '#1a1d24', rough=0.4)
mL = material('plain', '#ff9a1a', rough=0.05, wear=0, dirt=0)
mY = material('cloth', '#ffd24a', scale=4, wear=0, dirt=0.2)
mK = material('plain', '#b9764f', rough=0.5, wear=0, dirt=0)

C = (0, 0, 1.77)
head = blob('head', [ball(C, (0.19, 0.18, 0.2)), ball((0, 0.05, 1.67), (0.16, 0.14, 0.11)),
                     ball((0.1, 0.1, 1.7), 0.078), ball((-0.1, 0.1, 1.7), 0.078),     # mejillas
                     ball((0, 0.1, 1.6), (0.08, 0.07, 0.05)),                          # barbilla
                     ball((0.205, 0.0, 1.74), (0.03, 0.045, 0.055)), ball((-0.205, 0.0, 1.74), (0.03, 0.045, 0.055)),   # orejas
                     *limb([(0, 0, 1.5), (0, 0, 1.62)], 0.07)], res=RES * 0.9, mat=mSk)
tint(head, '#f08a7a', where=lambda p, n: smoothstep(0.05, 0.0, np.minimum(np.linalg.norm(p - np.array([0.11, 0.15, 1.69]), axis=1), np.linalg.norm(p - np.array([-0.11, 0.15, 1.69]), axis=1))), amount=0.55)
tint(head, '#b5673e', where=lambda p, n: (np.sin(p[:, 0] * 410) * np.sin(p[:, 2] * 380 + p[:, 0] * 90) > 0.93) * smoothstep(0.07, 0.02, np.abs(np.abs(p[:, 0]) - 0.085)) * smoothstep(0.05, 0.0, np.abs(p[:, 2] - 1.72)) * (n[:, 1] > 0.4), amount=0.55)
tint(head, '#d98d7a', where=lambda p, n: smoothstep(0.03, 0.0, np.linalg.norm(p - np.array([0.0, 0.2, 1.7]), axis=1)) * 0.6, amount=1)   # punta de la nariz
nose = sphere('nose', (0.03, 0.028, 0.026), at=(0, 0.228, 1.715), sides=SD, mat=mSk)
brows = [box('brow%d' % s, (0.06, 0.016, 0.014), at=(s * 0.08, 0.2, 1.845), rot=(0, s * 10, 0), bevel=0.006, mat=mHair) for s in (1, -1)]
hair = blob('hair', [ball((0.0, 0.14, 1.865), (0.12, 0.06, 0.04)), ball((0.1, 0.12, 1.855), 0.05), ball((-0.11, 0.11, 1.85), 0.045),
                     ball((0.19, 0.02, 1.79), (0.035, 0.07, 0.07)), ball((-0.19, 0.02, 1.79), (0.035, 0.07, 0.07)), ball((0, -0.17, 1.74), (0.13, 0.05, 0.09))], res=RES, mat=mHair)
prof = [(0.245, -0.035), (0.24, 0.07), (0.2, 0.17), (0.11, 0.235), (0.0, 0.255), (0.0, 0.232), (0.1, 0.214), (0.18, 0.16), (0.22, 0.066), (0.224, -0.035)]
helm = lathe('helmet', prof, at=(0, -0.03, 1.855), rot=(12, 0, 0), sides=SD + 12, mat=mH)
ridge = tube('ridge', [(0, 0.19, 1.99), (0, 0.06, 2.06), (0, -0.09, 2.05), (0, -0.21, 1.96)], 0.018, sides=8, mat=mY)
pads = [sphere('pad%d' % s, (0.034, 0.07, 0.08), at=(s * 0.225, -0.005, 1.75), sides=SD, mat=mH) for s in (1, -1)]
strap = lathe('strap', [(0.243, 0.08), (0.252, 0.09), (0.252, 0.135), (0.243, 0.145)], at=(0, -0.03, 1.855), rot=(12, 0, 0), sides=SD + 12, mat=mG)
gf = box('gframe', (0.23, 0.055, 0.085), at=(0, 0.215, 2.0), rot=(16, 0, 0), bevel=0.024, mat=mG)
gl = sphere('glens', (0.1, 0.022, 0.036), at=(0, 0.245, 2.005), rot=(16, 0, 0), sides=SD, mat=mL)
sc = tube('scarf', [(0.06, -0.18, 1.84), (0.08, -0.25, 1.73), (0.1, -0.27, 1.6)], [0.034, 0.03, 0.022], sides=8, mat=mY)
extra = []
if FULL:
    for s in (1, -1):
        extra.append(box('vent%d' % s, (0.03, 0.09, 0.012), at=(s * 0.1, 0.0, 2.03), rot=(0, s * 20, 0), bevel=0.004, mat=mG))
        extra.append(tube('chin%d' % s, [(s * 0.225, 0.0, 1.7), (s * 0.19, 0.08, 1.6), (s * 0.04, 0.17, 1.58)], 0.01, sides=6, mat=mG))
    extra.append(box('chinbuckle', (0.035, 0.012, 0.03), at=(0, 0.172, 1.585), bevel=0.004, mat=material('steel', '#aab2bd')))
head = join('head', [head, nose, *brows, hair, helm, ridge, *pads, strap, gf, gl, sc, *extra])
part(head, (0, 0, 1.54))
ojos('#5a3a22', z=1.775, y=0.178, dx=0.078, r=(0.04, 0.028, 0.049))
boca((0, 0.205, 1.655), w=0.046)
