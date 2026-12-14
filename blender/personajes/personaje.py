# Cuerpo comun de Tomas y Zorro (muñeco de escenas, mkTomas en index.html).
# Coordenadas de Blender = las del muñeco en el juego: x igual, y = -z de three (el frente es +Y), z = altura.
# Cada pieza tiene su pivote en el punto exacto del grupo que la mueve en mkTomas:
#   pelvis 0.92 · chest 0.94 · head 1.54 · sh ±0.245/1.44 · el ±0.245/1.18 · hp ±0.1/0.84 · kn ±0.1/0.42 · ft ±0.1/0.02
#   ski ±0.13, y 0.2, z 0.015 · pole (sigue al codo)   (R = x positivo)
from wasd_model import *


def cuerpo(c):
    """c: colores y medidas. Devuelve el pecho (para colgarle cola, etc.)."""
    jk, jk2, pn, bt, gl, sk = c['jacket'], c['trim'], c['pants'], c['boot'], c['glove'], c['ski']
    mJ = material('cloth', jk, scale=3, wear=0.15, dirt=0.35, rough=0.75)
    mP = material('cloth', pn, scale=3, wear=0.1, dirt=0.4, rough=0.85)
    mT = material('cloth', jk2, scale=3, wear=0.1, dirt=0.2, rough=0.7)
    mB = material('plain', bt, wear=0.35, dirt=0.4, rough=0.35)
    mG = material('cloth', gl, scale=4, wear=0.2, dirt=0.3, rough=0.8)
    mS = material('plain', sk, wear=0.25, dirt=0.15, rough=0.3)
    mM = material('steel', '#9aa2ad', wear=0.2, dirt=0.2)
    mDk = material('plain', '#1a1d24', wear=0.2, dirt=0.3, rough=0.6)
    pf = c.get('puff', 1.0)   # 1 = chaqueta inflada de niño

    # ---- pelvis (pantalon de nieve y cinturon) ----
    pel = blob('pelvis', [ball((0, 0, 0.9), (0.17 * pf, 0.13, 0.12)), ball((0.09, 0, 0.84), 0.1), ball((-0.09, 0, 0.84), 0.1)], res=0.025, mat=mP)
    belt = cylinder('belt', 0.165 * pf, 0.04, at=(0, 0, 0.98), sides=20, mat=mDk); belt.scale = (1, 0.8, 1)
    pel = join('pelvis', [pel, belt]); part(pel, (0, 0, 0.92))

    # ---- pecho: chaqueta inflada con canales, cierre, cuello ----
    w = 0.21 * pf
    ch = blob('chest', [ball((0, 0, 1.0), (w * 0.95, 0.15, 0.12)), ball((0, 0, 1.18), (w, 0.16, 0.16)),
                        ball((0, 0, 1.36), (w * 1.05, 0.155, 0.14)), ball((0.2, 0, 1.43), 0.1), ball((-0.2, 0, 1.43), 0.1)], res=0.022, mat=mJ)
    tint(ch, '#000000', where=lambda p, n: 0.35 * smoothstep(0.82, 0.98, np.abs(np.sin((p[:, 2] - 0.95) * 38))), amount=1)   # canales del plumon
    tint(ch, jk2, where=lambda p, n: (np.abs(p[:, 0]) < 0.012) * (n[:, 1] > 0.3))   # cierre
    tint(ch, jk2, where=lambda p, n: smoothstep(0.012, 0.0, np.abs(p[:, 2] - 1.12)) * (n[:, 1] > -0.2))   # franja reflectante
    tint(ch, jk2, where=lambda p, n: smoothstep(0.17, 0.2, np.abs(p[:, 0])) * smoothstep(1.36, 1.42, p[:, 2]))   # hombros
    col = lathe('collar', [(0.075, 1.47), (0.11, 1.48), (0.115, 1.56), (0.09, 1.585), (0.07, 1.56)], sides=24, mat=mT)
    parts = [ch, col]
    if c.get('patch'):
        parts.append(box('patch', (0.06, 0.012, 0.04), at=(0.1, 0.16, 1.33), rot=(-12, 0, 0), mat=mT))
    ch = join('chest', parts); part(ch, (0, 0, 0.94))

    # ---- brazos (R = +x) ----
    sh = blob('shR', [*limb([(0.24, 0, 1.43), (0.25, 0, 1.3), (0.25, 0, 1.19)], [0.085 * pf, 0.075 * pf, 0.068 * pf])], res=0.02, mat=mJ)
    tint(sh, '#000000', where=lambda p, n: 0.3 * smoothstep(0.85, 0.98, np.abs(np.sin(p[:, 2] * 40))))
    part(sh, (0.245, 0, 1.44))
    el = blob('elR', [*limb([(0.25, 0, 1.19), (0.25, 0.01, 1.04)], [0.068 * pf, 0.06 * pf])], res=0.02, mat=mJ)
    cuff = cylinder('cuffR', 0.058, 0.05, at=(0.25, 0.01, 1.0), sides=14, mat=mT)
    mit = blob('mitR', [ball((0.25, 0.02, 0.93), (0.055, 0.06, 0.07)), ball((0.205, 0.05, 0.95), (0.025, 0.025, 0.035))], res=0.012, mat=mG)
    el = join('elR', [el, cuff, mit]); part(el, (0.245, 0, 1.18))
    pole = tube('poleR', [(0.25, 0.04, 1.0), (0.25, 0.01, 0.5), (0.25, -0.02, -0.02)], [0.011, 0.01, 0.007], sides=8, mat=mM)
    grip = cylinder('gripR', 0.02, 0.13, at=(0.25, 0.04, 0.95), rot=(3, 0, 0), sides=10, mat=mDk)
    bsk = cylinder('basketR', 0.05, 0.01, at=(0.25, -0.017, 0.06), sides=12, mat=mDk)
    pole = join('poleR', [pole, grip, bsk]); part(pole, (0.245, 0, 1.18))

    # ---- piernas ----
    hp = blob('hpR', [*limb([(0.1, 0, 0.86), (0.1, 0, 0.62), (0.1, 0, 0.43)], [0.095 * pf, 0.085 * pf, 0.072 * pf])], res=0.02, mat=mP)
    part(hp, (0.1, 0, 0.84))
    kn = blob('knR', [*limb([(0.1, 0, 0.43), (0.1, 0, 0.25), (0.1, 0, 0.17)], [0.072 * pf, 0.07 * pf, 0.075 * pf])], res=0.02, mat=mP)
    pad = sphere('padR', (0.05, 0.03, 0.05), at=(0.1, 0.06, 0.42), mat=mT)
    kn = join('knR', [kn, pad]); part(kn, (0.1, 0, 0.42))
    bo = blob('ftR', [ball((0.1, 0.0, 0.13), (0.072, 0.08, 0.08)), ball((0.1, 0.06, 0.06), (0.07, 0.12, 0.055)), ball((0.1, -0.05, 0.06), (0.068, 0.07, 0.055))], res=0.015, mat=mB)
    sole = box('soleR', (0.13, 0.3, 0.03), at=(0.1, 0.02, 0.018), bevel=0.01, mat=mDk)
    bk1 = box('buckle1R', (0.15, 0.02, 0.014), at=(0.1, 0.07, 0.1), rot=(-30, 0, 0), mat=mT)
    bk2 = box('buckle2R', (0.15, 0.02, 0.014), at=(0.1, 0.0, 0.17), rot=(-10, 0, 0), mat=mT)
    bo = join('ftR', [bo, sole, bk1, bk2]); part(bo, (0.1, 0, 0.02))

    # ---- esqui: perfil a lo largo de Y con la punta levantada adelante ----
    L = c.get('ski_len', 1.45)
    h = L / 2
    out = [(-h, 0), (h - 0.18, 0), (h - 0.08, 0.02), (h, 0.07), (h - 0.01, 0.085), (h - 0.1, 0.035), (h - 0.2, 0.028), (-h + 0.06, 0.028), (-h, 0.04), (-h - 0.01, 0.03)]
    ski = extrude('skiR', out, 0.095, at=(0.13, 0.2, 0.0), rot=(0, 0, 90), bevel=0.004, mat=mS)
    tint(ski, c.get('ski2', '#f4f6fa'), where=lambda p, n: (np.abs(p[:, 0] - 0.13) < 0.018) * (n[:, 2] > 0.5))
    bind = box('bindR', (0.08, 0.2, 0.035), at=(0.13, 0.2, 0.045), bevel=0.008, mat=mDk)
    ski = join('skiR', [ski, bind]); part(ski, (0.13, 0.2, 0.015))

    for n in ('shR', 'elR', 'poleR', 'hpR', 'knR', 'ftR', 'skiR'):
        copy(bpy.data.objects[n], n[:-1] + 'L', mirror='x')
    return ch


def ojos(iris, z, y, dx, r=(0.036, 0.024, 0.042)):
    """ojos grandes (pieza aparte: parpadea escalando en altura)."""
    mW = material('plain', '#f7f7f4', rough=0.2, wear=0, dirt=0)
    mI = material('plain', iris, rough=0.25, wear=0, dirt=0)
    mK = material('plain', '#0b0b10', rough=0.2, wear=0, dirt=0)
    obs = []
    for s in (1, -1):
        obs.append(sphere('ew%d' % s, r, at=(s * dx, y, z), sides=20, mat=mW))
        obs.append(sphere('ei%d' % s, (r[0] * 0.62, 0.012, r[2] * 0.62), at=(s * dx, y + r[1] * 0.85, z - 0.003), sides=16, mat=mI))
        obs.append(sphere('ep%d' % s, (r[0] * 0.3, 0.008, r[2] * 0.3), at=(s * dx, y + r[1] * 0.98, z - 0.003), sides=12, mat=mK))
        obs.append(sphere('eh%d' % s, 0.007, at=(s * dx + 0.01, y + r[1] * 1.08, z + 0.012), sides=8, mat=mW))
    e = join('eyes', obs); part(e, (0, y, z))
    return e


def boca(at, color='#7a2a2a'):
    m = sphere('mouth', (0.032, 0.012, 0.011), at=at, sides=14, mat=material('plain', color, rough=0.5, wear=0, dirt=0))
    part(m, at)
    return m
