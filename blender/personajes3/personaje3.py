# Cuerpo comun de Tomas y Zorro v3. Mismo esqueleto que mkTomas / mkPJ (pivotes en personaje.py de la v2):
#   pelvis 0.92 · chest 0.94 · head 1.54 · sh ±0.245/1.44 · el ±0.245/1.18 · hp ±0.1/0.84 · kn ±0.1/0.42 · ft ±0.1/0.02 · ski ±0.13,0.2,0.015
# Dos niveles de detalle con el mismo diseño: LOD='full' (Ultra: sin tope de triangulos, textura 2048) y 'lite' (Baja: ~8k).
import sys
from wasd_model import *

LOD = (sys.argv[sys.argv.index('--') + 1:] or ['full'])[0] if '--' in sys.argv else 'full'
FULL = LOD == 'full'
RES = 0.011 if FULL else 0.024          # celda de las mallas suaves (m)
SD = 24 if FULL else 14                 # lados de cilindros y esferas


def setup(name_tris=8500):
    if FULL:
        options(tris=None, density=1100, max_atlas=2048)
    else:
        options(tris=name_tris, density=560, max_atlas=1024)


def cuerpo(c):
    jk, jk2, pn, bt, gl, sk = c['jacket'], c['trim'], c['pants'], c['boot'], c['glove'], c['ski']
    mJ = material('cloth', jk, scale=4, wear=0.12, dirt=0.3, rough=0.7)
    mP = material('cloth', pn, scale=4, wear=0.1, dirt=0.35, rough=0.8)
    mT = material('cloth', jk2, scale=4, wear=0.1, dirt=0.2, rough=0.65)
    mB = material('plain', bt, wear=0.3, dirt=0.35, rough=0.35)
    mG = material('leather', gl, scale=3, wear=0.2, dirt=0.3, rough=0.7)
    mS = material('plain', sk, wear=0.25, dirt=0.15, rough=0.28)
    mM = material('steel', '#aab2bd', wear=0.2, dirt=0.15)
    mDk = material('plain', '#1a1d24', wear=0.2, dirt=0.3, rough=0.55)
    pf = c.get('puff', 1.0)
    nb = 7 if FULL else 4   # tramos inflados del plumon

    # ---- pelvis: pantalon de nieve holgado + cinturon + faldon de la chaqueta ----
    pel = blob('pelvis', [ball((0, 0, 0.9), (0.18 * pf, 0.135, 0.115)), ball((0.09, 0, 0.83), 0.105), ball((-0.09, 0, 0.83), 0.105),
                          ball((0, -0.035, 0.84), (0.15, 0.1, 0.1))], res=RES, mat=mP)
    hem = lathe('hem', [(0.17 * pf, 0.0), (0.2 * pf, 0.02), (0.205 * pf, 0.09), (0.17 * pf, 0.1)], at=(0, 0, 0.93), sides=SD + 6, mat=mJ)
    hem.scale = (1, 0.82, 1)
    belt = cylinder('belt', 0.172 * pf, 0.03, at=(0, 0, 0.975), sides=SD + 6, mat=mDk); belt.scale = (1, 0.8, 1)
    buck = box('beltbuckle', (0.035, 0.012, 0.025), at=(0, 0.14 * pf, 0.975), bevel=0.004, mat=mM)
    pel = join('pelvis', [pel, belt, hem, buck]); part(pel, (0, 0, 0.92))

    # ---- pecho: plumon con tramos inflados, cuello, capucha plegada, cierre, bolsillo ----
    w = 0.205 * pf
    segs = []
    for i in range(nb):
        z = 1.0 + i * 0.05
        k = 1 + 0.035 * ((i % 2) * 2 - 1) * 1.0     # tramo inflado / costura
        sw = w * (0.97 + 0.06 * (i / (nb - 1))) * k
        segs.append(ball((0, 0, z), (sw, 0.15 + 0.012 * (i % 2), 0.045)))
    ch = blob('chest', [*segs, ball((0.19, 0, 1.42), (0.1, 0.1, 0.085)), ball((-0.19, 0, 1.42), (0.1, 0.1, 0.085)),
                        ball((0, -0.03, 1.2), (w * 0.9, 0.17, 0.2))], res=RES, mat=mJ)
    tint(ch, '#000000', where=lambda p, n: 0.28 * smoothstep(0.84, 0.98, np.abs(np.sin((p[:, 2] - 1.0) * 62.8 / 1.0 * 0.5 * 1.0))), amount=1)
    tint(ch, jk2, where=lambda p, n: (np.abs(p[:, 0]) < 0.011) * (n[:, 1] > 0.3))
    tint(ch, jk2, where=lambda p, n: smoothstep(0.012, 0.0, np.abs(p[:, 2] - 1.115)) * (n[:, 1] > -0.2))
    tint(ch, jk2, where=lambda p, n: smoothstep(0.16, 0.19, np.abs(p[:, 0])) * smoothstep(1.34, 1.4, p[:, 2]))
    col = lathe('collar', [(0.07, 1.455), (0.125, 1.465), (0.135, 1.55), (0.105, 1.59), (0.075, 1.56)], sides=SD + 8, mat=mT)
    parts = [ch, col]
    zip_ = box('zippull', (0.012, 0.01, 0.04), at=(0.0, 0.168 * pf, 1.43), bevel=0.003, mat=mM); parts.append(zip_)
    if c.get('patch'):
        parts.append(box('patch', (0.07, 0.014, 0.045), at=(0.105, 0.172, 1.3), rot=(-10, 0, 0), bevel=0.006, mat=mT))
    pock = box('pocket', (0.075, 0.012, 0.06), at=(-0.1, 0.178, 1.1), rot=(-6, 0, 0), bevel=0.006, mat=mT); parts.append(pock)
    if FULL:
        for s in (1, -1):
            parts.append(box('strapB%d' % s, (0.03, 0.01, 0.12), at=(s * 0.1, -0.16 * pf, 1.22), bevel=0.004, mat=mDk))   # tirantes de la mochila
    ch = join('chest', parts); part(ch, (0, 0, 0.94))

    # ---- brazos: manga inflada con codo suave, puño, manopla con pulgar ----
    def arm(s):
        x = s * 0.245; ax = s * 0.25
        sh = blob('sh%s' % ('R' if s > 0 else 'L'), [ball((ax, 0, 1.4), (0.095 * pf, 0.095 * pf, 0.075 * pf)),
              ball((ax, 0, 1.32), (0.088 * pf, 0.088 * pf, 0.06 * pf)), ball((ax, 0.005, 1.25), (0.08 * pf, 0.08 * pf, 0.055 * pf)),
              ball((ax, 0.01, 1.19), 0.07 * pf)], res=RES, mat=mJ)
        tint(sh, '#000000', where=lambda p, n: 0.26 * smoothstep(0.85, 0.98, np.abs(np.sin(p[:, 2] * 52))))
        part(sh, (x, 0, 1.44))
        el = blob('el%s' % ('R' if s > 0 else 'L'), [ball((ax, 0.01, 1.19), 0.07 * pf), ball((ax, 0.015, 1.12), (0.07 * pf, 0.07 * pf, 0.055 * pf)),
              ball((ax, 0.025, 1.06), 0.064 * pf)], res=RES, mat=mJ)
        cuff = cylinder('cuff', 0.062, 0.045, at=(ax, 0.03, 1.025), sides=SD, mat=mT)
        pieces = [el, cuff, blob('mit', [ball((ax, 0.04, 0.955), (0.062, 0.062, 0.075)), ball((ax - s * 0.052, 0.068, 0.965), (0.026, 0.036, 0.04))], res=RES * 0.8, mat=mG)]
        if FULL:
            for i, dx in enumerate((-0.03, -0.01, 0.01, 0.03)):
                pieces.append(sphere('fin%d' % i, (0.015, 0.02, 0.03), at=(ax + dx, 0.075, 0.915), sides=10, mat=mG))
        el = join('el%s' % ('R' if s > 0 else 'L'), pieces); part(el, (x, 0, 1.18))
        pole = tube('pole%s' % ('R' if s > 0 else 'L'), [(ax, 0.05, 1.0), (ax, 0.02, 0.5), (ax, -0.02, -0.02)], [0.012, 0.01, 0.007], sides=8, mat=mM)
        grip = cylinder('grip', 0.02, 0.13, at=(ax, 0.055, 0.96), rot=(4, 0, 0), sides=10, mat=mDk)
        bsk = cylinder('basket', 0.05, 0.008, at=(ax, -0.015, 0.07), sides=14, mat=mDk)
        strapp = tube('wriststrap', [(ax, 0.02, 0.99), (ax + s * 0.03, 0.09, 0.93), (ax, 0.1, 0.85)], 0.006, sides=6, mat=mDk) if FULL else None
        pole = join('pole%s' % ('R' if s > 0 else 'L'), [pole, grip, bsk] + ([strapp] if strapp else [])); part(pole, (x, 0, 1.18))
    arm(1); arm(-1)

    # ---- piernas: pantalon con rodillera, bota gruesa con hebillas ----
    def leg(s):
        x = s * 0.1; sf = 'R' if s > 0 else 'L'
        hp = blob('hp' + sf, [ball((x, 0, 0.84), (0.1 * pf, 0.1 * pf, 0.07)), ball((x, 0, 0.72), (0.098 * pf, 0.098 * pf, 0.09)),
              ball((x, 0, 0.58), (0.09 * pf, 0.09 * pf, 0.09)), ball((x, 0.005, 0.47), (0.08 * pf, 0.082 * pf, 0.06))], res=RES, mat=mP)
        part(hp, (x, 0, 0.84))
        kn = blob('kn' + sf, [ball((x, 0.005, 0.43), (0.078 * pf, 0.08 * pf, 0.05)), ball((x, 0, 0.33), (0.075 * pf, 0.075 * pf, 0.08)),
              ball((x, 0, 0.22), (0.082 * pf, 0.08 * pf, 0.07))], res=RES, mat=mP)
        pad = sphere('pad', (0.052, 0.03, 0.055), at=(x, 0.075, 0.44), sides=SD, mat=mT)
        kn = join('kn' + sf, [kn, pad]); part(kn, (x, 0, 0.42))
        bo = blob('ft' + sf, [ball((x, 0.0, 0.14), (0.075, 0.085, 0.085)), ball((x, 0.065, 0.065), (0.072, 0.125, 0.058)),
              ball((x, -0.055, 0.07), (0.07, 0.075, 0.06)), ball((x, 0.0, 0.2), (0.08, 0.085, 0.05))], res=RES * 0.9, mat=mB)
        sole = box('sole', (0.14, 0.34, 0.032), at=(x, 0.025, 0.017), bevel=0.012, mat=mDk)
        tops = cylinder('bootcuff', 0.088, 0.035, at=(x, 0, 0.235), sides=SD, mat=mDk)
        parts_ = [bo, sole, tops,
                  box('buckle1', (0.15, 0.022, 0.016), at=(x, 0.075, 0.105), rot=(-30, 0, 0), bevel=0.005, mat=mT),
                  box('buckle2', (0.15, 0.022, 0.016), at=(x, 0.005, 0.18), rot=(-10, 0, 0), bevel=0.005, mat=mT)]
        bo = join('ft' + sf, parts_); part(bo, (x, 0, 0.02))
    leg(1); leg(-1)

    # ---- esquis: punta levantada, canto, fijacion ----
    L = c.get('ski_len', 1.45); h = L / 2
    out = [(-h, 0), (h - 0.18, 0), (h - 0.08, 0.02), (h, 0.075), (h - 0.01, 0.09), (h - 0.1, 0.038), (h - 0.2, 0.03), (-h + 0.06, 0.03), (-h, 0.045), (-h - 0.01, 0.032)]
    for s in (1, -1):
        sf = 'R' if s > 0 else 'L'; x = s * 0.13
        ski = extrude('ski' + sf, out, 0.098, at=(x, 0.2, 0.0), rot=(0, 0, 90), bevel=0.005, mat=mS)
        tint(ski, c.get('ski2', '#f4f6fa'), where=lambda p, n, x=x: (np.abs(p[:, 0] - x) < 0.02) * (n[:, 2] > 0.5))
        bind = box('bind', (0.085, 0.2, 0.04), at=(x, 0.2, 0.05), bevel=0.01, mat=mDk)
        brake = box('brake', (0.1, 0.02, 0.02), at=(x, 0.1, 0.07), bevel=0.004, mat=mM)
        ski = join('ski' + sf, [ski, bind, brake]); part(ski, (x, 0.2, 0.015))
    return bpy.data.objects['chest']


def ojos(iris, z, y, dx, r=(0.044, 0.03, 0.054)):
    mW = material('plain', '#f7f7f4', rough=0.2, wear=0, dirt=0)
    mI = material('plain', iris, rough=0.2, wear=0, dirt=0)
    mK = material('plain', '#08080c', rough=0.15, wear=0, dirt=0)
    obs = []
    for s in (1, -1):
        obs.append(sphere('ew%d' % s, r, at=(s * dx, y, z), sides=SD, mat=mW))
        obs.append(sphere('ei%d' % s, (r[0] * 0.68, 0.014, r[2] * 0.68), at=(s * dx, y + r[1] * 0.82, z - 0.004), sides=SD, mat=mI))
        obs.append(sphere('ep%d' % s, (r[0] * 0.34, 0.009, r[2] * 0.34), at=(s * dx, y + r[1] * 0.97, z - 0.004), sides=12, mat=mK))
        obs.append(sphere('eh%d' % s, 0.009, at=(s * dx + 0.013, y + r[1] * 1.04, z + 0.018), sides=8, mat=mW))
    e = join('eyes', obs); part(e, (0, y, z))
    return e


def boca(at, color='#8a2f33', w=0.04):
    m = sphere('mouth', (w, 0.012, w * 0.38), at=at, sides=SD, mat=material('plain', color, rough=0.45, wear=0, dirt=0))
    part(m, at)
    return m
