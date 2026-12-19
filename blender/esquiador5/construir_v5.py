"""Esquiador v5 (hiperrealista liviano): rehace el v3a con ~40 mil triángulos en vez de ~340 mil.

Método (investigación 3D, secciones modelado/esquiador): alta resolución -> baja resolución con el mismo esqueleto de 16 huesos
-> UV en atlas -> hornear en Cycles (Selected to Active) mapa de normales y color sin luz -> GLB con Draco y texturas JPEG.
El alta resolución ES el v3a (con los ajustes de cadera y bajo de chaqueta que el juego le hacía al cargar, portados aquí).

Uso:  blender -b --factory-startup -P blender/esquiador5/construir_v5.py -- <skier_v3a.glb> <salida.glb> [carpeta_trabajo] [paso]
paso: todo (por defecto) | bake | export
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = ARGS[0], ARGS[1]
WORK = ARGS[2] if len(ARGS) > 2 else os.path.join(os.path.dirname(OUT), 'v5work')
PASO = ARGS[3] if len(ARGS) > 3 else 'todo'
NIVEL = ARGS[4] if len(ARGS) > 4 else 'baja'   # baja: ~40 mil triángulos; ultra: ~150 mil con la misma silueta y más detalle (el rendimiento no limita el diseño)
ESC = 3.8 if NIVEL == 'ultra' else 1.0
WORK = os.path.abspath(WORK); SRC = os.path.abspath(SRC); OUT = os.path.abspath(OUT)
os.makedirs(WORK, exist_ok=True)

# triángulos objetivo por material (presupuesto del PDF: 25 a 40 mil)
BUDGET = dict(Shirt=6500, JacketSeam=2400, Pants=5500, PantSeam=1800, PantCuff=700, Collar=1800, Strap=1400, Zipper=600,
              Skin=4200, Eye=260, Iris=160, Helmet=2600, HelmetRidge=700, Vent=400, GoggleFrame=1200, GoggleLens=500,
              Gloves=1800, GloveSeam=700, Boots=3000, BootSole=1400, BootStrap=1100, Metal=1400, SkiOrange=200)
GROUPS = {
    'body': (2560 if NIVEL == 'ultra' else 1536, ['Shirt', 'JacketSeam', 'Pants', 'PantSeam', 'PantCuff', 'Collar', 'Strap', 'Zipper']),
    'head': (2048 if NIVEL == 'ultra' else 768, ['Skin', 'Eye', 'Iris']),
    'gear': (2048 if NIVEL == 'ultra' else 1024, ['Helmet', 'HelmetRidge', 'Vent', 'GoggleFrame', 'GoggleLens', 'Gloves', 'GloveSeam', 'Boots', 'BootSole', 'BootStrap', 'Metal', 'SkiOrange']),
}
DUROS = {'Metal', 'Zipper', 'Vent', 'GoggleFrame', 'HelmetRidge', 'BootSole', 'SkiOrange', 'BootStrap'}   # aristas vivas (bisel); el resto, suave
K_CADERA = float(os.environ.get('K_CADERA', 0.03))   # antes 0,12: el pantalón quedaba flaco y plano atrás (caderas y glúteos raros)
K_BAJO = float(os.environ.get('K_BAJO', 0.03))   # antes 0,12: el bajo de la chaqueta se hundía y dejaba salir el pantalón
RAYO = float(os.environ.get('RAYO', 0.03))
SIN_ALTA = set(os.environ.get('SIN_ALTA', 'Strap').split(','))
MAT_PROPS = {}   # nombre -> (rugosidad, metal), se copian del v3a


def act(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def weld_ids(P):
    key = {}
    ids = np.empty(len(P), dtype=np.int64)
    q = np.round(P * 2e3).astype(np.int64)
    for i, k in enumerate(map(tuple, q)):
        ids[i] = key.setdefault(k, len(key))
    return ids, len(key)


def get_co(me):
    n = len(me.vertices)
    a = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(np.float64)


def set_co(me, a):
    me.vertices.foreach_set('co', a.astype(np.float32).ravel())
    me.update()


def to_three(c):  # Blender (x, y, z) -> three (x, z, -y)
    return np.c_[c[:, 0], c[:, 2], -c[:, 1]]


def to_blender(t):
    return np.c_[t[:, 0], -t[:, 2], t[:, 1]]


def ajustes_del_juego(meshes):
    """Lo que attachV3 hacía en el navegador sobre la geometría del v3a: bajo de chaqueta (taperHem) y cadera/glúteos (flatSeat)."""
    pants = meshes['Pants']
    pc = to_three(get_co(pants.data))
    bmin, bmax = pc.min(0), pc.max(0)
    H = bmax[1] - bmin[1]
    xc, zc = (bmin[0] + bmax[0]) / 2, (bmin[2] + bmax[2]) / 2
    for nm, ob in meshes.items():
        t = to_three(get_co(ob.data))
        if nm.startswith('Pant'):
            yC, yR = bmax[1] - H * 0.2, H * 0.16
            w = np.maximum(0, 1 - ((t[:, 1] - yC) / yR) ** 2)
            t[:, 0] = xc + (t[:, 0] - xc) * (1 - K_CADERA * w)
            back = t[:, 2] > zc
            t[back, 2] = zc + (t[back, 2] - zc) * (1 - K_CADERA * w[back])
            if nm == 'Pants':   # Laplaciano solo atrás y en la franja: rellena la raja de los glúteos
                me = ob.data
                ids, m = weld_ids(t)
                ed = np.empty(len(me.edges) * 2, dtype=np.int64)
                me.edges.foreach_get('vertices', ed)
                ed = ed.reshape(-1, 2)
                a, b = ids[ed[:, 0]], ids[ed[:, 1]]
                pos = np.zeros((m, 3)); pos[ids] = t
                wt = np.zeros(m)
                wv = np.maximum(0, 1 - ((pos[:, 1] - yC) / yR) ** 2)
                zz = pos[:, 2]
                wt = np.where(zz > zc, wv * np.minimum(1, (zz - zc) / ((bmax[2] - zc) * 0.4)), 0)
                for _ in range(10):
                    s = np.zeros((m, 3)); c = np.zeros(m)
                    np.add.at(s, a, pos[b]); np.add.at(c, a, 1)
                    np.add.at(s, b, pos[a]); np.add.at(c, b, 1)
                    c = np.maximum(c, 1)
                    mean = s / c[:, None]
                    f = 0.6 * wt
                    nx = pos.copy()
                    nx[:, 0] += (mean[:, 0] - pos[:, 0]) * f
                    nx[:, 1] += (mean[:, 1] - pos[:, 1]) * f * 0.3
                    nx[:, 2] += (mean[:, 2] - pos[:, 2]) * f
                    pos = nx
                t = pos[ids]
        elif not (nm.startswith('Boot') or nm.startswith('Ski') or nm in ('Gloves', 'GloveSeam')):
            y0, y1 = bmax[1] - H * 0.22, bmax[1] + H * 0.12
            hw = (bmax[0] - bmin[0]) / 2 * 1.15
            ok = (t[:, 1] <= y1) & (np.abs(t[:, 0] - xc) <= hw)
            w = np.where(t[:, 1] <= y0, 1.0, 1 - (t[:, 1] - y0) / (y1 - y0))
            t[ok, 0] = xc + (t[ok, 0] - xc) * (1 - K_BAJO * w[ok])
        set_co(ob.data, to_blender(t))


def n_islas(o):
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active; par = {}
    def f(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces; ok = True
            for v in e.verts:
                la = [l for l in a.loops if l.vert == v][0]; lb = [l for l in b.loops if l.vert == v][0]
                if (la[uv].uv - lb[uv].uv).length > 1e-5: ok = False
            if ok: par[f(a.index)] = f(b.index)
    n = len({f(fc.index) for fc in bm.faces}); bm.free(); return n


def paso_bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meshes = {}
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            if not o.data.materials or not o.data.materials[0]:
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            nm = o.data.materials[0].name
            meshes[nm] = o
            bs = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            MAT_PROPS[nm] = (bs.inputs['Roughness'].default_value, bs.inputs['Metallic'].default_value)
    ajustes_del_juego(meshes)

    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 2
    sc.cycles.use_denoising = False

    # material de color sin luz para hornear el gris de detalle / color de piel (atributo de vértice 'Color')
    hm = bpy.data.materials.new('hiColor')
    hm.use_nodes = True
    nt = hm.node_tree
    bsd = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'Color'
    nt.links.new(at.outputs['Color'], bsd.inputs['Base Color'])

    lows = {}
    planos = set()
    for g, (size, names) in GROUPS.items():
        # ---- alta: copias unidas del grupo
        hs = []
        for nm in names:
            if nm in SIN_ALTA: continue   # piezas de color plano que ensuciaban el horneado de las vecinas (manchas negras en el bajo de la chaqueta)
            o = meshes[nm]
            c = o.copy(); c.data = o.data.copy()
            bpy.context.collection.objects.link(c)
            for m in list(c.modifiers):
                c.modifiers.remove(m)
            c.parent = None
            c.data.materials.clear(); c.data.materials.append(hm)
            for p in c.data.polygons:
                p.use_smooth = True
            hs.append(c)
        bpy.ops.object.select_all(action='DESELECT')
        for c in hs:
            c.select_set(True)
        bpy.context.view_layer.objects.active = hs[0]
        bpy.ops.object.join()
        high = bpy.context.view_layer.objects.active
        high.name = 'HIGH_' + g

        # ---- bajas: decimar cada material y desplegarlo
        ls = []
        for nm in names:
            o = meshes[nm]
            me = o.data
            me.calc_loop_triangles()
            tr = len(me.loop_triangles)
            c = o.copy(); c.data = o.data.copy(); c.name = 'LOW_' + nm
            bpy.context.collection.objects.link(c)
            for m in list(c.modifiers):
                c.modifiers.remove(m)
            c.data.uv_layers.clear() if hasattr(c.data.uv_layers, 'clear') else None
            for ca in list(c.data.color_attributes):
                c.data.color_attributes.remove(ca)
            bm0 = bmesh.new(); bm0.from_mesh(c.data)   # el glb trae vértices partidos por UV/normal: se sueldan para que el decimado y las islas UV sean continuos
            bmesh.ops.remove_doubles(bm0, verts=bm0.verts, dist=2e-5)
            bm0.to_mesh(c.data); bm0.free()
            c.data.uv_layers.clear() if hasattr(c.data.uv_layers, 'clear') else None
            act(c)
            md = c.modifiers.new('dec', 'DECIMATE')
            md.decimate_type = 'COLLAPSE'
            md.ratio = min(1.0, BUDGET[nm] * ESC / tr)
            md.use_collapse_triangulate = True
            with bpy.context.temp_override(object=c, active_object=c, selected_objects=[c]):
                bpy.ops.object.modifier_apply(modifier='dec')
            # aristas vivas en piezas duras, suave en el resto
            bm = bmesh.new(); bm.from_mesh(c.data)
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                e.smooth = True
                if nm in DUROS and len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(38):
                    e.smooth = False
            bm.to_mesh(c.data); bm.free()
            # UV nuevas (smart project) por pieza
            act(c)
            with bpy.context.temp_override(object=c, active_object=c, selected_objects=[c]):
                bpy.ops.object.mode_set(mode='EDIT')
                bpy.ops.mesh.select_all(action='SELECT')
                bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, area_weight=0.5)
                bpy.ops.object.mode_set(mode='OBJECT')
            print('ISLAS', nm, n_islas(c), flush=True)
            if nm in ('JacketSeam', 'PantSeam', 'Strap', 'GloveSeam', 'Metal', 'BootSole', 'BootStrap', 'HelmetRidge', 'Zipper', 'Vent', 'Collar'):   # piezas hechas de cientos de trocitos (costuras, cierres, correas): sin textura propia, color plano
                planos.add(nm)
            ls.append(c)
        # unir bajas del grupo (conservando una ranura de material por pieza) y empaquetar el atlas
        img_n = bpy.data.images.new('bake_n_' + g, size, size, alpha=False)
        img_n.colorspace_settings.name = 'Non-Color'
        img_c = bpy.data.images.new('bake_c_' + g, size, size, alpha=False)
        img_n.generated_color = (0.5, 0.5, 1.0, 1.0)
        img_c.generated_color = (0.8, 0.8, 0.8, 1.0)
        for c, nm in zip(ls, names):
            mt = bpy.data.materials.new('B_' + nm)
            mt.use_nodes = True
            nt = mt.node_tree
            tn = nt.nodes.new('ShaderNodeTexImage'); tn.name = 'bake_img'
            tn.image = img_n
            nt.nodes.active = tn
            c.data.materials.clear(); c.data.materials.append(mt)
        bpy.ops.object.select_all(action='DESELECT')
        for c in ls:
            c.select_set(True)
        bpy.context.view_layer.objects.active = ls[0]
        bpy.ops.object.join()
        low = bpy.context.view_layer.objects.active
        low.name = 'LOW_' + g
        with bpy.context.temp_override(object=low, active_object=low, selected_objects=[low]):
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.average_islands_scale()
            bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
            bpy.ops.object.mode_set(mode='OBJECT')
        # las piezas planas apuntan a un parche neutro en la esquina; el resto se encoge un poco para dejarle sitio
        uvl = low.data.uv_layers.active.data
        flat = {i for i, m in enumerate(low.data.materials) if m.name[2:] in planos}
        for p in low.data.polygons:
            for li in p.loop_indices:
                u = uvl[li].uv
                u.x, u.y = (0.9925, 0.9925) if p.material_index in flat else (u.x * 0.98, u.y * 0.98)

        # ---- hornear
        def bake(kind, img):
            for m in low.data.materials:
                m.node_tree.nodes['bake_img'].image = img
                m.node_tree.nodes.active = m.node_tree.nodes['bake_img']
            bpy.ops.object.select_all(action='DESELECT')
            high.select_set(True); low.select_set(True)
            bpy.context.view_layer.objects.active = low
            if kind == 'NORMAL':
                bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=0.012, max_ray_distance=RAYO,
                                    normal_space='TANGENT', margin=5, margin_type='EXTEND')
            else:
                bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=0.012,
                                    max_ray_distance=RAYO, margin=5, margin_type='EXTEND')
        print('hornear', g, flush=True)
        bake('NORMAL', img_n)
        bake('DIFFUSE', img_c)
        pxc = np.array(img_c.pixels[:]).reshape(size, size, 4)   # texeles donde el rayo no encontró la alta (negros): gris neutro 0,8 para que no queden manchas oscuras en el modelo
        pxc[pxc[..., :3].max(axis=2) < 0.04] = (0.8, 0.8, 0.8, 1.0); img_c.pixels = pxc.ravel().tolist()
        pxn = np.array(img_n.pixels[:]).reshape(size, size, 4)   # igual con el mapa de normales: el negro daba sombras oscuras (manchas en el bajo de la chaqueta)
        pxn[pxn[..., :3].max(axis=2) < 0.04] = (0.5, 0.5, 1.0, 1.0); img_n.pixels = pxn.ravel().tolist()
        for im, neutro in ((img_n, (0.5, 0.5, 1.0, 1.0)), (img_c, (0.8, 0.8, 0.8, 1.0))):   # parche neutro (color gris 0,8 / normal plana)
            px = np.array(im.pixels[:]).reshape(size, size, 4); k = int(size * 0.985); px[k:, k:] = neutro; im.pixels = px.ravel().tolist()
        for im, ext in ((img_n, 'n'), (img_c, 'c')):
            im.filepath_raw = os.path.join(WORK, f'{g}_{ext}.png')
            im.file_format = 'PNG'
            im.save()
        lows[g] = low
        # la alta ya no se necesita
        bpy.data.objects.remove(high, do_unlink=True)

    # ---- separar por material, rehacer materiales finales, pesos
    for o in meshes.values():
        bpy.data.objects.remove(o, do_unlink=True)
    out = []
    for g, low in lows.items():
        act(low)
        with bpy.context.temp_override(object=low, active_object=low, selected_objects=[low]):
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.separate(type='MATERIAL')
            bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith('LOW_'):
            out.append(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'v5_bake.blend'))
    return


def colores_v3a():
    import json, struct
    b = open(SRC, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    return {m['name']: m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1]) for m in j['materials']}


def paso_export():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, 'v5_bake.blend'))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    # propiedades de material del v3a (se releen del glb original)
    props = {}
    tmp = bpy.data.scenes.new('tmp')
    # (rugosidad/metal: se fijan por nombre; el juego las vuelve a ajustar en attachV3)
    ROUGH = dict(Boots=0.32, BootSole=0.86, BootStrap=0.44, Collar=0.84, Eye=0.6, Gloves=0.58, GloveSeam=0.52, GoggleFrame=0.38, GoggleLens=0.06,
                 Helmet=0.27, HelmetRidge=0.44, Iris=0.6, JacketSeam=0.64, Metal=0.3, PantCuff=0.64, Pants=0.76, PantSeam=0.66, Shirt=0.72,
                 Skin=0.56, SkiOrange=0.34, Strap=0.74, Vent=0.86, Zipper=0.42)
    METAL = dict(GoggleLens=0.92, Metal=0.95, Zipper=0.55, Helmet=0.05, HelmetRidge=0.05)
    img = {}
    for g in GROUPS:
        for e in 'nc':
            im = bpy.data.images.load(os.path.join(WORK, f'{g}_{e}.png'))
            im.name = f'v5_{g}_{e}'
            im.pack()
            im.colorspace_settings.name = 'Non-Color' if e == 'n' else 'sRGB'
            im.filepath_raw = os.path.join(WORK, f'v5_{g}_{e}.' + ('png' if e == 'n' else 'jpg'))
            img[(g, e)] = im
    for mt in list(bpy.data.materials):
        mt.name = 'old_' + mt.name
    meshes = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            continue
        nm = o.data.materials[0].name[len('old_') + 2:] if o.data.materials else None
        if nm is None or nm not in BUDGET:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        g = next(k for k, v in GROUPS.items() if nm in v[1])
        o.name = 'V3_' + nm
        o.data.name = 'V3_' + nm
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1)
        bs.inputs['Roughness'].default_value = ROUGH[nm]; bs.inputs['Metallic'].default_value = METAL.get(nm, 0)
        mo = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(bs.outputs['BSDF'], mo.inputs['Surface'])
        if nm != 'GoggleLens':
            tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = img[(g, 'c')]
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
            mx.inputs[7].default_value = colores_v3a().get(nm, [1, 1, 1, 1])   # factor de color del v3a (traje, casco...) x gris de detalle horneado
            nt.links.new(tc.outputs['Color'], mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
            tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img[(g, 'n')]
            nm_ = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(tn.outputs['Color'], nm_.inputs['Color'])
            nt.links.new(nm_.outputs['Normal'], bs.inputs['Normal'])
        if nm == 'GoggleLens':
            bs.inputs['Base Color'].default_value = colores_v3a().get(nm, [1, 1, 1, 1])
        o.data.materials.clear(); o.data.materials.append(m)
        for ca in list(o.data.color_attributes):
            o.data.color_attributes.remove(ca)
        # armadura: el separar conserva el modificador y los grupos de vértice
        for md in list(o.modifiers):
            o.modifiers.remove(md)
        md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig
        o.parent = rig
        meshes.append(o)
    tot = 0
    for o in meshes:
        o.data.calc_loop_triangles()
        tot += len(o.data.loop_triangles)
    print('TRIS', tot, {o.name: len(o.data.loop_triangles) for o in meshes}, flush=True)
    act(rig)
    for o in meshes:
        o.select_set(True)
    rig.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False,
                              export_image_format='JPEG', export_jpeg_quality=90, export_apply=False, export_yup=True,
                              export_draco_mesh_compression_enable=not os.environ.get('SIN_DRACO'), export_draco_mesh_compression_level=6,
                              export_vertex_color='NONE' if 'export_vertex_color' in bpy.ops.export_scene.gltf.get_rna_type().properties else 'ACTIVE')
    print('EXPORTADO', OUT, os.path.getsize(OUT), flush=True)


if PASO in ('todo', 'bake'):
    paso_bake()
if PASO in ('todo', 'export'):
    paso_export()
