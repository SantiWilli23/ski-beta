# Esquiador esculpido en Blender: prendas hechas con metaballs fundidas + remesh de vóxeles + suavizado,
# accesorios con curvas reales (casco, gafas, guantes, botas, esquís, bastones). Exporta skier.glb.
# Uso: blender --background --factory-startup --python skier.py -- <carpeta_glb> <carpeta_previews>
# Ejes: +Y adelante (en el juego mira a -z), Z arriba, metros.
import bpy, bmesh, math, sys, os
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT, PREV = ARGS[0], ARGS[1]
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
MB = 1 / 0.574            # radio de metaball necesario para un radio de superficie dado (rigidez 2, umbral 0.6)
V = Vector


# ---------------------------------------------------------------- utilidades
def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, hexv, rough=0.6, emit=0.0, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    rgb = [lin(((hexv >> s) & 255) / 255) for s in (16, 8, 0)]
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*rgb, 1)
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*rgb, 1)
    return m


def select_only(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def apply_mods(ob):
    select_only(ob)
    for md in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def faces(ob):
    return len(ob.data.polygons)


def smooth_shade(ob):
    select_only(ob)
    bpy.ops.object.shade_smooth()


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- prendas orgánicas con metaballs
def blob(name, material, elems, voxel=0.006, target=3000, smooth_iter=6, res=0.006, paints=()):
    """elems: ('ball', centro, R) | ('cap', a, b, R) | ('ell', centro, R, (sx, sy, sz))
    R = radio de superficie real en metros. Se funden en una sola forma continua."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.threshold = 0.6
    ob = bpy.data.objects.new(name, mb)
    bpy.context.collection.objects.link(ob)
    for e in elems:
        kind = e[0]
        if kind == 'ball':
            el = mb.elements.new(type='BALL'); el.co = V(e[1]); el.radius = e[2] * MB
        elif kind == 'cap':
            a, b = V(e[1]), V(e[2]); d = b - a
            el = mb.elements.new(type='CAPSULE'); el.co = (a + b) / 2; el.radius = e[3] * MB
            el.size_x = d.length / 2
            el.rotation = V((1, 0, 0)).rotation_difference(d.normalized())
        elif kind == 'ell':
            el = mb.elements.new(type='ELLIPSOID'); el.co = V(e[1]); el.radius = e[2] * MB
            el.size_x, el.size_y, el.size_z = e[3]
        el.stiffness = 2.0
    select_only(ob)
    bpy.ops.object.convert(target='MESH')
    me = bpy.context.view_layer.objects.active
    me.name = name
    r = me.modifiers.new('remesh', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel
    s = me.modifiers.new('smooth', 'SMOOTH'); s.factor = 0.5; s.iterations = smooth_iter
    apply_mods(me)
    me.data.materials.clear()
    me.data.materials.append(material)
    for pm, rule in paints:            # pintar en alta resolución: bordes limpios antes de reducir
        paint(me, pm, rule)
    if faces(me) > target / 2:      # el remesh da cuadriláteros: cada uno termina en 2 triángulos
        d = me.modifiers.new('dec', 'DECIMATE'); d.ratio = (target / 2) / faces(me)
        apply_mods(me)
    smooth_shade(me)
    return me


def paint(ob, material, rule):
    """Pinta caras según una regla (centro, normal) -> bool. Para franjas y cierres sin geometría extra."""
    if material.name not in [m.name for m in ob.data.materials]:
        ob.data.materials.append(material)
    idx = [m.name for m in ob.data.materials].index(material.name)
    for p in ob.data.polygons:
        if rule(V(p.center), V(p.normal)):
            p.material_index = idx


# ---------------------------------------------------------------- piezas duras con curvas
def sphere_patch(name, material, center, scale, radius, az, el, nu, nv, thick, offset=-1, sub=1):
    """Lámina curva sobre un elipsoide (gafas, correa). az/el en radianes; az=0 mira a +Y.
    el puede ser (abajo, arriba) fijo o una función a -> (abajo, arriba) para recortar formas (nariz, esquinas)."""
    bm = bmesh.new()
    grid = []
    elf = el if callable(el) else (lambda a: el)
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            a = lerp(az[0], az[1], i / nu)
            lo, hi = elf(a)
            e = lerp(lo, hi, j / nv)
            d = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * radius
            row.append(bm.verts.new(center + V((d.x * scale[0], d.y * scale[1], d.z * scale[2]))))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = offset
    if sub:
        ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = sub
    apply_mods(ob)
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def tube(name, material, a, b, r0, r1=None, seg=16):
    a, b = V(a), V(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r0, radius2=r1 if r1 is not None else r0, depth=d.length,
                                    location=(a + b) / 2)
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = V((0, 0, 1)).rotation_difference(d.normalized())
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def ring(name, material, center, axis, major, minor, squash=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=40, minor_segments=10,
                                     location=center)
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.scale = (1, squash, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = V((0, 0, 1)).rotation_difference(V(axis).normalized())
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def build_ski(name, x, base_mat, top_mat, edge_mat, stripe_mat):
    """Esquí con entalle (cintura), espátula curvada, cola levantada, cantos redondeados y franja pintada."""
    y0, y1, nu, nv = -0.72, 0.98, 44, 3
    L = y1 - y0
    bm = bmesh.new()
    grid = []
    for i in range(nu + 1):
        y = lerp(y0, y1, i / nu)
        t = (y - (y0 + y1) / 2) / (L / 2)
        w = 0.084 + 0.026 * t * t                                   # entalle
        tip0, tail0 = 0.84, -0.66
        if y > tip0:
            w *= math.sqrt(max(0.0, 1 - ((y - tip0) / (y1 - tip0)) ** 2)) * 0.85 + 0.15 * (1 - (y - tip0) / (y1 - tip0))
        if y < tail0:
            w *= math.sqrt(max(0.0, 1 - ((tail0 - y) / (tail0 - y0)) ** 2)) * 0.8 + 0.2
        z = 0.0
        if y > 0.76:
            z += (y - 0.76) ** 2 * 2.9                             # espátula
        if y < -0.6:
            z += (-0.6 - y) ** 2 * 2.2                              # cola
        row = [bm.verts.new((x + lerp(-w / 2, w / 2, j / nv), y, z)) for j in range(nv + 1)]
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(base_mat); me.materials.append(top_mat); me.materials.append(edge_mat)
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.017; so.offset = 1
    so.material_offset = 1; so.material_offset_rim = 2
    ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = 1
    apply_mods(ob)
    paint(ob, stripe_mat, lambda c, n: n.z > 0.6 and abs(c.x - x) < 0.011 and -0.45 < c.y < 0.82)
    smooth_shade(ob)
    return ob


# ---------------------------------------------------------------- render de revisión (EEVEE)
def setup_render():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = sc.render.resolution_y = 900
    try:
        sc.eevee.taa_render_samples = 48
    except Exception:
        pass
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.62, 0.74, 0.9, 1); bg.inputs['Strength'].default_value = 0.9
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2; sun.data.angle = 0.15
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(140))
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -0.002))
    g = bpy.context.view_layer.objects.active; g.name = 'preview_ground'
    g.data.materials.append(mat('PreviewSnow', 0xf2f6fb, 0.8))
    return [sun, g]


def render(name, direction, target=V((0, 0.2, 0.62)), dist=3.1, lens=55):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.data.lens = lens
    d = V(direction).normalized() * dist
    cam.location = target + d
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    sc.camera = cam
    sc.render.filepath = os.path.join(PREV, name + '.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


# ================================================================ el esquiador
bpy.ops.wm.read_factory_settings(use_empty=True)

ORANGE, BLUE, BLUE_D = 0xff6a10, 0x1d2f8f, 0x15226b
M = {
    'jacket': mat('Shirt', ORANGE, 0.55),
    'stripe': mat('Stripe', 0xffffff, 0.5),
    'zip': mat('Zipper', BLUE_D, 0.4),
    'pants': mat('Pants', BLUE, 0.6),
    'skin': mat('Skin', 0xeab48f, 0.55),
    'gaiter': mat('Gaiter', BLUE_D, 0.7),
    'helmet': mat('Helmet', BLUE, 0.18),
    'frame': mat('GoggleFrame', ORANGE, 0.35),
    'lens': mat('GoggleLens', 0x34d6ff, 0.05, emit=0.35, metal=0.4),
    'strap': mat('Strap', 0x16181d, 0.6),
    'glove': mat('Gloves', BLUE, 0.65),
    'boot': mat('Boots', 0xf1f4f8, 0.3),
    'sole': mat('BootSole', 0x2a2e36, 0.6),
    'buckle': mat('Buckle', 0x9aa3af, 0.25, metal=0.8),
    'binding': mat('Binding', 0x2b2f36, 0.35),
    'skiBase': mat('SkiBase', 0x1b1e24, 0.4),
    'skiTop': mat('Skis', 0xe9eef3, 0.3),
    'skiEdge': mat('SkiEdge', 0x9aa4b2, 0.25, metal=0.6),
    'skiStripe': mat('SkiStripe', ORANGE, 0.35),
    'pole': mat('Poles', 0xe0262b, 0.3),
    'grip': mat('Grip', 0x1b1d22, 0.7),
}

# ---- esqueleto de la pose (agachado de carrera, mirando a +Y)
H = V((0, 0.50, 1.175))                # centro de la cabeza
N = V((0, 0.40, 1.095))                # base del cuello
S0, S1, S2 = V((0, -0.03, 0.84)), V((0, 0.12, 0.965)), V((0, 0.27, 1.045))
C = V((0, -0.06, 0.76))                # pelvis
leg = {s: dict(hip=V((0.095 * s, -0.05, 0.73)), knee=V((0.13 * s, 0.36, 0.49)), ankle=V((0.12 * s, 0.03, 0.14)))
       for s in (-1, 1)}
arm = {s: dict(sh=V((0.185 * s, 0.30, 1.055)), el=V((0.22 * s, 0.43, 0.80)), hand=V((0.105 * s, 0.63, 0.90)))
       for s in (-1, 1)}
upper_parts, lower_parts = [], []

# ---- pantalón: pelvis, glúteos, muslos, rodillas y canillas fundidos en una sola pieza
pe = [('ell', C, 0.15, (1.15, 0.85, 0.75))]
for s in (-1, 1):
    L = leg[s]
    mid = lerp(L['hip'], L['knee'], 0.5)
    shin_top = L['ankle'] + V((0, 0.08, 0.15))
    # los tramos no se tocan en la rodilla (hueco de 4 cm): al fundirse quedan con transición suave, sin bulto
    kt = L['knee'] - (L['knee'] - L['hip']).normalized() * 0.04
    ks = L['knee'] + (shin_top - L['knee']).normalized() * 0.01
    pe += [('ball', V((0.075 * s, -0.12, 0.745)), 0.082),
           ('cap', L['hip'], mid, 0.08), ('cap', mid, kt, 0.067), ('cap', ks, shin_top, 0.056)]
pants = blob('Pants', M['pants'], pe, voxel=0.0065, target=4500)
lower_parts.append(pants)

# ---- chaqueta: torso inclinado, hombros, brazos y cuello alto
je = [('ell', V((0, -0.04, 0.80)), 0.15, (1.15, 0.9, 0.72)),
      ('cap', S0, S2, 0.14),                                        # espalda continua, sin bultos
      ('ell', lerp(S1, S2, 0.5), 0.14, (1.32, 0.82, 0.9)),          # hombros anchos
      ('cap', S2, N, 0.072)]
for s in (-1, 1):
    A = arm[s]
    wrist = A['hand'] - (A['hand'] - A['el']).normalized() * 0.06
    fm = lerp(A['el'], wrist, 0.5)
    je += [('ball', A['sh'], 0.07), ('cap', A['sh'], A['el'], 0.063), ('ball', A['el'], 0.056),
           ('cap', A['el'], fm, 0.053), ('cap', fm, wrist, 0.047)]
spine = (S2 - S0).normalized()
front = V((0, spine.z, -spine.y))      # perpendicular a la espalda, hacia el pecho
jacket = blob('Jacket', M['jacket'], je, voxel=0.005, target=7000, smooth_iter=14)
upper_parts.append(jacket)
# cierre: tubo fino apoyado sobre el pecho (se proyecta la línea central sobre la superficie de la chaqueta)
pts = []
for k in range(18):
    t = lerp(-0.02, 0.36, k / 17)
    o = S0 + spine * t + front * 0.5
    hit, loc, nrm_, _ = jacket.ray_cast(o, -front)
    if hit:
        pts.append(loc + nrm_ * 0.004)
cu = bpy.data.curves.new('zip', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0055; cu.bevel_resolution = 2
sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
for p, c in zip(sp.points, pts):
    p.co = (*c, 1)
zob = bpy.data.objects.new('Zipper', cu); bpy.context.collection.objects.link(zob)
select_only(zob); bpy.ops.object.convert(target='MESH')
zob = bpy.context.view_layer.objects.active; zob.data.materials.append(M['zip']); smooth_shade(zob)
upper_parts.append(zob)

# ---- cara y cuello (cubre-cuello azul hasta el mentón)
face = blob('Face', M['skin'], [('ell', H, 0.104, (0.93, 1.0, 1.1)),
                                ('ell', H + V((0, 0.1, -0.022)), 0.02, (0.85, 1.0, 1.25)),        # nariz
                                ('ell', H + V((0, 0.075, -0.09)), 0.04, (1.15, 0.9, 0.8))],       # mentón
            voxel=0.003, target=1800)
lips = blob('Lips', mat('Lips', 0xb9655b, 0.5), [('ell', H + V((0, 0.104, -0.062)), 0.011, (2.2, 0.6, 0.45))],
            voxel=0.002, target=200)
gaiter = blob('Gaiter', M['gaiter'], [('cap', N + V((0, -0.015, -0.005)), H + V((0, 0.0, -0.085)), 0.058)],
              voxel=0.004, target=1000)          # cuello alto, deja ver mentón y nariz
upper_parts += [face, lips, gaiter]

# ---- casco: cáscara lisa recortada en la frente y la nuca, con grosor y borde redondeado
HC, HS, HR = H + V((0, -0.01, 0.025)), (0.95, 1.08, 1.0), 0.128
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=HR, location=(0, 0, 0))
helmet = bpy.context.view_layer.objects.active; helmet.name = 'Helmet'
helmet.scale = HS; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bm = bmesh.new(); bm.from_mesh(helmet.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -0.085), plane_no=(0, 0, 1),
                       clear_inner=True)
nrm = V((0, -0.31, 0.95)).normalized()
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.138, 0.015), plane_no=nrm,
                       clear_inner=True)
bm.to_mesh(helmet.data); bm.free()
helmet.location = HC
so = helmet.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.011; so.offset = -1
apply_mods(helmet)
helmet.data.materials.append(M['helmet']); smooth_shade(helmet)
upper_parts.append(helmet)

# ---- gafas: marco naranja curvo apoyado en la cara, lente celeste abombada y correa negra por detrás
def goggle_shape(lo, hi, half, notch):
    """Contorno de antiparras: hueco para la nariz abajo al centro y esquinas redondeadas."""
    def f(a):
        u = a / half
        corner = 1 - u ** 6
        return (lo + notch * math.exp(-(a / 0.22) ** 2) + (1 - corner) * 0.12, hi - (1 - corner) * 0.1)
    return f


frame = sphere_patch('GoggleFrame', M['frame'], HC, HS, 0.142, (-1.15, 1.15), goggle_shape(-0.42, 0.11, 1.15, 0.13),
                     44, 6, 0.026, sub=0)
lens = sphere_patch('GoggleLens', M['lens'], HC, HS, 0.1455, (-1.0, 1.0), goggle_shape(-0.35, 0.06, 1.0, 0.12),
                    44, 6, 0.005, offset=1, sub=0)
strap = sphere_patch('Strap', M['strap'], HC, HS, 0.1305, (1.1, math.tau - 1.1), (-0.22, -0.1), 48, 2, 0.004,
                     offset=1, sub=0)
upper_parts += [frame, lens, strap]

# ---- guantes (manopla con pulgar y puño largo sobre la manga) y bastones
for s in (-1, 1):
    A = arm[s]
    fwd = (A['hand'] - A['el']).normalized()
    hand = A['hand']
    glove = blob('Glove' + ('L' if s > 0 else 'R'), M['glove'],
                 [('ell', hand, 0.043, (0.85, 1.15, 1.0)),
                  ('ball', hand + fwd * 0.03 + V((0, 0, -0.008)), 0.037),
                  ('cap', hand + V((-0.03 * s, 0.01, 0.022)), hand + V((-0.045 * s, 0.04, 0.026)), 0.015),
                  ('cap', hand - fwd * 0.04, hand - fwd * 0.11, 0.052)], voxel=0.0035, target=1200)
    upper_parts.append(glove)
    tip = V((0.33 * s, -0.50, 0.86))
    d = (tip - hand).normalized()
    upper_parts.append(tube('Grip' + str(s), M['grip'], hand - d * 0.06, hand + d * 0.1, 0.017, 0.015))
    upper_parts.append(tube('Pole' + str(s), M['pole'], hand + d * 0.1, tip - d * 0.03, 0.0095, 0.0065))
    upper_parts.append(tube('PoleTip' + str(s), M['skiEdge'], tip - d * 0.03, tip, 0.0065, 0.001, seg=10))
    upper_parts.append(ring('Basket' + str(s), M['grip'], tip - d * 0.11, d, 0.038, 0.006))

# ---- botas: casco blanco esculpido (puntera, talón, caña inclinada), suela oscura y hebillas
for s in (-1, 1):
    A = leg[s]['ankle']; x = A.x
    sh_a, sh_b = V((x, 0.035, 0.10)), V((x, 0.11, 0.27))
    # bota rígida: cuerpo largo y bajo, puntera estrecha, caña alta inclinada hacia adelante
    boot = blob('Boot' + ('L' if s > 0 else 'R'), M['boot'],
                [('ell', V((x, 0.06, 0.07)), 0.062, (0.95, 2.3, 0.78)),
                 ('ell', V((x, 0.18, 0.062)), 0.045, (1.05, 1.2, 0.85)),
                 ('ell', V((x, -0.06, 0.09)), 0.05, (1.0, 0.9, 1.1)),
                 ('cap', sh_a, sh_b, 0.064), ('ell', sh_b + V((0, 0.005, 0.01)), 0.064, (1.0, 1.08, 0.7))],
                voxel=0.004, target=2400)
    sole = blob('Sole' + ('L' if s > 0 else 'R'), M['sole'], [('ell', V((x, 0.065, 0.032)), 0.058, (1.02, 2.75, 0.25))],
                voxel=0.0035, target=500)
    lower_parts += [boot, sole]
    # hebillas: pequeñas palancas metálicas sobre el empeine y la caña
    for k, (by, bz, rx) in enumerate(((0.16, 0.115, -0.75), (0.13, 0.185, -0.4), (0.15, 0.255, -0.35))):
        lower_parts.append(blob('Buckle%d%d' % (s, k), M['buckle'],
                                [('ell', V((x + 0.03 * s, by, bz)), 0.017, (1.9, 0.8, 0.5))], voxel=0.0025, target=220))
    lower_parts.append(blob('Binding' + ('L' if s > 0 else 'R'), M['binding'],
                            [('ell', V((x, 0.26, 0.04)), 0.03, (1.35, 1.25, 0.8)),
                             ('ell', V((x, -0.135, 0.045)), 0.035, (1.3, 1.4, 0.9)),
                             ('ell', V((x, 0.06, 0.024)), 0.03, (1.45, 6.2, 0.33))], voxel=0.004, target=800))
    lower_parts.append(build_ski('Ski' + ('L' if s > 0 else 'R'), x, M['skiBase'], M['skiTop'], M['skiEdge'],
                                 M['skiStripe']))

# ---- jerarquía: 'Upper' gira desde la cadera (el juego lo inclina con la velocidad y las curvas)
root = bpy.data.objects.new('Skier', None); bpy.context.collection.objects.link(root)
pivot = V((0, -0.05, 0.76))
for nm, parts in (('Upper', upper_parts), ('Lower', lower_parts)):
    g = bpy.data.objects.new(nm, None); bpy.context.collection.objects.link(g)
    g.location = pivot if nm == 'Upper' else (0, 0, 0); g.parent = root
    bpy.context.view_layer.update()
    for p in parts:
        mw = p.matrix_world.copy()
        p.parent = g
        p.matrix_world = mw

# ---- exportar
bpy.ops.object.select_all(action='SELECT')
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
path = os.path.join(OUT, 'skier.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, use_selection=True)
print('EXPORT skier: %d KB, %d tris, %d objetos' % (os.path.getsize(path) // 1024, tris,
                                                    sum(1 for o in bpy.data.objects if o.type == 'MESH')))
heavy = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in bpy.data.objects if o.type == 'MESH'), reverse=True)
print('HEAVY', heavy[:8])

# ---- renders de revisión
setup_render()
for nm, d in (('skier_34', (0.9, 1.2, 0.5)), ('skier_front', (0.12, 1, 0.22)), ('skier_side', (1, 0.05, 0.12)),
              ('skier_back', (0.25, -1, 0.5)), ('skier_game', (0.0, -1, 0.42))):
    render(nm, d)
render('skier_face', (0.25, 1, 0.12), target=H + V((0, 0.02, -0.02)), dist=0.75, lens=60)
