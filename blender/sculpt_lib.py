# Herramientas de escultura para personajes del juego (Blender 4.x/5.x).
# Formas orgánicas = metaballs fundidas + remesh de vóxeles + suavizado + reducción.
import bpy, bmesh, math, os
from mathutils import Vector

V = Vector
MB = 1 / 0.574            # metaball: radio a usar para obtener un radio de superficie dado (rigidez 2, umbral 0.6)


def lerp(a, b, t):
    return a + (b - a) * t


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


def smooth_shade(ob):
    select_only(ob)
    bpy.ops.object.shade_smooth()


def paint(ob, material, rule):
    """Pinta caras según regla (centro, normal) -> bool."""
    names = [m.name for m in ob.data.materials]
    if material.name not in names:
        ob.data.materials.append(material)
        names.append(material.name)
    idx = names.index(material.name)
    for p in ob.data.polygons:
        if rule(V(p.center), V(p.normal)):
            p.material_index = idx


def blob(name, material, elems, voxel=0.006, target=3000, smooth_iter=6, res=0.006, paints=()):
    """elems: ('ball', c, R) | ('cap', a, b, R) | ('ell', c, R, (sx, sy, sz)); R = radio de superficie (m).
    target = triángulos aproximados del resultado. paints se aplican en alta resolución (bordes limpios)."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.threshold = 0.6
    ob = bpy.data.objects.new(name, mb)
    bpy.context.collection.objects.link(ob)
    for e in elems:
        if e[0] == 'ball':
            el = mb.elements.new(type='BALL'); el.co = V(e[1]); el.radius = e[2] * MB
        elif e[0] == 'cap':
            a, b = V(e[1]), V(e[2]); d = b - a
            el = mb.elements.new(type='CAPSULE'); el.co = (a + b) / 2; el.radius = e[3] * MB
            el.size_x = d.length / 2
            el.rotation = V((1, 0, 0)).rotation_difference(d.normalized())
        else:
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
    for pm, rule in paints:
        paint(me, pm, rule)
    quads = len(me.data.polygons)
    if quads > target / 2:
        d = me.modifiers.new('dec', 'DECIMATE'); d.ratio = (target / 2) / quads
        apply_mods(me)
    smooth_shade(me)
    return me


def surface_tube(name, material, target_ob, points_from, direction, radius, offset=0.004):
    """Tubo fino que se apoya sobre la superficie de otro objeto (cierres, costuras).
    points_from: lista de puntos de origen; direction: hacia dónde se lanza el rayo."""
    pts = []
    for o in points_from:
        hit, loc, nrm, _ = target_ob.ray_cast(V(o), V(direction))
        if hit:
            pts.append(loc + nrm * offset)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    select_only(ob); bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def cast(ob, origin, direction):
    """ray_cast en coordenadas de mundo (sirve aunque el objeto esté movido o girado)."""
    mw = ob.matrix_world; mi = mw.inverted()
    hit, loc, nrm, _ = ob.ray_cast(mi @ V(origin), (mi.to_3x3() @ V(direction)).normalized())
    if not hit:
        return None, None
    return mw @ loc, (mw.to_3x3() @ nrm).normalized()


def _tube_from_points(name, material, pts, radius, cyclic):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 2; cu.use_fill_caps = not cyclic
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    select_only(ob); bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def seam_ring(name, material, target_ob, center, axis, radius, probe=0.4, n=48, offset=0.002, arc=None):
    """Costura que rodea una pieza: rayos desde un círculo exterior hacia el eje, apoyados en la superficie.
    arc=(a0, a1) en radianes deja la costura abierta (solo ese tramo)."""
    center, axis = V(center), V(axis).normalized()
    u = axis.orthogonal().normalized(); w = axis.cross(u)
    a0, a1 = arc if arc else (0, math.tau)
    count = n if not arc else n + 1
    pts = []
    for i in range(count):
        a = a0 + (a1 - a0) * i / n
        o = center + (u * math.cos(a) + w * math.sin(a)) * probe
        loc, nrm = cast(target_ob, o, center - o)
        if loc is not None:
            pts.append(loc + nrm * offset)
    return _tube_from_points(name, material, pts, radius, cyclic=not arc)


def seam_line(name, material, target_ob, origins, direction, radius, offset=0.002):
    """Costura abierta: un rayo por punto de origen en la dirección dada (hacia la superficie)."""
    pts = []
    for o in origins:
        d = direction(o) if callable(direction) else direction
        loc, nrm = cast(target_ob, o, d)
        if loc is not None:
            pts.append(loc + nrm * offset)
    return _tube_from_points(name, material, pts, radius, cyclic=False)


def _frame(target_ob, origin, direction, up):
    """Punto de impacto en la superficie y un marco tangente (t1 ≈ 'arriba', t2 = lado, n = normal)."""
    c, n = cast(target_ob, origin, direction)
    if c is None:
        raise RuntimeError('el rayo no tocó la superficie: %s' % target_ob.name)
    t1 = (V(up) - n * V(up).dot(n)).normalized()
    t2 = t1.cross(n).normalized()          # marco derecho (t2 × t1 = n): el texto no sale en espejo
    return c, n, t1, t2


def conform_patch(name, material, target_ob, origin, direction, up, a, b, roundness=4.0, rings=6, segs=36,
                  offset=0.0025, thick=0.003, outline=None, center_shift=(0, 0)):
    """Parche que sigue la curva de la superficie (bolsillos, rodilleras, dorsal, logos, ventilaciones).
    Contorno = rectángulo redondeado (superelipse) de semiejes a (lado) y b (arriba).
    outline = (material, radio) agrega un ribete/costura alrededor del parche."""
    c, n, t1, t2 = _frame(target_ob, origin, direction, up)
    c = c + t2 * center_shift[0] + t1 * center_shift[1]
    e = 2.0 / roundness
    bm = bmesh.new()

    def surf(p):
        loc, nrm = cast(target_ob, p + n * 0.15, -n)
        return (loc + nrm * offset) if loc is not None else p + n * offset

    center_v = bm.verts.new(surf(c))
    grid = []
    for i in range(segs):
        th = i / segs * math.tau
        ct, st = math.cos(th), math.sin(th)
        x = a * math.copysign(abs(ct) ** e, ct); y = b * math.copysign(abs(st) ** e, st)
        grid.append([bm.verts.new(surf(c + (t2 * x + t1 * y) * (k / rings))) for k in range(1, rings + 1)])
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((center_v, grid[i][0], grid[j][0]))
        for k in range(rings - 1):
            bm.faces.new((grid[i][k], grid[i][k + 1], grid[j][k + 1], grid[j][k]))
    for f in bm.faces:
        if f.normal.dot(n) < 0:
            f.normal_flip()
    outer = [grid[i][-1].co.copy() for i in range(segs)]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = 1
    apply_mods(ob)
    ob.data.materials.append(material)
    smooth_shade(ob)
    parts = [ob]
    if outline:
        om, orad = outline
        parts.append(_tube_from_points(name + '_rim', om, [p + n * thick for p in outer], orad, cyclic=True))
    return parts


def text_on(name, material, target_ob, origin, direction, up, body, size, extrude=0.003, offset=0.004, shift=(0, 0)):
    """Texto 3D apoyado sobre la superficie (números, logos)."""
    c, n, t1, t2 = _frame(target_ob, origin, direction, up)
    c = c + t2 * shift[0] + t1 * shift[1]
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    try:
        cu.font = bpy.data.fonts.load(r'C:\Windows\Fonts\arialbd.ttf', check_existing=True)
    except Exception:
        pass
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    from mathutils import Matrix
    rot = Matrix((t2, t1, n)).transposed().to_4x4()
    ob.matrix_world = Matrix.Translation(c + n * (offset + extrude)) @ rot
    select_only(ob); bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.clear(); ob.data.materials.append(material)
    return ob


def bump_on(name, material, target_ob, origin, direction, up, R, size, offset=0.0, voxel=0.0025, target=300):
    """Pieza pequeña (hebilla, tirador, clip) apoyada y orientada sobre la superficie. size en (lado, arriba, normal)."""
    c, n, t1, t2 = _frame(target_ob, origin, direction, up)
    ob = blob(name, material, [('ell', (0, 0, 0), R, size)], voxel=voxel, target=target)
    from mathutils import Matrix
    rot = Matrix((t2, t1, n)).transposed().to_4x4()
    ob.matrix_world = Matrix.Translation(c + n * (offset + R * size[2] * 0.5)) @ rot
    select_only(ob)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def sphere_patch(name, material, center, scale, radius, az, el, nu, nv, thick, offset=-1, sub=1):
    """Lámina curva sobre un elipsoide. az=0 mira a +Y. el: (abajo, arriba) o función a -> (abajo, arriba)."""
    bm = bmesh.new()
    elf = el if callable(el) else (lambda a: el)
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            a = lerp(az[0], az[1], i / nu)
            lo, hi = elf(a)
            e = lerp(lo, hi, j / nv)
            d = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * radius
            row.append(bm.verts.new(V(center) + V((d.x * scale[0], d.y * scale[1], d.z * scale[2]))))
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
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r0, radius2=r0 if r1 is None else r1, depth=d.length,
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


def helmet_shell(name, material, center, scale, radius, cuts, thick=0.012, seg=48, rings=28):
    """Cáscara de casco: esfera recortada con planos (cuts = [(punto, normal)] se borra el lado negativo)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=(0, 0, 0))
    ob = bpy.context.view_layer.objects.active; ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co,
                               plane_no=V(no).normalized(), clear_inner=True)
    bm.to_mesh(ob.data); bm.free()
    ob.location = center
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = -1
    apply_mods(ob)
    ob.data.materials.append(material)
    smooth_shade(ob)
    return ob


def _boundary_loops(bm):
    """Bordes abiertos de una malla como listas ordenadas de puntos (para ribetes)."""
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    nb = {}
    for e in edges:
        a, b = e.verts
        nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in nb:
        if start in seen:
            continue
        loop, prev, cur = [], None, start
        while cur is not None and cur not in seen:
            seen.add(cur); loop.append(cur.co.copy())
            nxt = [v for v in nb[cur] if v is not prev and v not in seen]
            prev, cur = cur, (nxt[0] if nxt else None)
        if len(loop) > 8:
            loops.append(loop)
    return loops


def sculpted_helmet(name, material, center, radius, deform, cuts, thick=0.013, seg=64, rings=40, rim=None):
    """Casco esculpido: esfera deformada por una función (forma real: nuca, costados planos, ceja),
    recortada con planos, con grosor y ribete de goma en todo el borde (rim = (material, radio))."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=(0, 0, 0))
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for v in bm.verts:
        v.co = deform(v.co.copy())
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co,
                               plane_no=V(no).normalized(), clear_inner=True)
    loops = _boundary_loops(bm)
    bm.to_mesh(ob.data); bm.free()
    ob.location = center
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = -1
    apply_mods(ob)
    ob.data.materials.append(material)
    smooth_shade(ob)
    parts = [ob]
    if rim:
        for k, lp in enumerate(loops):
            parts.append(_tube_from_points(name + '_rim%d' % k, rim[0], [V(center) + p for p in lp], rim[1], cyclic=True))
    return parts


def build_ski(name, x, y0, y1, width, mats, stripe=None, nu=44, nv=3, tip_from=None, thick=0.018):
    """Esquí con entalle, espátula curvada, cola levantada y cantos redondeados.
    mats = (base, top, canto); stripe = (material, ancho) franja pintada al centro."""
    base_mat, top_mat, edge_mat = mats
    L = y1 - y0
    tip0 = tip_from if tip_from is not None else y1 - L * 0.13
    tail0 = y0 + L * 0.05
    bm = bmesh.new()
    grid = []
    for i in range(nu + 1):
        y = lerp(y0, y1, i / nu)
        t = (y - (y0 + y1) / 2) / (L / 2)
        w = width * (0.82 + 0.3 * t * t)
        if y > tip0:
            k = (y - tip0) / (y1 - tip0)
            w *= math.sqrt(max(0.0, 1 - k * k)) * 0.85 + 0.15 * (1 - k)
        if y < tail0:
            k = (tail0 - y) / (tail0 - y0)
            w *= math.sqrt(max(0.0, 1 - k * k)) * 0.8 + 0.2
        z = 0.0
        if y > tip0 - L * 0.03:
            z += (y - tip0 + L * 0.03) ** 2 * (0.10 / (y1 - tip0 + L * 0.03) ** 2)
        if y < tail0 + L * 0.02:
            z += (tail0 + L * 0.02 - y) ** 2 * (0.015 / (tail0 + L * 0.02 - y0) ** 2)
        grid.append([bm.verts.new((x + lerp(-w / 2, w / 2, j / nv), y, z)) for j in range(nv + 1)])
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in (base_mat, top_mat, edge_mat):
        me.materials.append(m)
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = 1
    so.material_offset = 1; so.material_offset_rim = 2
    ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = 1
    apply_mods(ob)
    if stripe:
        sm, sw = stripe
        paint(ob, sm, lambda c, n: n.z > 0.6 and abs(c.x - x) < sw / 2 and y0 + L * 0.2 < c.y < tip0)
    smooth_shade(ob)
    return ob


def join(name, parts):
    """Une varias mallas en una sola (menos objetos que dibujar en el juego; conserva los materiales)."""
    parts = [p for p in parts if p.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def group(name, parts, pivot=(0, 0, 0), parent=None):
    g = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(g)
    g.location = pivot
    if parent:
        g.parent = parent
    bpy.context.view_layer.update()
    for p in parts:
        mw = p.matrix_world.copy()
        p.parent = g
        p.matrix_world = mw
    return g


def export_glb(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
                              use_selection=True)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    heavy = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in meshes), reverse=True)[:6]
    print('EXPORT %s: %d KB, %d tris, %d objetos' % (os.path.basename(path), os.path.getsize(path) // 1024, tris, len(meshes)))
    print('HEAVY', heavy)


def setup_render(bg=(0.62, 0.74, 0.9), ground=True, res=900):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = sc.render.resolution_y = res
    try:
        sc.eevee.taa_render_samples = 48
    except Exception:
        pass
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bgn = w.node_tree.nodes.get('Background')
    bgn.inputs['Color'].default_value = (*bg, 1); bgn.inputs['Strength'].default_value = 0.9
    sun = bpy.data.objects.new('preview_sun', bpy.data.lights.new('preview_sun', 'SUN'))
    sun.data.energy = 3.2; sun.data.angle = 0.15
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(150))
    sc.collection.objects.link(sun)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -0.002))
        g = bpy.context.view_layer.objects.active; g.name = 'preview_ground'
        g.data.materials.append(mat('PreviewSnow', 0xf2f6fb, 0.8))


def render(folder, name, direction, target, dist, lens=55):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.data.lens = lens
    d = V(direction).normalized() * dist
    cam.location = V(target) + d
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    sc.camera = cam
    sc.render.filepath = os.path.join(folder, name + '.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
