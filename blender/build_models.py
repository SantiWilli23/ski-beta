# Modela los assets del juego en Blender y los exporta a GLB.
# Uso: blender --background --factory-startup --python build_models.py -- <carpeta_salida> [assets...]
# Convención: +Y de Blender = hacia adelante (en el juego queda mirando a -z), Z arriba, metros.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, noise

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = set(ARGS[1:])
PREVIEW = os.path.join(OUT, '..', 'refs')


# ---------- utilidades ----------
def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, hexv, rough=0.7, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    rgb = [lin(((hexv >> s) & 255) / 255) for s in (16, 8, 0)]
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*rgb, 1)
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def active():
    return bpy.context.view_layer.objects.active


def finish(ob, material=None, smooth=True):
    if material:
        ob.data.materials.clear()
        ob.data.materials.append(material)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if ob.modifiers:
        bpy.ops.object.convert(target='MESH')
    if smooth:
        bpy.ops.object.shade_smooth()
    return ob


def subsurf(ob, levels=2):
    m = ob.modifiers.new('sub', 'SUBSURF')
    m.levels = m.render_levels = levels
    return ob


def bevel(ob, w=0.03, seg=3):
    m = ob.modifiers.new('bev', 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'NONE'
    return ob


def sphere(loc, r, scale=(1, 1, 1), seg=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r, location=loc)
    ob = active()
    ob.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return ob


def box(loc, size, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = active()
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return ob


def tube(a, b, r, seg=12):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=d.length, location=(a + b) / 2)
    ob = active()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return ob


def ring(center, axis, major, minor, material, squash=1.0):
    """Aro (cuello, puños, franjas, correas) orientado según un eje."""
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=32, minor_segments=8,
                                     location=center)
    ob = active()
    ob.scale = (1, squash, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # solo la escala: el giro es en su sitio
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    return finish(ob, material)


def skin_body(name, verts, edges, radii, material, levels=2):
    """Cuerpo orgánico: esqueleto de vértices + modificador Skin + Subdivisión = formas suaves."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_add(type='SKIN')
    ob.modifiers[-1].use_smooth_shade = True
    sv = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        sv[i].radius = r if isinstance(r, (tuple, list)) else (r, r)
        sv[i].use_root = (i == 0)
    subsurf(ob, levels)
    return finish(ob, material)


def assign_by_normal(ob, top_mat, base_mat, nz=0.5, wobble=0.0, seed=0.0):
    """Caras que miran hacia arriba = nieve; el resto = material base."""
    ob.data.materials.clear()
    ob.data.materials.append(base_mat)
    ob.data.materials.append(top_mat)
    for p in ob.data.polygons:
        c = p.center
        w = wobble * math.sin(math.atan2(c.y, c.x) * 5 + seed) if wobble else 0
        p.material_index = 1 if p.normal.z > nz + w else 0


def export(name, views=None):
    bpy.ops.object.select_all(action='SELECT')
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
                              export_materials='EXPORT', use_selection=False)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'EXPORT {name}: {os.path.getsize(path) // 1024} KB, {tris} tris')
    preview(name, views) if views else preview(name)


def preview(name, views=(('', (0.9, 1.25, 0.55)),)):
    """Render rápido (Workbench) para revisar el modelo, desde una o varias direcciones."""
    for suffix, direction in views:
        preview_one(name + suffix, Vector(direction))


def preview_one(name, direction):
    os.makedirs(PREVIEW, exist_ok=True)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    lo = Vector((min(v[i] for o in meshes for v in [o.matrix_world @ Vector(c) for c in o.bound_box]) for i in range(3)))
    hi = Vector((max(v[i] for o in meshes for v in [o.matrix_world @ Vector(c) for c in o.bound_box]) for i in range(3)))
    c, size = (lo + hi) / 2, (hi - lo).length
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    cam.data.lens = 50
    d = direction.normalized() * size * 1.7
    cam.location = c + d
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_shadows = True
    sh.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 640, 640
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new('w')
    sc.render.filepath = os.path.join(PREVIEW, 'preview_' + name + '.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


# ---------- esquiador (pose de carrera agachado) ----------
def build_skier():
    reset()
    ORANGE, BLUE = 0xff6d12, 0x1f2f86
    jacket = mat('Shirt', ORANGE, 0.55)
    pants = mat('Pants', BLUE, 0.6)
    skin = mat('Skin', 0xf0c39c, 0.6)
    helmetM = mat('Helmet', BLUE, 0.25)
    frameM = mat('GoggleFrame', ORANGE, 0.4)
    lensM = mat('GoggleLens', 0x3fd4ff, 0.1, emit=0.4)
    gloveM = mat('Gloves', BLUE, 0.6)
    bootM = mat('Boots', 0xeef2f6, 0.35)
    skiM = mat('Skis', 0x9aa4b2, 0.3)
    skiTop = mat('SkiTop', 0xe9eef3, 0.3)
    poleM = mat('Poles', 0xe0262b, 0.35)
    zipM = mat('Zipper', BLUE, 0.5)

    head = Vector((0, 0.47, 1.21))
    # pantalón: pelvis ovalada + cada pierna como cadena propia (cadera -> rodilla adelantada -> tobillo)
    finish(sphere((0, -0.02, 0.75), 0.14, (1.05, 0.85, 0.8)), pants)
    for s in (-1, 1):
        skin_body('Leg', [(0.1 * s, -0.02, 0.74), (0.135 * s, 0.31, 0.47), (0.125 * s, 0.07, 0.2)],
                  [(0, 1), (1, 2)], [0.115, 0.085, 0.072], pants)
    # chaqueta: torso inclinado (cadena pelvis -> pecho -> cuello) + brazos con las manos delante de las rodillas
    skin_body('Torso', [(0, -0.02, 0.80), (0, 0.19, 1.02), (0, 0.35, 1.12)], [(0, 1), (1, 2)],
              [(0.18, 0.145), (0.215, 0.17), (0.09, 0.085)], jacket)
    for s in (-1, 1):
        skin_body('Arm', [(0.17 * s, 0.25, 1.06), (0.25 * s, 0.45, 0.88), (0.18 * s, 0.63, 0.79)], [(0, 1), (1, 2)],
                  [0.088, 0.072, 0.06], jacket)
        finish(sphere((0.165 * s, 0.25, 1.05), 0.095), jacket)        # hombro redondo
        ring((0.18 * s, 0.625, 0.79), Vector((0.18 * s, 0.63, 0.79)) - Vector((0.25 * s, 0.45, 0.88)), 0.062, 0.018, zipM)  # puño
    # cuello alto, franja blanca en el pecho y cierre azul
    axis = Vector((0, 0.37, 0.32))
    ring((0, 0.345, 1.115), axis, 0.088, 0.03, zipM)
    ring((0, 0.13, 0.955), axis, 0.196, 0.015, mat('Stripe', 0xffffff, 0.5), squash=0.8)
    z = tube((0, 0.05, 0.93), (0, 0.33, 1.14), 0.012, 8)
    finish(z, zipM)
    # cabeza, casco y gafas
    finish(sphere(head, 0.115, (1, 1.05, 1.05)), skin)
    finish(sphere(head + Vector((0, 0.035, -0.07)), 0.03), skin)   # mentón suave
    finish(sphere(head + Vector((0, 0.118, -0.028)), 0.022, (1, 1.1, 0.9)), skin)   # nariz
    finish(sphere(head + Vector((0, -0.01, 0.15)), 0.035, (0.55, 2.4, 0.6)), mat('HelmetRidge', 0x16236a, 0.3))   # cresta del casco
    ring(head + Vector((0, -0.012, 0.012)), Vector((0, 0, 1)), 0.141, 0.014, mat('Strap', 0x15171c, 0.6), squash=1.08)  # correa de las gafas
    hm = sphere(head + Vector((0, -0.012, 0.02)), 0.138, (1, 1.08, 1))
    bm = bmesh.new(); bm.from_mesh(hm.data)
    cut = [v for v in bm.verts if (v.co.z - head.z) < -0.045 + 0.06 * max(0, (v.co.y - head.y)) / 0.14 and v.co.y > head.y - 0.02]
    bmesh.ops.delete(bm, geom=cut, context='VERTS')     # abre la cara por delante
    bm.to_mesh(hm.data); bm.free()
    finish(hm, helmetM)
    for nm, rr, h, arc, m in (('frame', 0.15, 0.085, 2.4, frameM), ('lens', 0.157, 0.06, 2.0, lensM)):
        bm = bmesh.new()
        segs = 24
        rows = []
        for j in range(2):
            row = []
            for i in range(segs + 1):
                a = -arc / 2 + arc * i / segs
                row.append(bm.verts.new((head.x + math.sin(a) * rr, head.y + math.cos(a) * rr * 1.06, head.z + 0.012 + (j - 0.5) * h)))
            rows.append(row)
        for i in range(segs):
            bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(ob)
        sol = ob.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.012
        finish(ob, m)
    # guantes
    for s in (-1, 1):
        finish(sphere((0.18 * s, 0.67, 0.79), 0.065, (1, 1.2, 1)), gloveM)
        finish(sphere((0.135 * s, 0.68, 0.82), 0.026, (1, 1.4, 1)), gloveM)    # pulgar
    # botas, esquís y bastones
    for s in (-1, 1):
        x = 0.125 * s
        b = box((x, 0.08, 0.13), (0.13, 0.3, 0.2), rot=(-0.3, 0, 0))
        bevel(b, 0.045, 4)
        finish(b, bootM)
        cuff = box((x, 0.04, 0.24), (0.14, 0.17, 0.14), rot=(-0.3, 0, 0)); bevel(cuff, 0.05, 4); finish(cuff, bootM)
        buckle = mat('Buckle', 0x2a2f38, 0.3)
        for (by, bz) in ((0.14, 0.17), (0.08, 0.25)):
            bk2 = box((x, by, bz), (0.145, 0.03, 0.02), rot=(-0.3, 0, 0)); bevel(bk2, 0.008, 2); finish(bk2, buckle)
        finish(box((x, 0.08, 0.05), (0.095, 0.36, 0.035)), buckle, smooth=False)   # fijación
        sk = box((x, 0.12, 0.025), (0.09, 1.75, 0.025))
        bm = bmesh.new(); bm.from_mesh(sk.data)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 0.5], cuts=14)
        for v in bm.verts:
            t = v.co.y - 0.78
            if t > 0:
                v.co.z += t * t * 2.6          # punta curvada
        bm.to_mesh(sk.data); bm.free()
        bevel(sk, 0.008, 2)
        finish(sk, skiM)
        top = box((x, 0.05, 0.04), (0.07, 1.3, 0.006))
        finish(top, skiTop, smooth=False)
        # bastón bajo el brazo: de la mano hacia atrás y arriba (posición de carrera)
        hand, end = Vector((0.18 * s, 0.67, 0.79)), Vector((0.32 * s, -0.5, 1.02))
        finish(tube(hand + (end - hand).normalized() * -0.08, end, 0.011, 8), poleM)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.008, location=hand + (end - hand) * 0.93)
        bk = active(); bk.rotation_mode = 'QUATERNION'
        bk.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((end - hand).normalized())
        finish(bk, poleM)
    export('skier', views=(('', (0.9, 1.25, 0.55)), ('_front', (0.15, 1, 0.25)), ('_back', (0.2, -1, 0.45))))


# ---------- pinos (capas onduladas con nieve encima) ----------
def tier_mesh(name, z0, radius, height, seg, rings, seed, snow_line=0.3, green=0x2f6e4a, lobes=9, droop_k=0.07):
    bm = bmesh.new()
    grid = []
    for k in range(rings):
        t = k / rings
        row = []
        for i in range(seg):
            a = i / seg * math.tau
            wave = 1 + 0.09 * math.sin(a * lobes + seed) * (1 - t)
            r = radius * (1 - t) ** 1.05 * (1 + 0.35 * t * (1 - t)) * wave
            droop = droop_k * radius * (0.5 + 0.5 * math.sin(a * lobes + seed)) * (1 - t) ** 3
            row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z0 + t * height - droop)))
        grid.append(row)
    apex = bm.verts.new((0, 0, z0 + height))
    under = bm.verts.new((0, 0, z0 + height * 0.28))
    is_snow = lambda t, i: 1 if t > snow_line + 0.12 * math.sin(i / seg * math.tau * 5 + seed) else 0
    for k in range(rings - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((grid[k][i], grid[k][j], grid[k + 1][j], grid[k + 1][i]))
            f.material_index = is_snow((k + 0.5) / rings, i)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((grid[-1][i], grid[-1][j], apex)).material_index = 1
        bm.faces.new((grid[0][j], grid[0][i], under)).material_index = 0   # parte de abajo cóncava
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(mat('Green', green, 0.8)); me.materials.append(mat('Snow', 0xf6f9fd, 0.5))
    return finish(ob)


def build_pine(name, tiers, green=0x2f6e4a, snow_line=0.3, lobes=9, droop_k=0.07, trunk_h=0.6):
    reset()
    trunk = tube((0, 0, 0), (0, 0, tiers[0][0] + trunk_h), 0.13, 10)
    bm = bmesh.new(); bm.from_mesh(trunk.data)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= 0.7; v.co.y *= 0.7
    bm.to_mesh(trunk.data); bm.free()
    finish(trunk, mat('Wood', 0x6b4a2f, 0.9))
    for n, (z0, r, h) in enumerate(tiers):
        tier_mesh(f'tier{n}', z0, r, h, 22, 5, n * 1.7, snow_line, green, lobes, droop_k)
    export(name)


# ---------- pinos v2: ramas en puntas que cuelgan, nieve sobre las caras de arriba ----------
def tier_mesh2(name, z0, radius, height, seed, snow, green, lobes, droop_k, tilt, seg=None, rings=6):
    seg = seg or lobes * (2 if LOD['on'] else 3)   # 3 vértices por punta de rama: basta para la silueta y mantiene pocos polígonos
    if LOD['on']:
        rings = 3
    """Un piso de ramas: borde en puntas irregulares (no un cono liso), puntas caídas y nieve
    solo donde la cara mira hacia arriba. snow: 0 = casi sin nieve, 1 = cargado."""
    rnd = random.Random(seed * 1000)
    jit = [1 + rnd.uniform(-0.08, 0.08) for _ in range(seg)]
    bm = bmesh.new()
    grid = []
    for k in range(rings):
        t = k / rings
        row = []
        for i in range(seg):
            a = i / seg * math.tau
            tip = (0.5 + 0.5 * math.cos(a * lobes + seed)) ** 3          # puntas marcadas, no ondas
            r = radius * (1 - t) ** 1.08 * (1 + 0.32 * t * (1 - t)) * (0.86 + 0.24 * tip * (1 - t) ** 0.5) * jit[i]
            droop = droop_k * radius * (0.3 + 0.7 * tip) * (1 - t) ** 2.5
            row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z0 + t * height - droop)))
        grid.append(row)
    apex = bm.verts.new((0, 0, z0 + height))
    under = bm.verts.new((0, 0, z0 + height * 0.3))
    for k in range(rings - 1):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((grid[k][i], grid[k][j], grid[k + 1][j], grid[k + 1][i]))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((grid[-1][i], grid[-1][j], apex))
        bm.faces.new((grid[0][j], grid[0][i], under)).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    # la nieve cubre la parte de arriba de cada piso con un borde ondulado y continuo (no parches sueltos)
    for f in bm.faces:
        c = f.calc_center_median()
        t = (c.z - z0) / height
        a = math.atan2(c.y, c.x)
        line = 0.8 - snow * 0.7 + 0.09 * math.sin(a * 3 + seed) + 0.05 * math.sin(a * 7 + seed * 2)
        f.material_index = 1 if snow > 0.08 and f.normal.z > 0.2 and t > line else 0
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(mat('Green', green, 0.8)); me.materials.append(mat('Snow', 0xf6f9fd, 0.5))
    ob.rotation_euler = (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(0, math.tau))
    return finish(ob)


LOD = {'on': False}   # versión lejana: menos vértices por piso, sin copos sueltos


def build_pine2(name, n, base, top, r0, r1, h0, h1, snow=0.5, green=0x2f6e4a, lobes=8, droop_k=0.09,
                trunk_h=0.5, clumps=0, tilt=0.05, seed=1):
    """Pino de n pisos entre las alturas base y top; radios de r0 (abajo) a r1 (arriba)."""
    if LOD['on']:
        name, clumps = name + '_lo', 0
    reset()
    rnd = random.Random(seed)
    trunk = tube((0, 0, 0), (0, 0, base + trunk_h + 0.8), 0.14, 10)
    bm = bmesh.new(); bm.from_mesh(trunk.data)
    for v in bm.verts:
        k = max(0.0, v.co.z) / (base + trunk_h + 0.8)
        v.co.x *= 1 - 0.5 * k; v.co.y *= 1 - 0.5 * k
        v.co.x += 0.04 * math.sin(v.co.z * 2.1 + seed)
    bm.to_mesh(trunk.data); bm.free()
    finish(trunk, mat('Wood', 0x5b3f29, 0.9))
    tiers = []
    for k in range(n):
        u = k / max(1, n - 1)
        z = base + (top - base) * u ** 0.92
        r = r0 + (r1 - r0) * u ** 0.85
        h = h0 + (h1 - h0) * u
        tier_mesh2(f'tier{k}', z, r * rnd.uniform(0.93, 1.07), h, seed * 3.1 + k * 1.7, snow, green, lobes, droop_k, tilt)
        tiers.append((z, r, h))
    # copos acumulados en las puntas de las ramas (solo los pinos cargados de nieve)
    sm = mat('Snow', 0xf6f9fd, 0.5)
    for c in range(clumps):
        z, r, h = tiers[rnd.randrange(0, max(1, n - 1))]
        a = rnd.uniform(0, math.tau); rr = r * rnd.uniform(0.4, 0.6)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.16, 0.24),
                                              location=(math.cos(a) * rr, math.sin(a) * rr, z + h * (1 - rr / r) ** 0.95 - 0.06))
        o = active(); o.scale = (1.35, 1.35, 0.6)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        finish(o, sm)
    export(name)


# ---------- roca y arbusto ----------
def build_rock():
    reset()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.5)
    ob = active()
    for v in ob.data.vertices:
        p = v.co.copy()
        n = noise.noise(p * 2.2 + Vector((3.1, 1.7, 0.3))) * 0.22 + noise.noise(p * 5.0) * 0.06
        v.co = p * (1 + n)
        v.co.z = max(v.co.z, -0.22)
    ob.scale = (1.35, 1.1, 0.8)
    bpy.ops.object.transform_apply(scale=True)
    subsurf(ob, 1)
    finish(ob)
    assign_by_normal(ob, mat('Snow', 0xf6f9fd, 0.5), mat('Rock', 0x6e7684, 0.85), nz=0.55, wobble=0.12)
    export('rock')


def build_bush():
    reset()
    parts = []
    for n, (x, y, z, r) in enumerate(((0, 0, 0.3, 0.42), (0.32, 0.1, 0.22, 0.3), (-0.3, -0.05, 0.24, 0.32), (0.05, 0.3, 0.2, 0.28))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3 if n == 0 else 2, radius=r, location=(x, y, z))
        o = active()
        for v in o.data.vertices:
            v.co *= 1 + noise.noise(v.co * 4 + Vector((x, y, 7))) * 0.15
        parts.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = finish(active())
    assign_by_normal(ob, mat('Snow', 0xf6f9fd, 0.5), mat('Green', 0x2f6e4a, 0.8), nz=0.45, wobble=0.1)
    export('bush')


# ---------- chalet de troncos ----------
def build_chalet():
    reset()
    wood, wood2 = mat('Wood', 0x8a5a3a, 0.85), mat('WoodDark', 0x6f4529, 0.85)
    stone, snow = mat('Stone', 0x8a8f99, 0.9), mat('Snow', 0xf6f9fd, 0.5)
    glow, frame, door = mat('Window', 0xffd98a, 0.4, emit=2.0), mat('Frame', 0xf2efe8, 0.6), mat('Door', 0x4a2f1c, 0.8)
    W, D, H, R = 10.0, 8.0, 3.4, 0.2
    b = box((0, 0, 0.3), (W + 0.6, D + 0.6, 0.6)); bevel(b, 0.08, 2); finish(b, stone)
    for k in range(int(H / (R * 1.8))):
        z = 0.6 + R + k * R * 1.8
        m = wood if k % 2 else wood2
        for y in (-D / 2, D / 2):
            finish(tube((-W / 2 - 0.35, y, z), (W / 2 + 0.35, y, z), R, 12), m)
        for x in (-W / 2, W / 2):
            finish(tube((x, -D / 2 - 0.35, z + R * 0.9), (x, D / 2 + 0.35, z + R * 0.9), R, 12), m)
    top = 0.6 + H
    # hastiales triangulares (frente y fondo) y techo a dos aguas con nieve
    pitch, ridge = math.radians(38), top + (W / 2 + 0.6) * math.tan(math.radians(38))
    for y in (-D / 2, D / 2):
        bm = bmesh.new()
        vs = [bm.verts.new(c) for c in ((-W / 2, y, top), (W / 2, y, top), (0, y, ridge - 0.15))]
        bm.faces.new(vs)
        me = bpy.data.meshes.new('gable'); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new('gable', me); bpy.context.collection.objects.link(ob)
        s = ob.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.3
        finish(ob, wood, smooth=False)
    slope = (W / 2 + 0.9) / math.cos(pitch)
    for s in (-1, 1):
        cx = s * (W / 2 + 0.9) / 2
        cz = ridge - (W / 2 + 0.9) / 2 * math.tan(pitch)
        r = box((cx, 0, cz), (slope, D + 1.6, 0.25), rot=(0, s * pitch, 0)); bevel(r, 0.05, 2); finish(r, wood2, smooth=False)
        # capa de nieve desplazada según la normal del faldón
        nx, nz = s * math.sin(pitch), math.cos(pitch)
        sn = box((cx + nx * 0.22, 0, cz + nz * 0.22), (slope * 0.98, D + 1.75, 0.22), rot=(0, s * pitch, 0))
        bevel(sn, 0.1, 4); finish(sn, snow)
    # chimenea
    c = box((2.2, 1.2, ridge - 0.6), (0.9, 0.9, 2.2)); bevel(c, 0.05, 2); finish(c, stone, smooth=False)
    cc = box((2.2, 1.2, ridge + 0.55), (1.05, 1.05, 0.22)); bevel(cc, 0.09, 4); finish(cc, snow)
    # frente (-Y): puerta y ventanas iluminadas
    fy = -D / 2 - R - 0.02
    finish(box((0, fy, 0.6 + 1.2), (1.4, 0.12, 2.4)), door, smooth=False)
    for x in (-2.8, 2.8):
        finish(box((x, fy - 0.01, 2.3), (1.7, 0.1, 1.3)), frame, smooth=False)
        finish(box((x, fy - 0.05, 2.3), (1.45, 0.1, 1.05)), glow, smooth=False)
    finish(box((0, fy - 0.05, ridge - 1.6), (1.2, 0.1, 0.9)), glow, smooth=False)
    export('chalet')


# ---------- textos 3D (carteles de los edificios) ----------
def text3d(body, loc, size, material, rot=(math.pi / 2, 0, 0), extrude=0.03):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = active(); ob.data.body = body; ob.data.size = size; ob.data.extrude = extrude
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'
    bpy.ops.object.convert(target='MESH')
    return finish(ob, material, smooth=False)


def snow_slab(loc, size, rot=(0, 0, 0)):
    """Capa de nieve redondeada (techos, bordes)."""
    s = box(loc, size, rot); bevel(s, min(size) * 0.45, 4)
    return finish(s, mat('Snow', 0xf6f9fd, 0.5))


# ---------- estación del telesilla: la rueda grande queda a 9 m (altura del cable en el juego) ----------
# +Y = detrás de la rueda (el edificio); el cable sale hacia -Y
def build_lift_station():
    reset()
    concrete, wood, dark = mat('Concrete', 0x9aa1ad, 0.9), mat('Wood', 0x8a5a3a, 0.85), mat('WoodDark', 0x5a3a24, 0.85)
    steel, red, glass = mat('Steel', 0x5b6573, 0.4), mat('LiftRed', 0xd7352b, 0.45), mat('Window', 0xa9d8ff, 0.15, emit=0.5)
    frame, white = mat('Frame', 0xf2efe8, 0.6), mat('SignWhite', 0xffffff, 0.5)
    b = box((0, 4.5, -1.0), (11, 9, 4.0)); bevel(b, 0.1, 2); finish(b, concrete, smooth=False)       # zócalo (se entierra en la ladera)
    w = box((0, 4.8, 2.9), (10, 7.6, 3.8)); bevel(w, 0.05, 2); finish(w, wood, smooth=False)
    for k in range(17):                                                                              # tablas verticales del frente
        finish(box((-4.8 + k * 0.6, 0.97, 2.9), (0.09, 0.08, 3.8)), dark, smooth=False)
    finish(box((0, 0.93, 3.1), (7.6, 0.12, 1.3)), frame, smooth=False)                               # ventanal con marco
    finish(box((0, 0.88, 3.1), (7.3, 0.1, 1.08)), glass, smooth=False)
    for x in (-2.4, 0, 2.4):
        finish(box((x, 0.85, 3.1), (0.1, 0.1, 1.1)), frame, smooth=False)
    finish(box((3.4, 0.92, 1.95), (1.3, 0.12, 2.1)), dark, smooth=False)                             # puerta
    r = box((0, 4.8, 5.05), (11.2, 8.8, 0.35), (math.radians(4), 0, 0)); bevel(r, 0.05, 2); finish(r, dark, smooth=False)
    snow_slab((0, 4.8, 5.32), (11.0, 8.6, 0.32), (math.radians(4), 0, 0))
    # brazo de acero que sostiene la rueda, delante del edificio
    for x in (-0.5, 0.5):
        finish(tube((x, 1.5, 5.2), (x * 0.4, -0.2, 8.6), 0.16, 10), steel)
        finish(tube((x, 3.5, 5.2), (x * 0.4, -0.2, 8.6), 0.12, 10), steel)
    finish(tube((0, -0.2, 8.2), (0, -0.2, 9.5), 0.22, 16), steel)                                    # eje
    bpy.ops.mesh.primitive_torus_add(major_radius=1.5, minor_radius=0.09, major_segments=48, minor_segments=8, location=(0, -0.2, 9.0))
    finish(active(), red)                                                                            # rueda (el cable pasa por x = ±1.5)
    for k in range(8):
        a = k / 8 * math.tau
        finish(tube((0, -0.2, 9.0), (math.cos(a) * 1.45, -0.2 + math.sin(a) * 1.45, 9.0), 0.04, 6), steel)
    # capota roja sobre la rueda, con nieve
    hood = sphere((0, -0.2, 9.55), 1.8, (1.0, 1.0, 0.32), seg=32, rings=12)
    bm = bmesh.new(); bm.from_mesh(hood.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 9.5], context='VERTS')
    bm.to_mesh(hood.data); bm.free()
    sol = hood.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.06
    finish(hood, red)
    snow_slab((0, -0.2, 10.12), (1.8, 1.8, 0.22))
    # cartel
    finish(box((0, 0.85, 4.3), (5.2, 0.12, 0.55)), red, smooth=False)
    text3d('TELESILLA AGUILA', (0, 0.74, 4.3), 0.4, white)
    export('lift_station', views=(('', (0.9, -1.1, 0.5)),))


# ---------- cabaña con techo en A, fachada de vidrio y balcón ----------
def build_aframe():
    reset()
    wood, dark, stone = mat('Wood', 0x9a6a44, 0.85), mat('WoodDark', 0x5a3a24, 0.85), mat('Stone', 0x8a8f99, 0.9)
    glass, frame, roof = mat('Window', 0xffd98a, 0.3, emit=1.6), mat('Frame', 0xf2efe8, 0.6), mat('Roof', 0x3b2f2a, 0.8)
    W, D, Hh = 7.0, 9.0, 7.2
    finish(box((0, 0, 0.35), (W + 0.8, D + 0.8, 0.7)), stone, smooth=False)
    # cuerpo triangular (prisma) con frente y fondo
    bm = bmesh.new()
    f = [bm.verts.new(c) for c in ((-W / 2, -D / 2, 0.7), (W / 2, -D / 2, 0.7), (0, -D / 2, 0.7 + Hh))]
    k = [bm.verts.new(c) for c in ((-W / 2, D / 2, 0.7), (W / 2, D / 2, 0.7), (0, D / 2, 0.7 + Hh))]
    bm.faces.new(f[::-1]); bm.faces.new(k)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((f[i], f[j], k[j], k[i]))
    me = bpy.data.meshes.new('body'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('body', me); bpy.context.collection.objects.link(ob); finish(ob, wood, smooth=False)
    # faldones del techo (sobresalen) y nieve encima
    ang = math.atan2(Hh, W / 2); L = math.hypot(W / 2, Hh) + 0.9
    for s in (-1, 1):
        cx, cz = s * (W / 4 + 0.15), 0.7 + Hh / 2 - 0.25
        rot = (0, -s * (math.pi / 2 - ang), 0)
        r = box((cx, 0, cz), (0.28, D + 1.4, L), rot); bevel(r, 0.04, 2); finish(r, roof, smooth=False)
        nx, nz = s * math.sin(math.pi / 2 - ang), math.cos(math.pi / 2 - ang)
        snow_slab((cx + nx * 0.22, 0, cz + nz * 0.22 + 0.25), (0.24, D + 1.5, L * 0.86), rot)
    # fachada de vidrio con montantes
    bm = bmesh.new()
    g = [bm.verts.new(c) for c in ((-W / 2 + 0.7, -D / 2 - 0.04, 1.2), (W / 2 - 0.7, -D / 2 - 0.04, 1.2), (0, -D / 2 - 0.04, 0.7 + Hh - 1.1))]
    bm.faces.new(g)
    me = bpy.data.meshes.new('glass'); bm.to_mesh(me); bm.free()
    go = bpy.data.objects.new('glass', me); bpy.context.collection.objects.link(go); finish(go, glass, smooth=False)
    for x in (-1.6, 0, 1.6):
        top = 0.7 + Hh - 1.1 - abs(x) * (Hh - 1.6) / (W / 2 - 0.7)
        finish(tube((x, -D / 2 - 0.1, 1.2), (x, -D / 2 - 0.1, top), 0.06, 6), frame)
    for z in (2.6, 4.2):
        hw = (W / 2 - 0.7) * (1 - (z - 1.2) / (Hh - 1.6))
        finish(tube((-hw, -D / 2 - 0.1, z), (hw, -D / 2 - 0.1, z), 0.06, 6), frame)
    # balcón con baranda
    finish(box((0, -D / 2 - 0.9, 2.9), (W - 1.0, 1.8, 0.18)), dark, smooth=False)
    for x in [(-W / 2 + 0.6) + i * 0.5 for i in range(12)]:
        finish(tube((x, -D / 2 - 1.75, 2.95), (x, -D / 2 - 1.75, 3.85), 0.03, 6), dark)
    finish(tube((-W / 2 + 0.5, -D / 2 - 1.75, 3.85), (W / 2 - 0.5, -D / 2 - 1.75, 3.85), 0.05, 6), dark)
    snow_slab((0, -D / 2 - 0.9, 3.05), (W - 1.1, 1.7, 0.14))
    finish(box((0, -D / 2 - 0.05, 1.5), (1.2, 0.12, 1.9)), dark, smooth=False)          # puerta bajo el balcón
    c = box((1.4, 1.5, 0.7 + Hh * 0.8), (0.8, 0.8, 2.4)); bevel(c, 0.04, 2); finish(c, stone, smooth=False)
    snow_slab((1.4, 1.5, 0.7 + Hh * 0.8 + 1.25), (0.95, 0.95, 0.2))
    export('aframe', views=(('', (0.9, -1.2, 0.5)),))


# ---------- caseta de patrulla de pistas ----------
def build_hut():
    reset()
    red, white, dark, glass = mat('HutRed', 0xc9302c, 0.6), mat('SignWhite', 0xffffff, 0.5), mat('WoodDark', 0x5a3a24, 0.85), mat('Window', 0xffe3a0, 0.3, emit=1.2)
    finish(box((0, 0, 0.2), (4.2, 3.4, 0.4)), mat('Concrete', 0x9aa1ad, 0.9), smooth=False)
    b = box((0, 0, 1.7), (3.8, 3.0, 2.6)); bevel(b, 0.05, 2); finish(b, red, smooth=False)
    for k in range(7):
        finish(box((0, -1.52, 0.6 + k * 0.38), (3.82, 0.04, 0.05)), mat('HutRedDark', 0x9d2320, 0.6), smooth=False)
    r = box((0, 0, 3.15), (4.6, 3.8, 0.25), (math.radians(-6), 0, 0)); bevel(r, 0.04, 2); finish(r, dark, smooth=False)
    snow_slab((0, 0, 3.38), (4.5, 3.7, 0.28), (math.radians(-6), 0, 0))
    finish(box((-0.9, -1.55, 1.3), (0.9, 0.1, 2.0)), dark, smooth=False)
    finish(box((0.8, -1.55, 2.0), (1.3, 0.08, 0.9)), white, smooth=False)
    finish(box((0.8, -1.6, 2.0), (1.1, 0.08, 0.72)), glass, smooth=False)
    finish(box((0, -1.6, 2.85), (2.6, 0.08, 0.42)), white, smooth=False)
    text3d('PATRULLA', (0, -1.66, 2.85), 0.3, red)
    export('hut', views=(('', (0.9, -1.2, 0.5)),))


# ---------- rocas y arbustos extra ----------
def build_rock2(name, scale, seed, nz, lumps=1):
    reset()
    parts = []
    rnd = random.Random(seed)
    for k in range(lumps):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.5 * (1 if k == 0 else rnd.uniform(0.45, 0.7)),
                                              location=((rnd.uniform(-0.6, 0.6) if k else 0), (rnd.uniform(-0.5, 0.5) if k else 0), 0))
        ob = active(); off = Vector((seed * 3.1, seed * 1.7, k * 5.3))
        for v in ob.data.vertices:
            p = v.co.copy() - ob.location * 0
            n = noise.noise(p * 2.0 + off) * 0.26 + noise.noise(p * 5.5 + off) * 0.07
            facet = abs(noise.noise(p * 1.2 + off * 2)) * 0.12            # caras rotas (no un huevo)
            v.co = p * (1 + n - facet)
            v.co.z = max(v.co.z, -0.2)
        parts.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    ob = active(); ob.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    subsurf(ob, 1); finish(ob)
    assign_by_normal(ob, mat('Snow', 0xf6f9fd, 0.5), mat('Rock', 0x6a7280, 0.85), nz=nz, wobble=0.14, seed=seed)
    export(name)


def build_shrub(name, snowy):
    reset()
    parts = []
    rnd = random.Random(7 if snowy else 3)
    for k in range(6 if snowy else 9):
        r = rnd.uniform(0.18, 0.34) * (1.2 if k == 0 else 1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.35, 0.35), r * 0.7 + rnd.uniform(0, 0.25)))
        o = active()
        for v in o.data.vertices:
            v.co *= 1 + noise.noise(v.co * 6 + Vector((k, 3, 1))) * 0.2
        parts.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = finish(active())
    assign_by_normal(ob, mat('Snow', 0xf6f9fd, 0.5), mat('Green', 0x2c5e44 if snowy else 0x3b6b3f, 0.8), nz=0.15 if snowy else 0.6,
                     wobble=0.12)
    export(name)


# ---------- espectador de pie, animando ----------
def build_spectator():
    reset()
    shirt, pants, skin = mat('Shirt', 0xe8412c, 0.6), mat('Pants', 0x23375a, 0.7), mat('Skin', 0xf0c39c, 0.6)
    hat, boots = mat('Hat', 0xffffff, 0.8), mat('Boots', 0x3a2b22, 0.7)
    finish(sphere((0, 0, 0.92), 0.17, (1.05, 0.8, 0.75)), pants)
    for s in (-1, 1):
        skin_body('Leg', [(0.1 * s, 0, 0.92), (0.11 * s, 0.02, 0.48), (0.11 * s, 0, 0.1)], [(0, 1), (1, 2)],
                  [0.11, 0.08, 0.07], pants)
    skin_body('Jacket', [(0, 0, 0.95), (0, 0, 1.3), (0, 0, 1.48), (0.2, 0, 1.4), (0.3, 0.05, 1.65), (0.28, 0.08, 1.92),
                         (-0.2, 0, 1.4), (-0.27, 0.12, 1.15), (-0.2, 0.22, 1.02)],
              [(0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (1, 6), (6, 7), (7, 8)],
              [(0.19, 0.15), (0.21, 0.16), 0.08, 0.09, 0.075, 0.065, 0.09, 0.075, 0.065], shirt)
    h = Vector((0, 0.01, 1.66))
    finish(sphere(h, 0.13, (1, 1, 1.08)), skin)
    bh = sphere(h + Vector((0, -0.01, 0.04)), 0.14)
    bm = bmesh.new(); bm.from_mesh(bh.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < h.z + 0.02], context='VERTS')
    bm.to_mesh(bh.data); bm.free()
    finish(bh, hat)
    finish(sphere(h + Vector((0, -0.01, 0.2)), 0.05), hat)
    for s in (-1, 1):
        finish(sphere((0.28 * s if s > 0 else -0.2, 0.08 if s > 0 else 0.22, 1.95 if s > 0 else 1.0), 0.06), skin)
        bb = box((0.11 * s, 0.04, 0.06), (0.13, 0.24, 0.12)); bevel(bb, 0.04, 3); finish(bb, boots)
    export('spectator')


BUILDERS = {
    'skier': build_skier,
    # familia de pinos v2 (misma especie, distinta forma y cantidad de nieve)
    'pine': lambda: build_pine2('pine', 6, 0.5, 3.3, 1.35, 0.42, 1.3, 0.85, snow=0.5, green=0x2c6a49, lobes=8, seed=1),
    'pine_small': lambda: build_pine2('pine_small', 4, 0.35, 1.6, 0.95, 0.4, 1.0, 0.75, snow=0.6, green=0x31704c, lobes=7, seed=2),
    # abeto alto y delgado, verde azulado oscuro, poca nieve
    'spruce': lambda: build_pine2('spruce', 9, 0.6, 4.6, 0.95, 0.28, 1.0, 0.7, snow=0.3, green=0x22553f, lobes=10, droop_k=0.07,
                                  seed=3),
    # pino ancho y bajo, cargado de nieve
    'fir': lambda: build_pine2('fir', 5, 0.4, 2.4, 1.6, 0.5, 1.3, 0.85, snow=0.9, green=0x377650, lobes=7, droop_k=0.13,
                               trunk_h=0.3, clumps=10, seed=4),
    # muy alto y estrecho (columna), casi sin nieve
    'pine_tall': lambda: build_pine2('pine_tall', 11, 0.9, 6.2, 0.8, 0.22, 0.95, 0.6, snow=0.18, green=0x1f4d3a, lobes=8,
                                     droop_k=0.06, trunk_h=0.8, tilt=0.03, seed=5),
    # frondoso y ancho, muchos pisos tupidos
    'pine_wide': lambda: build_pine2('pine_wide', 8, 0.35, 3.6, 1.9, 0.45, 1.25, 0.75, snow=0.55, green=0x2a6446, lobes=9,
                                     droop_k=0.1, trunk_h=0.2, tilt=0.07, seed=6),
    # cargado de nieve: pisos casi blancos y copos en las puntas
    'pine_heavy': lambda: build_pine2('pine_heavy', 6, 0.45, 3.0, 1.45, 0.4, 1.25, 0.85, snow=1.0, green=0x2f6a4a, lobes=7,
                                      droop_k=0.15, clumps=16, seed=7),
    # pocas ramas y sin nieve: árbol joven/ralo para romper la repetición
    'pine_bare': lambda: build_pine2('pine_bare', 6, 0.7, 3.4, 1.05, 0.34, 0.95, 0.75, snow=0.12, green=0x2d5a3e, lobes=6,
                                     droop_k=0.12, trunk_h=0.7, tilt=0.06, seed=8),
    'rock': build_rock,
    'bush': build_bush,
    'chalet': build_chalet,
    'spectator': build_spectator,
    'lift_station': build_lift_station,
    'aframe': build_aframe,
    'hut': build_hut,
    'rock_flat': lambda: build_rock2('rock_flat', (1.7, 1.25, 0.5), 2, 0.45),
    'rock_tall': lambda: build_rock2('rock_tall', (0.85, 0.75, 1.45), 5, 0.7),
    'rock_group': lambda: build_rock2('rock_group', (1.3, 1.1, 0.85), 9, 0.55, lumps=4),
    'bush_snow': lambda: build_shrub('bush_snow', True),
    'shrub': lambda: build_shrub('shrub', False),
}
for k, fn in BUILDERS.items():
    if not ONLY or k in ONLY:
        fn()
# versiones lejanas (_lo) de los pinos: se piden como "lod"
if 'lod' in ONLY:
    LOD['on'] = True
    for k in ('pine', 'pine_small', 'spruce', 'fir', 'pine_tall', 'pine_wide', 'pine_heavy', 'pine_bare'):
        BUILDERS[k]()
