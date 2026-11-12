# Esquiador basado en la imagen del modelo de Tripo (refs/tripo_skier.png).
# v3: proporciones más esbeltas y mucho más detalle (bolsillos, dorsal con número, capucha, rodilleras,
# hebillas, ventilaciones, dragoneras, gráficas en los esquís).
# Uso: blender --background --factory-startup --python skier_tripo.py -- <carpeta_glb> <carpeta_renders>
import bpy, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt_lib import *   # noqa: F401,F403

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT, PREV = ARGS[0], ARGS[1]
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

ORANGE, ORANGE_D, NAVY, NAVY_D, NAVY_L, WHITE = 0xff7414, 0xc9520a, 0x1f2d72, 0x172156, 0x3a50ad, 0xf4f6f9
# SKI_REAL=1 -> versión del modo hiperrealista: mismo equipo y mismo esqueleto, proporciones humanas
# (cabeza y casco más chicos, cuerpo más alto y esbelto) y colores de tela técnica más sobrios
REAL = os.environ.get('SKI_REAL') == '1'
if REAL:
    ORANGE, ORANGE_D, NAVY, NAVY_D, NAVY_L, WHITE = 0xd4521c, 0xa33e14, 0x1b2540, 0x121a2e, 0x2f3d63, 0xe9ecf0
M = dict(
    jacket=mat('Shirt', ORANGE, 0.6), seam=mat('JacketSeam', ORANGE_D, 0.7), collar=mat('Collar', NAVY, 0.65),
    zip=mat('Zipper', NAVY_D, 0.4), metal=mat('Metal', 0xb8c0cc, 0.25, metal=0.85),
    patch=mat('Patch', WHITE, 0.5), reflect=mat('Reflective', 0xe9edf2, 0.15, metal=0.5),
    pants=mat('Pants', NAVY, 0.65), pantSeam=mat('PantSeam', NAVY_L, 0.6), pantPanel=mat('PantPanel', NAVY_D, 0.7),
    cuff=mat('PantCuff', NAVY_D, 0.6), skin=mat('Skin', 0xf3c7aa, 0.55), blush=mat('Blush', 0xf0a497, 0.6),
    lips=mat('Lips', 0xc9786c, 0.5), helmet=mat('Helmet', NAVY, 0.22), ridge=mat('HelmetRidge', NAVY_D, 0.3),
    vent=mat('Vent', 0x0f1430, 0.8), frame=mat('GoggleFrame', ORANGE, 0.35),
    lens=mat('GoggleLens', 0x3fe2ff, 0.05, emit=0.45, metal=0.3), lensTop=mat('GoggleLensTop', 0x1f8fd0, 0.05, emit=0.3, metal=0.3),
    strap=mat('Strap', NAVY_D, 0.6), glove=mat('Gloves', NAVY, 0.65), gloveSeam=mat('GloveSeam', NAVY_L, 0.6),
    boot=mat('Boots', 0xeef2f7, 0.3), bootStrap=mat('BootStrap', NAVY, 0.5), sole=mat('BootSole', 0x262a33, 0.6),
    binding=mat('Binding', 0x2b2f36, 0.35), skiBase=mat('SkiBase', 0x23262d, 0.4), skiTop=mat('Skis', 0xcfd6df, 0.3),
    skiEdge=mat('SkiEdge', 0x8a94a3, 0.25, metal=0.6), skiOrange=mat('SkiOrange', ORANGE, 0.35), skiNavy=mat('SkiNavy', NAVY, 0.35),
    pole=mat('Poles', 0xe3242b, 0.3), grip=mat('Grip', 0x16181d, 0.7),
)

# ---- pose esbelta (+Y adelante, piernas largas)
H = V((0, 0.115, 1.19))
HC, HS, HR = H + V((0, -0.005, 0.02)), (1.0, 1.02, 0.97), 0.182
leg = {s: dict(hip=V((0.095 * s, 0.0, 0.68)), knee=V((0.12 * s, 0.19, 0.43)), ankle=V((0.125 * s, 0.03, 0.12)))
       for s in (-1, 1)}
arm = {s: dict(sh=V((0.175 * s, 0.065, 0.975)), el=V((0.265 * s, 0.02, 0.83)), hand=V((0.215 * s, 0.23, 0.735)))
       for s in (-1, 1)}
upper, lower = [], []
side = lambda s: 'L' if s > 0 else 'R'

# =========================================================== PANTALÓN
pe = [('ell', (0, 0.0, 0.70), 0.15, (1.05, 0.85, 0.6))]
for s in (-1, 1):
    L = leg[s]
    ud = (L['knee'] - L['hip']).normalized(); ld = (L['ankle'] - L['knee']).normalized()
    mid = lerp(L['hip'], L['knee'], 0.5); cuff_c = L['ankle'] + V((0, 0.02, 0.09))
    pe += [('cap', L['hip'], mid, 0.071), ('cap', mid, L['knee'] - ud * 0.02, 0.064),
           ('cap', L['knee'] + ld * 0.02, cuff_c, 0.058), ('ell', cuff_c, 0.064, (1.0, 1.0, 0.55))]
pants = blob('Pants', M['pants'], pe, voxel=0.005, target=5200, smooth_iter=6)
lower.append(pants)
for s in (-1, 1):
    L = leg[s]
    path = [lerp(L['hip'], L['knee'], t / 12) for t in range(13)] + \
           [lerp(L['knee'], L['ankle'] + V((0, 0.02, 0.09)), t / 10) for t in range(1, 11)]
    lower.append(seam_line('PantSeam' + side(s), M['pantSeam'], pants, [p + V((0.4 * s, 0, 0)) for p in path], (-s, 0, 0), 0.0045))
    lower.append(seam_ring('PantCuff' + side(s), M['cuff'], pants, L['ankle'] + V((0, 0.02, 0.075)), (0, 0.15, 1), 0.011,
                           probe=0.1, offset=0.0))
    # rodillera con costura alrededor
    kd = (L['knee'] - L['hip']).normalized()
    lower += conform_patch('KneePad' + side(s), M['pantPanel'], pants, L['knee'] + V((0, 0.4, 0.06)), (0, -1, -0.15), -kd,
                           0.043, 0.05, outline=(M['pantSeam'], 0.0035))
    # bolsillo cargo en el muslo con solapa
    mt = lerp(L['hip'], L['knee'], 0.42)
    lower += conform_patch('CargoPocket' + side(s), M['pantPanel'], pants, mt + V((0.4 * s, 0.02, 0)), (-s, 0, 0), (0, 0, 1),
                           0.036, 0.045, thick=0.006, outline=(M['pantSeam'], 0.003), center_shift=(0, -0.005))
    lower += conform_patch('CargoFlap' + side(s), M['pants'], pants, mt + V((0.4 * s, 0.02, 0)), (-s, 0, 0), (0, 0, 1),
                           0.04, 0.014, thick=0.004, offset=0.0045, center_shift=(0, 0.036))

# =========================================================== CHAQUETA
body = blob('Jacket', M['jacket'], [('ell', (0, 0.03, 0.765), 0.165, (1.0, 0.82, 0.6)),
                                    ('ell', (0, 0.055, 0.9), 0.175, (1.08, 0.8, 0.72)),
                                    ('ell', (0, 0.055, 0.985), 0.15, (1.2, 0.78, 0.42))] +
            [('ball', V((0.16 * s, 0.055, 0.965)), 0.07) for s in (-1, 1)], voxel=0.005, target=6500, smooth_iter=8)
upper.append(body)
for k, z in enumerate((0.8, 0.875, 0.95)):
    upper.append(seam_ring('Quilt%d' % k, M['seam'], body, (0, 0.05, z), (0, 0, 1), 0.005, probe=0.5, n=72))
upper.append(seam_ring('Hem', M['seam'], body, (0, 0.03, 0.676), (0, 0, 1), 0.012, probe=0.5, n=72, offset=0.0))
for s in (-1, 1):   # costuras laterales (paneles)
    upper.append(seam_line('SideSeam' + side(s), M['seam'], body, [(0.5 * s, 0.04, lerp(0.69, 0.95, k / 20)) for k in range(21)],
                           (-s, 0, 0), 0.004))
# cierre central con tirador
upper.append(seam_line('Zipper', M['zip'], body, [(0, 0.8, lerp(0.68, 1.03, k / 34)) for k in range(35)], (0, -1, 0), 0.0075))
upper.append(bump_on('ZipSlider', M['metal'], body, (0, 0.8, 1.0), (0, -1, 0), (0, 0, 1), 0.012, (0.8, 1.3, 0.45), offset=0.006))
upper.append(bump_on('ZipPull', M['metal'], body, (0, 0.8, 0.977), (0, -1, 0), (0, 0, 1), 0.01, (0.6, 1.6, 0.35), offset=0.01))
# bolsillo de pecho: cierre diagonal con tirador
upper.append(seam_line('ChestPocket', M['zip'], body, [(lerp(0.035, 0.115, k / 12), 0.8, lerp(0.945, 0.885, k / 12)) for k in range(13)],
                       (0, -1, 0), 0.0045))
upper.append(bump_on('ChestPull', M['metal'], body, (0.04, 0.8, 0.938), (0, -1, 0), (0, 0, 1), 0.007, (0.7, 1.5, 0.4), offset=0.004))
# parche con logo
upper += conform_patch('LogoPatch', M['patch'], body, (-0.075, 0.8, 0.915), (0, -1, 0), (0, 0, 1), 0.032, 0.016,
                       thick=0.002, outline=(M['zip'], 0.002))
upper.append(text_on('LogoText', M['zip'], body, (-0.075, 0.8, 0.915), (0, -1, 0), (0, 0, 1), 'SKI', 0.022, extrude=0.0012, offset=0.004))
# dorsal en la espalda con número
upper += conform_patch('Bib', M['patch'], body, (0, -0.5, 0.875), (0, 1, 0), (0, 0, 1), 0.085, 0.07, roundness=5,
                       thick=0.0025, offset=0.0085, outline=(M['zip'], 0.003))   # por encima de las costuras
upper.append(text_on('BibNumber', M['zip'], body, (0, -0.5, 0.875), (0, 1, 0), (0, 0, 1), '07', 0.085, extrude=0.002, offset=0.0115))
# v4 (lo que ve la cámara del juego, desde atrás): canesú azul en los hombros, banda reflectante baja y costura central
upper += conform_patch('BackYoke', M['collar'], body, (0, -0.5, 0.978), (0, 1, 0), (0, 0, 1), 0.155, 0.026, roundness=3,
                       thick=0.003, offset=0.002, outline=(M['seam'], 0.0028))
upper += conform_patch('BackReflect', M['reflect'], body, (0, -0.5, 0.742), (0, 1, 0), (0, 0, 1), 0.13, 0.009, roundness=4,
                       thick=0.002, offset=0.002)
upper.append(seam_line('BackSeam', M['seam'], body, [(0, -0.5, lerp(0.69, 0.8, k / 8)) for k in range(9)], (0, 1, 0), 0.0035))
# cuello alto con ribete y capucha enrollada en la nuca
collar = blob('Collar', M['collar'], [('ell', (0, 0.09, 1.052), 0.095, (1.2, 1.0, 0.5))], voxel=0.004, target=1600)
upper.append(collar)
upper.append(seam_ring('CollarRim', M['zip'], collar, (0, 0.09, 1.085), (0, 0, 1), 0.006, probe=0.35, n=48))
hood = blob('Hood', M['jacket'], [('cap', (-0.07, -0.035, 1.05), (0.07, -0.035, 1.05), 0.042), ('ell', (0, -0.045, 1.035), 0.05, (1.3, 0.7, 0.7))],
            voxel=0.004, target=1400)
upper.append(hood)
upper.append(seam_line('HoodSeam', M['seam'], hood, [(lerp(-0.09, 0.09, k / 16), -0.4, 1.06) for k in range(17)], (0, 1, 0), 0.0035))
# mangas: banda reflectante y acolchado
for s in (-1, 1):
    A = arm[s]
    wrist = A['hand'] - (A['hand'] - A['el']).normalized() * 0.05
    sleeve = blob('Sleeve' + side(s), M['jacket'],
                  [('ball', A['sh'] + V((-0.008 * s, 0, 0.004)), 0.066), ('cap', A['sh'], A['el'], 0.058), ('ball', A['el'], 0.054),
                   ('cap', A['el'], wrist, 0.052)], voxel=0.0045, target=2800, smooth_iter=8)
    upper.append(sleeve)
    upper.append(seam_ring('Reflective' + side(s), M['reflect'], sleeve, lerp(A['sh'], A['el'], 0.52), A['el'] - A['sh'], 0.009, probe=0.25))
    upper.append(seam_ring('SleeveQuilt' + side(s), M['seam'], sleeve, lerp(A['sh'], A['el'], 0.8), A['el'] - A['sh'], 0.0045, probe=0.25))
    upper.append(seam_ring('ForearmQuilt' + side(s), M['seam'], sleeve, lerp(A['el'], wrist, 0.5), wrist - A['el'], 0.0045, probe=0.25))

# =========================================================== CARA
head_start = len(upper)            # todo lo que se agrega desde aquí hasta los guantes es cabeza/casco/gafas
# cráneo, mandíbula, pómulos y mentón fundidos; nariz que asoma bajo las gafas; labios en dos piezas
face = blob('Face', M['skin'], [('ell', H, 0.14, (0.92, 1.08, 1.0)),
                                ('ell', H + V((0, 0.06, -0.085)), 0.075, (1.12, 1.0, 0.72)),
                                ('ell', H + V((0, 0.11, -0.117)), 0.034, (1.15, 0.9, 0.75))] +
            [('ell', H + V((0.062 * s, 0.1, -0.058)), 0.045, (0.9, 0.8, 0.8)) for s in (-1, 1)], voxel=0.003, target=2400)
upper.append(face)
upper.append(blob('Nose', M['skin'], [('ell', H + V((0, 0.152, -0.05)), 0.02, (0.75, 1.0, 1.15)),
                                      ('ell', H + V((0, 0.16, -0.063)), 0.014, (1.2, 0.9, 0.8))], voxel=0.002, target=500))
upper.append(blob('Blush', M['blush'], [('ell', H + V((0.072 * s, 0.123, -0.062)), 0.019, (1.1, 0.45, 0.75)) for s in (-1, 1)],
                  voxel=0.0022, target=400))


# =========================================================== CASCO
def helmet_form(p):
    """Forma de casco real: costados más planos, nuca alargada que baja, ceja marcada sobre las gafas."""
    x, y, z = p.x * 0.94, p.y * (1.02 if p.y >= 0 else 1.2), p.z * 0.97
    if p.y < 0:   # nuca: la parte baja trasera baja y se abre un poco (protección del cuello)
        k = min(1.0, -p.y / HR) ** 2 * max(0.0, min(1.0, (0.25 - p.z / HR) / 0.8))
        z -= 0.035 * k; y -= 0.012 * k
    if p.y > 0:   # ceja: un leve relieve por encima de las gafas
        y += 0.006 * math.exp(-((p.z - 0.018) / 0.025) ** 2) * (p.y / HR)
    return V((x, y, z))


helmet_parts = sculpted_helmet('Helmet', M['helmet'], HC, HR, helmet_form,
                               [((0, 0, -0.1), (0, -0.3, 1)), ((0, 0.16, 0.0), (0, -0.55, 0.835))], thick=0.013, seg=48, rings=32,
                               rim=(M['vent'], 0.0068))
helmet = helmet_parts[0]
upper += helmet_parts


def on_helmet(dirs):
    """Orígenes de rayos alrededor del casco para trazar líneas sobre su superficie."""
    return [HC + V(d).normalized() * 0.5 for d in dirs]


upper.append(seam_line('HelmetRidge', M['ridge'], helmet, on_helmet([(0, math.sin(t), math.cos(t)) for t in [lerp(-1.95, 0.3, k / 44) for k in range(45)]]),
                       lambda o: HC - V(o), 0.007, offset=0.0))
for s in (-1, 1):   # franjas naranjas curvas a los costados, siguiendo la forma
    upper.append(seam_line('HelmetStripe' + side(s), M['frame'], helmet,
                           on_helmet([(s * 0.62, math.sin(t), math.cos(t)) for t in [lerp(-1.8, 0.25, k / 40) for k in range(41)]]),
                           lambda o: HC - V(o), 0.0055, offset=0.0))
    upper.append(text_on('HelmetLogo' + side(s), M['patch'], helmet, HC + V((s * 0.5, -0.075, 0.0)), (-s, 0, 0), (0, 0, 1), 'PRO', 0.026,
                         extrude=0.0012, offset=0.002))
for dx in (-0.085, -0.04, 0.04, 0.085):    # ventilaciones con marco
    upper += conform_patch('Vent%+.2f' % dx, M['vent'], helmet, HC + V((dx, -0.02, 0.5)), (0, 0, -1), (0, 1, 0), 0.008, 0.04,
                           roundness=2.5, thick=0.002, offset=0.001, outline=(M['ridge'], 0.003))
# visera corta sobre las gafas
upper.append(sphere_patch('Visor', M['helmet'], HC, (0.94, 1.02, 0.97), 0.2, (-0.78, 0.78),
                          lambda a: (0.15, 0.235 - 0.06 * (abs(a) / 0.78) ** 4), 28, 3, 0.026, sub=1))   # grosor hacia adentro: toca el casco
# orejeras con tapa de tela y costura
for s in (-1, 1):
    pad = blob('EarPad' + side(s), M['helmet'], [('ell', HC + V((0.166 * s, -0.012, -0.06)), 0.05, (0.42, 1.0, 1.15))],
               voxel=0.003, target=1200)
    upper.append(pad)
    upper += conform_patch('EarFabric' + side(s), M['strap'], pad, HC + V((s * 0.5, -0.012, -0.06)), (-s, 0, 0), (0, 0, 1),
                           0.026, 0.034, thick=0.002, outline=(M['gloveSeam'], 0.0022))
# barbiquejo: correa de oreja a oreja pasando bajo el mentón, con hebilla
earR, earL = HC + V((-0.15, -0.0, -0.105)), HC + V((0.15, -0.0, -0.105))
ctrl = H + V((0, 0.13, -0.2))
strap_pts = [(1 - u) ** 2 * earR + 2 * u * (1 - u) * ctrl + u * u * earL for u in [k / 30 for k in range(31)]]
upper.append(seam_line('ChinStrap', M['grip'], face, [H + (p - H).normalized() * 0.4 for p in strap_pts], lambda o: H - V(o), 0.0055,
                       offset=0.003))
bp = strap_pts[21]
upper.append(bump_on('ChinBuckle', M['metal'], face, H + (bp - H).normalized() * 0.4, (H - (H + (bp - H).normalized() * 0.4)),
                     (0, 0, 1), 0.012, (1.3, 0.9, 0.5), offset=0.004))


def goggle(lo, hi, half, notch):
    def f(a):
        u = abs(a) / half
        c = u ** 5
        return (lo + notch * math.exp(-(a / 0.24) ** 2) + c * 0.1, hi - c * 0.08)
    return f


frame = sphere_patch('GoggleFrame', M['frame'], HC, HS, 0.19, (-1.15, 1.15), goggle(-0.56, 0.13, 1.15, 0.16), 32, 6, 0.038, sub=1)
upper.append(frame)
upper.append(sphere_patch('GoggleLens', M['lens'], HC, HS, 0.1978, (-0.97, 0.97), goggle(-0.47, 0.06, 0.97, 0.15), 32, 5, 0.006,
                          offset=1, sub=1))
upper.append(sphere_patch('GoggleLensTop', M['lensTop'], HC, HS, 0.1992, (-0.95, 0.95), goggle(-0.1, 0.045, 0.95, 0.0), 40, 2, 0.002,
                          offset=1, sub=1))     # degradé: parte de arriba más oscura
# correa de las gafas apoyada sobre la forma real del casco, con clip trasero
upper.append(seam_line('GoggleStrap', M['strap'], helmet,
                       on_helmet([(math.sin(a), math.cos(a), -0.2) for a in [lerp(1.0, math.tau - 1.0, k / 48) for k in range(49)]]),
                       lambda o: HC - V(o), 0.0105, offset=0.002))
upper.append(bump_on('StrapClip', M['metal'], helmet, HC + V((0, -0.5, -0.1)), (0, 1, 0.2), (0, 0, 1), 0.016, (1.4, 1.0, 0.4), offset=0.01))
# reflectante en la nuca del casco (se ve desde la cámara de persecución)
upper += conform_patch('HelmetBackReflect', M['reflect'], helmet, HC + V((0, -0.5, 0.06)), (0, 1, -0.1), (0, 0, 1), 0.034, 0.011,
                       roundness=3, thick=0.0015, offset=0.0012, outline=(M['frame'], 0.0025))
for s in (-1, 1):   # ventilaciones laterales del marco
    a, e = 1.02 * s, -0.22
    d = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    upper += conform_patch('FrameVent' + side(s), M['vent'], frame, HC + d * 0.5, -d, (0, 0, 1), 0.006, 0.022, roundness=2.5,
                           thick=0.0015, offset=0.0005)

# ---- casco y cabeza más grandes: se escala todo el conjunto desde la base del cuello (crece hacia arriba)
HEAD_SCALE = 0.74 if REAL else 1.12
from mathutils import Matrix
neck = V((0, 0.1, 1.06))
grow = Matrix.Translation(neck) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-neck)
for ob in upper[head_start:]:
    ob.matrix_world = grow @ ob.matrix_world
    select_only(ob)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
H = grow @ H; HC = grow @ HC        # para los renders de primer plano

# =========================================================== GUANTES Y BASTONES
head_end = len(upper)
hand_parts, foot_parts = {}, {}
for s in (-1, 1):
    i0 = len(upper)
    A = arm[s]; hand = A['hand']
    fwd = (hand - A['el']).normalized()
    glove = blob('Glove' + side(s), M['glove'],
                 [('ell', hand + fwd * 0.012, 0.058, (0.95, 1.2, 1.0)),
                  ('cap', hand + V((-0.042 * s, 0.017, 0.026)), hand + V((-0.057 * s, 0.055, 0.03)), 0.019),
                  ('cap', hand - fwd * 0.045, hand - fwd * 0.09, 0.06)], voxel=0.0035, target=1800)
    upper.append(glove)
    upper.append(seam_ring('GloveCuff' + side(s), M['strap'], glove, hand - fwd * 0.04, fwd, 0.007, probe=0.2))
    upper += conform_patch('CuffStrap' + side(s), M['strap'], glove, hand - fwd * 0.07 + V((0, 0, 0.3)), (0, 0, -1), fwd,
                           0.022, 0.011, thick=0.004)
    tip = V((0.38 * s, 0.12, 0.05))
    d = (tip - hand).normalized()
    upper.append(tube('Grip' + side(s), M['grip'], hand - d * 0.085, hand + d * 0.055, 0.018, 0.016))
    upper.append(ring('PoleBand' + side(s), M['patch'], hand + d * 0.075, d, 0.0118, 0.0035))
    upper.append(tube('Pole' + side(s), M['pole'], hand + d * 0.055, tip - d * 0.03, 0.011, 0.008))
    upper.append(tube('PoleTip' + side(s), M['skiEdge'], tip - d * 0.03, tip, 0.007, 0.001, seg=10))
    bc = tip - d * 0.08
    upper.append(ring('Basket' + side(s), M['grip'], bc, d, 0.03, 0.006))
    u = d.orthogonal().normalized(); w = d.cross(u)
    for ax in (u, w):   # rayos de la rodela
        upper.append(tube('Spoke' + side(s), M['grip'], bc - ax * 0.03, bc + ax * 0.03, 0.003, seg=6))
    hand_parts[s] = upper[i0:]

# =========================================================== BOTAS Y ESQUÍS
boots_start = len(lower)
for s in (-1, 1):
    f0 = len(lower)
    x = 0.125 * s
    boot = blob('Boot' + side(s), M['boot'],
                [('ell', (x, 0.07, 0.058), 0.06, (1.05, 1.9, 0.85)), ('cap', (x, 0.03, 0.09), (x, 0.05, 0.205), 0.068),
                 ('ball', (x, 0.168, 0.058), 0.046)], voxel=0.0035, target=3000)
    lower.append(boot)
    for k, z in enumerate((0.115, 0.172)):
        cy = 0.04 + (z - 0.09) * 0.18
        lower.append(seam_ring('BootStrap%s%d' % (side(s), k), M['bootStrap'], boot, (x, cy, z), (0, 0, 1), 0.009, probe=0.25, n=36, offset=0.003))
        lower.append(bump_on('Buckle%s%d' % (side(s), k), M['metal'], boot, (x + 0.03 * s, 0.5, z), (0, -1, 0), (0, 0, 1),
                             0.011, (1.2, 0.8, 0.5), offset=0.006))
    lower.append(seam_ring('PowerStrap' + side(s), M['bootStrap'], boot, (x, 0.07, 0.2), (0, 0.18, 1), 0.016, probe=0.25, n=36, offset=0.002))
    # remate naranja en el borde de la caña y talón reforzado
    lower.append(seam_ring('BootTrim' + side(s), M['skiOrange'], boot, (x, 0.055, 0.226), (0, 0.18, 1), 0.006, probe=0.25, n=36, offset=0.001))
    lower += conform_patch('HeelGuard' + side(s), M['sole'], boot, (x, -0.4, 0.07), (0, 1, 0), (0, 0, 1), 0.034, 0.026,
                           roundness=3, thick=0.004, offset=0.001)
    lower.append(blob('Sole' + side(s), M['sole'], [('ell', (x, 0.065, 0.028), 0.058, (1.1, 2.35, 0.26))], voxel=0.003, target=600))
    lower.append(blob('Binding' + side(s), M['binding'],
                      [('ell', (x, 0.215, 0.034), 0.028, (1.35, 1.2, 0.8)), ('ell', (x, -0.1, 0.038), 0.032, (1.3, 1.35, 0.9)),
                       ('ell', (x, 0.06, 0.022), 0.026, (1.45, 6.0, 0.33))], voxel=0.0035, target=900))
    ski = build_ski('Ski' + side(s), x, -0.52, 0.82, 0.09, (M['skiTop'], M['skiBase'], M['skiEdge']))
    paint(ski, M['skiOrange'], lambda c, n: n.z > 0.6 and abs(c.x - x) < 0.0085 and -0.35 < c.y < 0.62)
    paint(ski, M['skiNavy'], lambda c, n: n.z > 0.6 and 0.013 < abs(c.x - x) < 0.019 and -0.3 < c.y < 0.55)
    paint(ski, M['skiBase'], lambda c, n: n.z > 0.3 and c.y > 0.76)     # protector de la espátula
    lower.append(ski)
    # logo en la cola del esquí, legible desde atrás
    lower.append(text_on('SkiLogo' + side(s), M['skiNavy'], ski, (x, -0.36, 0.4), (0, 0, -1), (-1, 0, 0), 'BETA', 0.04,
                         extrude=0.0012, offset=0.0015))
    foot_parts[s] = lower[f0:]

# =========================================================== ESQUELETO (para animar en el juego)
# Huesos: cadera, columna, pecho, cabeza, muslos, canillas, pies (con esquí), brazos, antebrazos y manos (con bastón).
neck = V((0, 0.1, 1.06))
J = {'Root': ((0, 0, 0), (0, 0.15, 0), None), 'Pelvis': ((0, 0, 0.70), (0, 0.02, 0.79), 'Root'),
     'Spine': ((0, 0.02, 0.79), (0, 0.05, 0.92), 'Pelvis'), 'Chest': ((0, 0.05, 0.92), (0, 0.09, 1.04), 'Spine'),
     'Head': (tuple(neck), (0, 0.115, 1.3), 'Chest')}
for s in (-1, 1):
    L, A, S = leg[s], arm[s], side(s)
    fwd = (A['hand'] - A['el']).normalized()
    J['Thigh' + S] = (L['hip'], L['knee'], 'Pelvis'); J['Shin' + S] = (L['knee'], L['ankle'], 'Thigh' + S)
    J['Foot' + S] = (L['ankle'], L['ankle'] + V((0, 0.15, -0.06)), 'Shin' + S)
    J['UpperArm' + S] = (A['sh'], A['el'], 'Chest'); J['Forearm' + S] = (A['el'], A['hand'], 'UpperArm' + S)
    J['Hand' + S] = (A['hand'], A['hand'] + fwd * 0.08, 'Forearm' + S)
if REAL:   # cuerpo más alto (piernas y torso) y algo más delgado; el esqueleto se estira igual
    STRETCH = Matrix.Diagonal((0.95, 0.97, 1.17, 1.0))
    for ob in upper + lower:
        ob.matrix_world = STRETCH @ ob.matrix_world
        select_only(ob); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    J = {n: (STRETCH @ V(h), STRETCH @ V(t), p) for n, (h, t, p) in J.items()}
arm_data = bpy.data.armatures.new('SkierRig')
rig = bpy.data.objects.new('SkierRig', arm_data); bpy.context.collection.objects.link(rig)
select_only(rig); bpy.ops.object.mode_set(mode='EDIT')
for n, (h, t, p) in J.items():
    eb = arm_data.edit_bones.new(n); eb.head = V(h); eb.tail = V(t)
for n, (h, t, p) in J.items():
    if p:
        arm_data.edit_bones[n].parent = arm_data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def weight_soft(ob, bones):
    """Pesos suaves por cercanía a los huesos (los 2 más cercanos se reparten la deformación)."""
    groups = {n: ob.vertex_groups.new(name=n) for n in bones}
    segs = {n: (V(J[n][0]), V(J[n][1])) for n in bones}
    mw = ob.matrix_world
    for v in ob.data.vertices:
        p = mw @ v.co
        ds = sorted((seg_dist(p, *segs[n]), n) for n in bones)[:2]
        ws = [1 / (d + 0.012) ** 4 for d, _ in ds]; tot = sum(ws)
        for (d, n), w in zip(ds, ws):
            groups[n].add([v.index], w / tot, 'REPLACE')


def weight_rigid(ob, bone):
    ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')


pieces = []
pants_ob = join('Pants_all', lower[:boots_start]); weight_soft(pants_ob, ['Pelvis', 'ThighL', 'ShinL', 'ThighR', 'ShinR']); pieces.append(pants_ob)
jacket_ob = join('Jacket_all', upper[:head_start])
weight_soft(jacket_ob, ['Pelvis', 'Spine', 'Chest', 'UpperArmL', 'ForearmL', 'UpperArmR', 'ForearmR']); pieces.append(jacket_ob)
head_ob = join('Head_all', upper[head_start:head_end]); weight_rigid(head_ob, 'Head'); pieces.append(head_ob)
for s in (-1, 1):
    h = join('Hand_all' + side(s), hand_parts[s]); weight_rigid(h, 'Hand' + side(s)); pieces.append(h)
    f = join('Foot_all' + side(s), foot_parts[s]); weight_rigid(f, 'Foot' + side(s)); pieces.append(f)
body_ob = join('SkierBody', pieces)
select_only(body_ob); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# simplificación para el juego (conserva los pesos de los huesos): ~45% de los triángulos, casi sin pérdida visible
dec = body_ob.modifiers.new('dec', 'DECIMATE'); dec.ratio = float(os.environ.get('SKI_DECIMATE', '0.45'))
bpy.ops.object.modifier_apply(modifier='dec')
body_ob.parent = rig
mod = body_ob.modifiers.new('Armature', 'ARMATURE'); mod.object = rig

bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body_ob.select_set(True)
path = os.path.join(OUT, 'skier_real.glb' if REAL else 'skier.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, use_selection=True, export_skins=True,
                          export_animations=False, export_apply=False)
print('EXPORT skier.glb: %d KB, %d tris, %d grupos de huesos' % (os.path.getsize(path) // 1024,
      sum(len(p.vertices) - 2 for p in body_ob.data.polygons), len(body_ob.vertex_groups)))

# ---- renders de revisión (incluye primeros planos para revisar detalles)
if REAL:
    sys.exit(0)   # la versión realista se revisa con lineup.py
setup_render(bg=(0.16, 0.16, 0.17), ground=False)
target = V((0, 0.08, 0.7))
render(PREV, 'tripo_compare_front', (0, 1, 0.22), target, 3.2, lens=60)
bpy.context.scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.62, 0.74, 0.9, 1)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -0.002))
bpy.context.view_layer.objects.active.data.materials.append(mat('PreviewSnow', 0xf2f6fb, 0.8))
for nm, d in (('tripo_34', (0.9, 1.2, 0.45)), ('tripo_side', (1, 0.05, 0.1)), ('tripo_back', (0.2, -1, 0.45)),
              ('tripo_game', (0, -1, 0.42))):
    render(PREV, nm, d, target, 3.2)
render(PREV, 'tripo_face', (0.25, 1, 0.15), H + V((0, 0.03, -0.02)), 0.95, lens=60)
render(PREV, 'tripo_torso', (0.5, 1, 0.25), V((0, 0.06, 0.88)), 1.3, lens=60)
render(PREV, 'tripo_backclose', (0.15, -1, 0.3), V((0, 0.0, 0.92)), 1.3, lens=60)
render(PREV, 'tripo_legs', (0.8, 1, 0.2), V((0, 0.12, 0.3)), 1.4, lens=60)
render(PREV, 'tripo_head34', (0.9, 1, 0.35), HC + V((0, 0.0, -0.03)), 1.0, lens=60)
render(PREV, 'tripo_headside', (1, -0.15, 0.15), HC + V((0, -0.02, -0.03)), 1.0, lens=60)
render(PREV, 'tripo_headback', (0.35, -1, 0.5), HC + V((0, -0.02, -0.03)), 1.0, lens=60)
