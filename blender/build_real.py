# Modelos del MODO HIPERREALISTA: coníferas con ramas en capas (no pisos-cono), rocas con estratos y aristas,
# y matorral de montaña. Cada conífera sale también en versión lejana (_lo).
# Uso: blender --background --factory-startup --python build_real.py -- <carpeta_salida> [nombres...]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, noise

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = set(ARGS[1:])


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, hexv, rough=0.8):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    rgb = [lin(((hexv >> s) & 255) / 255) for s in (16, 8, 0)]
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = False
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link(name, bm, mats, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def export(name):
    bpy.ops.object.select_all(action='SELECT')
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, use_selection=False)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'EXPORT {name}: {os.path.getsize(path) // 1024} KB, {tris} tris')


# ---------------------------------------------------------------- coníferas
def frond(bm, base, direction, length, width, droop, seed, segs, snow, mats_idx, rnd, fold=0.18):
    """Rama plana en capas: una "hoja" larga con borde dentado (penachos de agujas), pliegue central en V
    y caída hacia la punta. Las caras de arriba con nieve según 'snow'."""
    d = Vector((direction.x, direction.y, 0)).normalized()
    side = Vector((-d.y, d.x, 0))
    rows = []
    for i in range(segs + 1):
        s = i / segs
        w = width * (math.sin(math.pi * min(1.0, s * 1.15)) ** 0.75) * (0.75 + 0.5 * rnd.random() if 0 < i < segs else 1)
        p = base + d * (length * s) + Vector((0, 0, -droop * length * s * s + length * 0.08 * s))
        ridge = p + Vector((0, 0, fold * w))            # nervio central más alto: la rama no es una tabla
        rows.append((p - side * w, ridge, p + side * w))
    green, green2, snowm = mats_idx
    gi = green if rnd.random() < 0.55 else green2
    # nieve en "almohadillas" continuas: si la rama tiene nieve, cubre su parte interior hasta un largo al azar
    snowy = rnd.random() < snow
    reach = rnd.uniform(0.45, 0.85)
    for i in range(segs):
        a, b = rows[i], rows[i + 1]
        va = [bm.verts.new(v) for v in a]; vb = [bm.verts.new(v) for v in b]
        for k in range(2):
            f = bm.faces.new((va[k], va[k + 1], vb[k + 1], vb[k]))
            s = (i + 0.5) / segs
            f.material_index = snowm if (snowy and s < reach) else gi
    return rows


def build_conifer(name, height, crown_base, radius, whorl_gap, per_whorl, droop, snow, palette, seed,
                  shape='spruce', lod=False):
    reset()
    rnd = random.Random(seed)
    bark = mat('Bark', 0x4a3b31, 0.95)
    m_green, m_green2, m_snow = mat('Needles', palette[0], 0.85), mat('Needles2', palette[1], 0.85), mat('Snow', 0xf2f5f9, 0.7)
    # tronco cónico, algo torcido, con base ensanchada
    bm = bmesh.new()
    seg, rings = (7 if lod else 10), 10
    prev = None
    for r in range(rings + 1):
        t = r / rings
        z = height * t * 0.98
        rad = (0.035 + 0.11 * (1 - t) ** 1.3) * height / 10 * (1.35 if r == 0 else 1)
        off = Vector((0.04 * math.sin(t * 5 + seed), 0.03 * math.cos(t * 4 + seed), 0)) * height / 10
        ring = [bm.verts.new(Vector((math.cos(a) * rad, math.sin(a) * rad, z)) + off)
                for a in [k / seg * math.tau for k in range(seg)]]
        if prev:
            for k in range(seg):
                bm.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k]))
        prev = ring
    link(name + '_trunk', bm, [bark])
    # ramas por verticilos; cada verticilo girado; ramas laterales (sub-frondas) en el modo cercano
    bm = bmesh.new()
    z = height * crown_base
    k = 0
    while z < height * 0.97:
        t = (z - height * crown_base) / (height * (1 - crown_base))
        if shape == 'spruce':
            R = radius * (1 - t) ** 0.95 * (0.85 + 0.3 * rnd.random())
        else:   # pino: copa más redonda arriba y ramas bajas cortas
            R = radius * (math.sin(math.pi * min(1, 0.2 + t * 0.95)) ** 0.8) * (0.8 + 0.4 * rnd.random()) * (1 - t * 0.35)
        n = max(3, int(per_whorl * (1 - t * 0.45) * (0.6 if lod else 1)))
        rot0 = rnd.uniform(0, math.tau)
        for b in range(n):
            a = rot0 + b / n * math.tau + rnd.uniform(-0.25, 0.25)
            dirv = Vector((math.cos(a), math.sin(a), 0))
            L = max(0.25, R * rnd.uniform(0.8, 1.1))
            base = Vector((0, 0, z)) + dirv * 0.05 * height / 10
            dr = droop * (0.7 + 0.6 * rnd.random()) * (1.2 - t * 0.6)
            rows = frond(bm, base, dirv, L, L * (0.32 if shape == 'spruce' else 0.36), dr, seed, 3 if lod else 5, snow * (1 - t * 0.3),
                         (0, 1, 2), rnd)
            if not lod and L > 0.6:      # ramitas laterales que rompen el contorno
                for side_s in (-1, 1):
                    if rnd.random() < 0.75:
                        si = rnd.randint(2, 3)
                        p = rows[si][1]
                        sd = (dirv + Vector((-dirv.y, dirv.x, 0)) * side_s * 0.9).normalized()
                        frond(bm, p, sd, L * 0.42, L * 0.14, dr * 1.2, seed, 3, snow * 0.8, (0, 1, 2), rnd, fold=0.12)
        k += 1
        z += whorl_gap * height / 10 * (0.85 + 0.3 * rnd.random()) * (0.8 + 0.4 * t)
    # punta
    tip = bm.verts.new((0, 0, height * 0.99))
    ring = [bm.verts.new((math.cos(a) * 0.12 * height / 10, math.sin(a) * 0.12 * height / 10, height * 0.9)) for a in [i / 5 * math.tau for i in range(5)]]
    for i in range(5):
        bm.faces.new((ring[i], ring[(i + 1) % 5], tip)).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:                     # que las caras de arriba miren hacia arriba (para la nieve y la luz)
        if f.normal.z < -0.2:
            f.normal_flip()
    link(name + '_crown', bm, [m_green, m_green2, m_snow])
    export(name + ('_lo' if lod else ''))


CONIFERS = {
    # pícea: cónica, densa, ramas que caen; con poca nieve
    'real_spruce': dict(height=10, crown_base=0.07, radius=2.3, whorl_gap=0.42, per_whorl=8, droop=0.55, snow=0.22,
                        palette=(0x1c3326, 0x22402d), seed=11, shape='spruce'),
    # pícea cargada de nieve
    'real_spruce_snow': dict(height=9, crown_base=0.05, radius=2.4, whorl_gap=0.4, per_whorl=8, droop=0.75, snow=0.7,
                             palette=(0x1f3829, 0x25432f), seed=23, shape='spruce'),
    # pino: tronco alto despejado, copa más irregular y redondeada
    'real_pine': dict(height=13, crown_base=0.36, radius=2.8, whorl_gap=0.5, per_whorl=7, droop=0.25, snow=0.25,
                      palette=(0x26412b, 0x2e4a2f), seed=37, shape='pine'),
    # pícea joven/baja y estrecha
    'real_young': dict(height=5, crown_base=0.04, radius=1.5, whorl_gap=0.45, per_whorl=7, droop=0.45, snow=0.45,
                       palette=(0x23402d, 0x2a4832), seed=53, shape='spruce'),
}


# ---------------------------------------------------------------- rocas
def build_rock_real(name, scale, seed, strata, snow_nz, sub=4):
    reset()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=0.5)
    ob = bpy.context.view_layer.objects.active
    off = Vector((seed * 1.7, seed * 2.3, seed * 0.7))
    for v in ob.data.vertices:
        p = v.co.copy()
        n = noise.noise(p * 1.6 + off) * 0.3
        rid = (1 - abs(noise.noise(p * 3.5 + off * 2))) * 0.09          # aristas
        fine = noise.noise(p * 9 + off) * 0.03                              # erosión fina
        q = p * (1 + n + rid + fine)
        if strata:                                                          # estratos: escalones horizontales
            q.z = round(q.z * strata) / strata * 0.6 + q.z * 0.4
        q.z = max(q.z, -0.18)
        v.co = q
    ob.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    me = ob.data
    rock, rock2, snowm = mat('RockReal', 0x6b6a68, 0.92), mat('RockReal2', 0x575a5e, 0.92), mat('Snow', 0xf2f5f9, 0.7)
    me.materials.append(rock); me.materials.append(rock2); me.materials.append(snowm)
    for p in me.polygons:
        c = p.center
        band = noise.noise(Vector((0, 0, c.z * 6)) + off) > 0.05
        snow = p.normal.z > snow_nz + 0.12 * noise.noise(c * 4 + off)
        p.material_index = 2 if snow else (1 if band else 0)
        p.use_smooth = False
    export(name)


# ---------------------------------------------------------------- matorral
def build_shrub_real(name, seed):
    reset()
    rnd = random.Random(seed)
    m_green, m_green2, m_snow = mat('Needles', 0x2a4430, 0.85), mat('Needles2', 0x3a5236, 0.85), mat('Snow', 0xf2f5f9, 0.7)
    bm = bmesh.new()
    for i in range(26):
        a = rnd.uniform(0, math.tau)
        base = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(0.02, 0.25)))
        frond(bm, base, Vector((math.cos(a), math.sin(a), 0)), rnd.uniform(0.5, 0.9), rnd.uniform(0.12, 0.2), rnd.uniform(-0.2, 0.3),
              seed, 4, 0.35, (0, 1, 2), rnd, fold=0.3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < -0.2:
            f.normal_flip()
    link(name, bm, [m_green, m_green2, m_snow])
    export(name)


JOBS = {}
for nm, kw in CONIFERS.items():
    JOBS[nm] = (lambda kw=kw, nm=nm: (build_conifer(nm, **kw), build_conifer(nm, lod=True, **kw)))
JOBS['real_boulder'] = lambda: build_rock_real('real_boulder', (1.4, 1.1, 0.85), 3, 0, 0.55)
JOBS['real_outcrop'] = lambda: build_rock_real('real_outcrop', (2.2, 1.4, 0.7), 8, 7, 0.5)
JOBS['real_slab'] = lambda: build_rock_real('real_slab', (1.0, 0.8, 1.6), 13, 9, 0.7)
JOBS['real_shrub'] = lambda: build_shrub_real('real_shrub', 5)
for k, fn in JOBS.items():
    if not ONLY or k in ONLY:
        fn()
