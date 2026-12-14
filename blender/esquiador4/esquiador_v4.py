# Esquiador v4 (Clásico rediseñado) para Ski Beta, hecho en la sesión de Blender de WASD Engine.
# Uso: en una escena con models/skier_v2.wasm importado (como .glb), ejecutar este archivo con exec().
# Construye cada pieza con las formas de wasd_model sobre la pose de reposo del esqueleto (agachado, +Y = frente),
# copia los pesos de la piel del esquiador v2 (ropa) o ata la pieza a un solo hueso (equipo rígido),
# y deja un objeto Body_<Material> por material, con los mismos nombres que v2: así el juego aplica los colores
# de cada traje igual que antes. El color de detalle (canales del plumón, costuras, sombras) va en un atributo
# de color en gris que el juego multiplica por el color del traje.
import numpy as np
from mathutils import Vector
from wasd_model import blob, ball, limb, lathe, tube, box, sphere, cylinder, join, extrude, smoothstep

RIG = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
BW = {b.name: (RIG.matrix_world @ b.head_local, RIG.matrix_world @ b.tail_local) for b in RIG.data.bones}
H = lambda n: tuple(BW[n][0])
T = lambda n: tuple(BW[n][1])
def lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def add(a, d): return tuple(a[i] + d[i] for i in range(3))

# colores del Clásico (los del juego: chaqueta naranja, pantalón y casco azules, botas blancas)
COL = dict(Shirt='#ff6a1f', Trim='#123a9c', Pants='#1f4fc4', Helmet='#2456d6', GoggleFrame='#1b1f2a', GoggleLens='#ffb02e',
           Gloves='#1b1f2a', Boots='#f2f4f8', Skin='#f2c2a0', Hair='#5a3620', SkiNavy='#123a9c', SkiOrange='#ff6a1f', Poles='#2a2f38')
RIGID = dict(Helmet='Head', GoggleFrame='Head', GoggleLens='Head', Hair='Head', SkiNavy='Foot', SkiOrange='Foot', Poles='Hand', Gloves='Hand')

PIECES = {k: [] for k in COL}   # material -> [(obj, side)]
def put(mat, ob, side=None): PIECES[mat].append((ob, side)); return ob

# gris de detalle por vértice: g(p, n) -> factor 0..1 (1 = sin cambio)
SHADE = {}
def shade(ob, fn):
    SHADE.setdefault(ob.name, []).append(fn)

def mirror_x(ob, name):
    c = ob.copy(); c.data = ob.data.copy(); c.name = name; bpy.context.collection.objects.link(c)
    for v in c.data.vertices: v.co.x = -v.co.x
    c.data.flip_normals(); c.data.update()
    if ob.name in SHADE: SHADE[c.name] = [lambda p, n, f=f: f(p * np.array([-1, 1, 1]), n * np.array([-1, 1, 1])) for f in SHADE[ob.name]]
    return c

L = 'L'   # +x = lado izquierdo del esqueleto (UpperArmL en x positivo)

# ---------------- torso: chaqueta de plumón con canales ----------------
pel, sp, ch, nk = H('Pelvis'), H('Spine'), H('Chest'), T('Chest')
jk = blob('jacket', [ball(add(pel, (0, -0.01, 0.09)), (0.15, 0.112, 0.1)), ball(add(sp, (0, 0.0, 0.06)), (0.155, 0.118, 0.11)),
                     ball(add(ch, (0, 0.005, 0.05)), (0.178, 0.125, 0.12)), ball(add(nk, (0, -0.03, -0.06)), (0.15, 0.11, 0.075)),
                     ball(add(H('UpperArmL'), (-0.02, 0, -0.01)), 0.07), ball(add(H('UpperArmR'), (0.02, 0, -0.01)), 0.07)], res=0.02)
shade(jk, lambda p, n: 1 - 0.14 * smoothstep(0.85, 0.99, np.abs(np.sin((p[:, 2] - 0.76) * 34))) * (p[:, 2] > 0.8))   # canales del plumón
shade(jk, lambda p, n: 1 - 0.25 * smoothstep(0.012, 0.0, np.abs(p[:, 0])) * (n[:, 1] > 0.2))   # cierre
put('Shirt', jk)
# bajo de la chaqueta, cuello alto, franja del pecho y cierre (color de ribete)
hem = lathe('hem', [(0.145, 0.0), (0.162, 0.0), (0.166, 0.035), (0.15, 0.04)], at=add(pel, (0, -0.01, 0.06)), rot=(8, 0, 0), sides=28)
hem.scale = (1.02, 0.8, 1); put('Trim', hem)
col = lathe('collar', [(0.07, 0.0), (0.105, 0.0), (0.11, 0.07), (0.095, 0.095), (0.075, 0.08)], at=add(nk, (0, 0.005, -0.06)), rot=(24, 0, 0), sides=24)
col.scale = (1.08, 0.95, 1); put('Trim', col)
zip_ = tube('zip', [add(pel, (0, 0.112, 0.1)), add(sp, (0, 0.122, 0.08)), add(ch, (0, 0.126, 0.06)), add(nk, (0, 0.095, -0.02))], 0.01, sides=6)
put('Trim', zip_)
stripe = tube('stripe', [(0.175, 0.05, 1.0), (0.105, 0.132, 0.99), (0.0, 0.145, 0.985), (-0.105, 0.132, 0.99), (-0.175, 0.05, 1.0)], 0.018, sides=8)
put('Trim', stripe)

# ---------------- brazos (chaqueta) con puños ----------------
sh, el, wr, ht = H('UpperArmL'), H('ForearmL'), H('HandL'), T('HandL')
arm = blob('armL', [*limb([sh, el], [0.064, 0.055]), *limb([el, wr], [0.055, 0.047])], res=0.016)
shade(arm, lambda p, n: 1 - 0.12 * smoothstep(0.86, 0.99, np.abs(np.sin(np.linalg.norm(p - np.array(sh), axis=1) * 36))))
put('Shirt', arm, L)
d = Vector(wr) - Vector(el)
cuff = tube('cuffL', [tuple(Vector(wr) - d.normalized() * 0.045), tuple(Vector(wr) + d.normalized() * 0.005)], 0.052, sides=16, closed=True)
put('Trim', cuff, L)
# manopla: puño cerrado alrededor del bastón, pulgar arriba
hd = (Vector(ht) - Vector(wr)).normalized()
fist = tuple(Vector(wr) + hd * 0.06)
mit = blob('mitL', [ball(fist, (0.055, 0.065, 0.06)), ball(add(fist, (0.0, -0.035, 0.02)), (0.058, 0.05, 0.05)),
                    ball(add(fist, (-0.045, 0.02, 0.03)), (0.022, 0.03, 0.025))], res=0.01)
shade(mit, lambda p, n: 1 - 0.2 * smoothstep(0.85, 0.98, np.abs(np.sin(p[:, 1] * 120))) * (n[:, 2] > 0.3))
put('Gloves', mit, L)
# bastón: sale del puño y baja hacia atrás y afuera hasta la nieve
gnd = (0.36, -0.12, 0.02)
pdir = (Vector(gnd) - Vector(fist)).normalized()
top = tuple(Vector(fist) - pdir * 0.08)
pole = tube('poleL', [top, fist, gnd], [0.014, 0.013, 0.009], sides=10)
grip = tube('gripL', [top, tuple(Vector(fist) + pdir * 0.06)], 0.02, sides=10)
bsk = cylinder('basketL', 0.045, 0.012, at=tuple(Vector(gnd) - pdir * 0.07), sides=14)
put('Poles', pole, L); put('Gloves', grip, L); put('Trim', bsk, L)

# ---------------- piernas: pantalón con rodilleras, botas con hebillas ----------------
hp, kn, an, to = H('ThighL'), H('ShinL'), H('FootL'), T('FootL')
leg = blob('legL', [*limb([add(hp, (0, -0.01, 0.03)), kn], [0.088, 0.07]), *limb([kn, lerp(kn, an, 0.62)], [0.07, 0.068]),
                    ball(add(pel, (0.055, -0.01, 0.0)), (0.105, 0.105, 0.1))], res=0.018)
shade(leg, lambda p, n: 1 - 0.18 * smoothstep(0.008, 0.0, np.abs(np.abs(p[:, 0]) - 0.125 - 0.075 * (n[:, 0] > 0))) )   # costura lateral
put('Pants', leg, L)
kp = sphere('kneeL', (0.058, 0.032, 0.062), at=add(kn, (0, 0.05, -0.005)), rot=(-30, 0, 0), sides=18)
put('Trim', kp, L)
# bota: caña alta y casco con puntera, suela oscura (en Trim), dos hebillas
ax, ay, az = an
boot = blob('bootL', [*limb([lerp(kn, an, 0.55), (ax, ay - 0.01, az + 0.03)], [0.08, 0.075]),
                      ball((ax, ay + 0.04, 0.09), (0.065, 0.12, 0.055)), ball((ax, ay + 0.15, 0.08), (0.055, 0.075, 0.045)),
                      ball((ax, ay - 0.06, 0.09), (0.06, 0.05, 0.05))], res=0.014)
shade(boot, lambda p, n: 1 - 0.22 * smoothstep(0.02, 0.0, np.abs(p[:, 2] - 0.2)))
put('Boots', boot, L)
sole = box('soleL', (0.12, 0.33, 0.03), at=(ax, ay + 0.05, 0.05), bevel=0.012)
put('Trim', sole, L)
for i, (z, yy) in enumerate([(0.13, 0.1), (0.22, 0.06), (0.29, 0.07)]):
    put('Trim', box('buckle%d' % i, (0.17, 0.02, 0.016), at=(ax, ay + yy - 0.05, z), rot=(-25, 0, 0), bevel=0.006), L)
# esquí: perfil con punta levantada, cubierta naranja encima y fijación
sy, sz = 0.15, -0.012
Ls = 1.3; h = Ls / 2
out = [(-h, 0), (h - 0.2, 0), (h - 0.09, 0.025), (h, 0.085), (h - 0.012, 0.1), (h - 0.11, 0.04), (h - 0.21, 0.024), (-h + 0.06, 0.024), (-h, 0.04), (-h - 0.012, 0.03)]
ski = extrude('skiL', out, 0.098, at=(0.125, sy, sz), rot=(0, 0, 90), bevel=0.004)
put('SkiNavy', ski, L)
deck = box('deckL', (0.04, 1.0, 0.006), at=(0.125, sy - 0.02, sz + 0.027), bevel=0.002)
bind = box('bindL', (0.08, 0.36, 0.035), at=(0.125, sy, sz + 0.04), bevel=0.01)
put('SkiOrange', deck, L); put('SkiOrange', bind, L)

# ---------------- cabeza: cara, pelo, casco con ribete y ventilaciones, antiparras ----------------
hc = (0, 0.135, 1.22)
neck = blob('neck', [*limb([add(nk, (0, -0.02, -0.03)), add(hc, (0, -0.02, -0.08))], [0.06, 0.065])], res=0.012)
face = blob('face', [ball(hc, (0.145, 0.15, 0.16)), ball(add(hc, (0, 0.06, -0.06)), (0.105, 0.09, 0.075)),
                     ball(add(hc, (0.065, 0.1, -0.035)), 0.045), ball(add(hc, (-0.065, 0.1, -0.035)), 0.045)], res=0.01)
shade(face, lambda p, n: 1 - 0.18 * smoothstep(0.04, 0.0, np.minimum(np.linalg.norm(p - np.array(add(hc, (0.07, 0.125, -0.04))), axis=1), np.linalg.norm(p - np.array(add(hc, (-0.07, 0.125, -0.04))), axis=1))))   # mejillas
nose = sphere('nose', (0.024, 0.028, 0.024), at=add(hc, (0, 0.145, -0.02)), sides=12)
mouth = box('mouth', (0.055, 0.012, 0.014), at=add(hc, (0, 0.158, -0.07)), rot=(-25, 0, 0), bevel=0.005)
# cabeza de adulto (2.ª pasada): todo lo de la cabeza al 86 %, con pivote en la barbilla
from mathutils import Matrix
_pv = Vector(add(hc, (0, 0.02, -0.13))); _M = Matrix.Translation(_pv) @ Matrix.Scale(0.86, 4) @ Matrix.Translation(-_pv)
def headscale(*obs):
    for _o in obs: _o.matrix_world = _M @ _o.matrix_world
headscale(face, nose, mouth)
put('Skin', join('skinbody', [neck, face, nose])); put('Hair', mouth); shade(mouth, lambda p, n: 0.55)
eyes = [sphere('eye%d' % s, (0.022, 0.014, 0.03), at=add(hc, (s * 0.05, 0.148, 0.012)), sides=12) for s in (1, -1)]
headscale(*eyes)
for e in eyes: put('Hair', e); shade(e, lambda p, n: 0.35)   # ojos y boca en el material del pelo: los trajes no lo recolorean
hair = blob('hair', [ball(add(hc, (0, -0.05, 0.03)), (0.15, 0.11, 0.13)), ball(add(hc, (0.12, 0.01, -0.03)), (0.03, 0.05, 0.06)),
                     ball(add(hc, (-0.12, 0.01, -0.03)), (0.03, 0.05, 0.06))], res=0.012)
put('Hair', hair)
prof = [(0.2, -0.04), (0.198, 0.06), (0.17, 0.14), (0.1, 0.195), (0.0, 0.212), (0.0, 0.19), (0.09, 0.176), (0.152, 0.128), (0.18, 0.055), (0.182, -0.04)]
helm = lathe('helmet', prof, at=add(hc, (0, -0.025, 0.085)), rot=(12, 0, 0), sides=36)
shade(helm, lambda p, n: 1 - 0.3 * smoothstep(0.85, 0.99, np.abs(np.sin(np.arctan2(p[:, 0], p[:, 1] - hc[1]) * 4))) * (n[:, 2] > 0.6))   # ventilaciones
put('Helmet', helm)
ridge = tube('ridge', [add(hc, (0, 0.16, 0.24)), add(hc, (0, 0.04, 0.3)), add(hc, (0, -0.1, 0.275)), add(hc, (0, -0.19, 0.17))], 0.017, sides=8)
put('Trim', ridge)
band = lathe('band', [(0.201, 0.0), (0.208, 0.008), (0.208, 0.04), (0.201, 0.048)], at=add(hc, (0, -0.025, 0.085)), rot=(12, 0, 0), sides=36)
put('GoggleFrame', band)
gf = box('gframe', (0.25, 0.06, 0.09), at=add(hc, (0, 0.175, 0.14)), rot=(24, 0, 0), bevel=0.028)
put('GoggleFrame', gf)
gl = sphere('glens', (0.11, 0.022, 0.034), at=add(hc, (0, 0.203, 0.145)), rot=(24, 0, 0), sides=20)
put('GoggleLens', gl)
headscale(hair, helm, ridge, band, gf, gl)
