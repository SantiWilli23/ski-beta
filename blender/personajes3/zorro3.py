# Zorro v3: zorro de verdad con ropa de snowboarder (el rival): hocico largo, mejillas blancas, orejas con interior rosado, bigotes, cola tupida
# con punta blanca; chaqueta violeta oscura con ribetes, casco negro bajo con antiparras moradas. El juego lo escala a 0.95.
from personaje3 import *
setup(9000)
cuerpo(dict(jacket='#2e1f52', trim='#c15bff', pants='#14121c', boot='#2a2238', glove='#14121c', ski='#c15bff', ski2='#14121c', puff=0.97, ski_len=1.55))
mF = material('fur', '#9a3a0c', '#f2802a', scale=2, wear=0, dirt=0.25, axis='y')
mW = '#f6efe4'
mK = material('plain', '#15131a', rough=0.2, wear=0, dirt=0)
mHel = material('plain', '#1c1c26', wear=0.3, dirt=0.3, rough=0.22)
mV = material('plain', '#c15bff', rough=0.3, wear=0.1, dirt=0.1)
mL = material('plain', '#9b4be0', rough=0.04, wear=0, dirt=0)

# cola tupida en la pelvis (se mueve con ella): arco hacia atras y arriba, punta blanca
tail = blob('tail', [*limb([(0, -0.1, 0.9), (0, -0.26, 0.8), (0, -0.44, 0.78), (0, -0.6, 0.88), (0, -0.68, 1.02)], [0.055, 0.1, 0.125, 0.115, 0.07])], res=RES * 1.2, mat=mF)
tint(tail, mW, where=lambda p, n: smoothstep(0.96, 1.0, p[:, 2]) * (p[:, 1] < -0.55) + smoothstep(-0.62, -0.68, p[:, 1]) * (p[:, 2] > 0.9))
if FULL:
    tt = tufts('tailfur', tail, 140, 0.08, comb=(0, -0.5, 0.6), clump=4, where=lambda p, n: p[:, 1] < -0.3)
    tint(tt, mW, where=lambda p, n: smoothstep(0.96, 1.0, p[:, 2]))
    join('pelvis', [bpy.data.objects['pelvis'], tail, tt])
else:
    join('pelvis', [bpy.data.objects['pelvis'], tail])

C = (0, 0, 1.77)
head = blob('head', [ball(C, (0.17, 0.16, 0.17)),
                     *limb([(0, 0.08, 1.725), (0, 0.2, 1.7), (0, 0.3, 1.69)], [0.09, 0.055, 0.033]),     # hocico
                     ball((0.125, 0.05, 1.68), (0.08, 0.075, 0.06)), ball((-0.125, 0.05, 1.68), (0.08, 0.075, 0.06)),   # mejillas
                     *limb([(0, 0, 1.5), (0, 0, 1.62)], 0.07)], res=RES * 0.9, mat=mF)
white = lambda p, n: smoothstep(1.715, 1.69, p[:, 2]) * smoothstep(0.0, 0.07, p[:, 1]) + smoothstep(0.05, 0.0, np.abs(np.abs(p[:, 0]) - 0.15)) * smoothstep(1.73, 1.68, p[:, 2])
tint(head, mW, where=white)
tint(head, '#2a1a12', where=lambda p, n: smoothstep(0.03, 0.0, np.abs(np.abs(p[:, 0]) - 0.04 - (p[:, 1] - 0.1) * 0.5)) * smoothstep(0.08, 0.16, p[:, 1]) * (p[:, 2] > 1.7), amount=0.35)
extra = []
if FULL:
    fl = tufts('cheekfur', head, 120, 0.055, comb=(0, -0.3, -1), clump=3, where=lambda p, n: smoothstep(0.1, 0.16, np.abs(p[:, 0])) * smoothstep(1.75, 1.66, p[:, 2]))
    tint(fl, mW); extra.append(fl)
    for s in (1, -1):    # bigotes
        for k, dz in enumerate((-0.012, 0.0, 0.012)):
            extra.append(tube('wh%d_%d' % (s, k), [(s * 0.045, 0.27, 1.675 + dz), (s * 0.11, 0.27, 1.675 + dz * 3 + 0.01), (s * 0.19, 0.24, 1.665 + dz * 5)], [0.0022, 0.0015, 0.0006], sides=4, mat=material('plain', '#f6efe4', rough=0.5, wear=0, dirt=0)))
nose = sphere('nose', (0.034, 0.028, 0.025), at=(0, 0.322, 1.693), sides=SD, mat=mK)
ears = []
for s in (1, -1):
    e = cylinder('ear%d' % s, 0.075, 0.2, at=(s * 0.105, -0.02, 1.97), rot=(-8, s * 20, 0), r2=0.0, sides=SD, mat=mF)
    tint(e, '#1a1214', where=lambda p, n: smoothstep(2.0, 2.07, p[:, 2]))
    tint(e, '#f0b0b8', where=lambda p, n: (n[:, 1] > 0.45) * smoothstep(1.93, 1.98, p[:, 2]) * smoothstep(2.05, 2.0, p[:, 2]), amount=0.8)
    ears.append(e)
prof = [(0.205, -0.02), (0.198, 0.06), (0.15, 0.14), (0.07, 0.185), (0.0, 0.192), (0.0, 0.172), (0.07, 0.167), (0.14, 0.13), (0.182, 0.056), (0.186, -0.02)]
helm = lathe('helmet', prof, at=(0, -0.035, 1.83), rot=(14, 0, 0), sides=SD + 8, mat=mHel)
ridge = tube('ridge', [(0, 0.14, 1.99), (0, 0.02, 2.04), (0, -0.13, 2.0)], 0.014, sides=8, mat=mV)
gf = box('gframe', (0.22, 0.055, 0.075), at=(0, 0.16, 1.94), rot=(18, 0, 0), bevel=0.022, mat=mK)
gl = sphere('glens', (0.098, 0.022, 0.032), at=(0, 0.19, 1.945), rot=(18, 0, 0), sides=SD, mat=mL)
strap = lathe('gstrap', [(0.2, 0.05), (0.208, 0.06), (0.208, 0.1), (0.2, 0.11)], at=(0, -0.035, 1.83), rot=(14, 0, 0), sides=SD + 8, mat=mK)
head = join('head', [head, nose, *ears, helm, ridge, gf, gl, strap, *extra])
part(head, (0, 0, 1.54))
ojos('#f0b020', z=1.79, y=0.14, dx=0.078, r=(0.036, 0.024, 0.032))
boca((0, 0.215, 1.66), '#3a1418', w=0.04)
