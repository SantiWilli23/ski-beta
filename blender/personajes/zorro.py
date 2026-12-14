# Zorro v2: el rival del Snow Park como zorro de verdad (hocico, mejillas blancas, orejas fuera del casco, cola tupida),
# chaqueta violeta oscura con ribetes violeta, casco negro bajo y antiparras moradas. El juego lo escala a 0.95.
from wasd_model import *
import personaje as P

options(tris=9500, density=560, max_atlas=1024)
P.cuerpo(dict(jacket='#2e1f52', trim='#c15bff', pants='#14121c', boot='#2a2238', glove='#14121c', ski='#c15bff', ski2='#14121c', puff=0.95, ski_len=1.55))

mF = material('fur', '#9a3a0c', '#f2802a', scale=2, wear=0, dirt=0.25, axis='y')
mW = '#f6efe4'
mK = material('plain', '#15131a', rough=0.25, wear=0, dirt=0)
mHel = material('plain', '#1c1c26', wear=0.3, dirt=0.3, rough=0.25)
mV = material('plain', '#c15bff', rough=0.3, wear=0.1, dirt=0.1)
mL = material('plain', '#9b4be0', rough=0.05, wear=0, dirt=0)

# cola en la pelvis
tail = blob('tail', [*limb([(0, -0.1, 0.9), (0, -0.28, 0.8), (0, -0.46, 0.84), (0, -0.58, 0.96)], [0.05, 0.095, 0.1, 0.055])], res=0.018, mat=mF)
tint(tail, mW, where=lambda p, n: smoothstep(-0.5, -0.56, p[:, 1]))
join('pelvis', [bpy.data.objects['pelvis'], tail])

head = blob('head', [ball((0, 0, 1.77), (0.165, 0.155, 0.165)),
                     *limb([(0, 0.08, 1.715), (0, 0.2, 1.69), (0, 0.29, 1.68)], [0.085, 0.05, 0.03]),
                     ball((0.12, 0.05, 1.68), (0.075, 0.07, 0.06)), ball((-0.12, 0.05, 1.68), (0.075, 0.07, 0.06)),
                     *limb([(0, 0, 1.5), (0, 0, 1.62)], 0.065)], res=0.011, mat=mF)
white = lambda p, n: smoothstep(1.71, 1.685, p[:, 2]) * smoothstep(0.0, 0.07, p[:, 1]) + smoothstep(0.05, 0.0, np.abs(np.abs(p[:, 0]) - 0.15)) * smoothstep(1.72, 1.68, p[:, 2])
tint(head, mW, where=white)
tint(head, '#2a1a12', where=lambda p, n: smoothstep(0.03, 0.0, np.abs(np.abs(p[:, 0]) - 0.04 - (p[:, 1] - 0.1) * 0.5)) * smoothstep(0.08, 0.16, p[:, 1]) * (p[:, 2] > 1.7), amount=0.35)   # lagrimal oscuro
fluff = tufts('cheekfur', head, 60, 0.05, comb=(0, -0.3, -1), clump=3, where=lambda p, n: smoothstep(0.1, 0.16, np.abs(p[:, 0])) * smoothstep(1.74, 1.66, p[:, 2]))
tint(fluff, mW)
nose = sphere('nose', (0.03, 0.025, 0.022), at=(0, 0.315, 1.69), mat=mK)
ears = []
for s in (1, -1):
    e = cylinder('ear%d' % s, 0.065, 0.17, at=(s * 0.1, -0.01, 1.97), rot=(-8, s * 20, 0), r2=0.0, sides=10, mat=mF)
    tint(e, '#1a1214', where=lambda p, n: smoothstep(2.0, 2.05, p[:, 2]))
    tint(e, '#f0c8c0', where=lambda p, n: (n[:, 1] > 0.5) * smoothstep(1.95, 1.99, p[:, 2]) * smoothstep(2.04, 2.0, p[:, 2]), amount=0.7)
    ears.append(e)
prof = [(0.178, -0.02), (0.172, 0.06), (0.13, 0.13), (0.06, 0.165), (0.0, 0.172), (0.0, 0.155), (0.06, 0.15), (0.12, 0.118), (0.158, 0.056), (0.162, -0.02)]
helm = lathe('helmet', prof, at=(0, -0.03, 1.82), rot=(18, 0, 0), sides=28, mat=mHel)
ridge = tube('ridge', [(0, 0.13, 1.96), (0, 0.02, 2.0), (0, -0.12, 1.97)], 0.012, sides=8, mat=mV)
gf = box('gframe', (0.2, 0.05, 0.07), at=(0, 0.155, 1.9), rot=(25, 0, 0), bevel=0.02, mat=mK)
gl = sphere('glens', (0.09, 0.02, 0.03), at=(0, 0.18, 1.905), rot=(25, 0, 0), mat=mL)
head = join('head', [head, fluff, nose, *ears, helm, ridge, gf, gl])
part(head, (0, 0, 1.54))

P.ojos('#f0b020', z=1.785, y=0.125, dx=0.075, r=(0.032, 0.02, 0.028))
P.boca((0, 0.205, 1.645), '#3a1418')
