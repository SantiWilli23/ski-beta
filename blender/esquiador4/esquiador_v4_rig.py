# Paso 2 del esquiador v4: espeja las piezas del lado izquierdo, guarda el gris de detalle como color de vértice,
# une un objeto por material (Body_<Material>), copia pesos de la piel v2 o ata a un hueso, y exporta el .glb.
# Se ejecuta con exec() en la misma sesión, después de esquiador_v4.py (usa PIECES, SHADE, COL, RIG, mirror_x).
import numpy as np

OUT = OUT_GLB   # lo define construir.py
BONES = [b.name for b in RIG.data.bones]
RIGID_PIECE = {'basket': 'Hand', 'grip': 'Hand', 'mit': 'Hand', 'pole': 'Hand', 'deck': 'Foot', 'bind': 'Foot', 'ski': 'Foot',
               'ridge': 'Head', 'band': 'Head', 'eye': 'Head', 'mouth': 'Head', 'helmet': 'Head', 'gframe': 'Head', 'glens': 'Head', 'hair': 'Head'}
SIDE = {'L': 'L', 'R': 'R'}

def rigid_of(name, side):
    import re
    for k, b in RIGID_PIECE.items():
        if re.fullmatch(k + r'(L|R|-?\d)?', name): return b + (side or '') if b != 'Head' else 'Head'
    return None

# 1) espejar lado izquierdo -> derecho (x negativo)
for mat, lst in PIECES.items():
    for ob, side in list(lst):
        if side == 'L':
            r = mirror_x(ob, ob.name[:-1] + 'R' if ob.name.endswith('L') else ob.name + 'R')
            lst.append((r, 'R'))

# 2) gris de detalle por vértice + grupo de hueso rígido
for mat, lst in PIECES.items():
    for ob, side in lst:
        me = ob.data
        n = len(me.vertices)
        p = np.array([v.co[:] for v in me.vertices]) if n else np.zeros((0, 3))
        p = (np.array(ob.matrix_world) @ np.c_[p, np.ones(n)].T).T[:, :3]
        nr = np.array([v.normal[:] for v in me.vertices]) if n else np.zeros((0, 3))
        g = np.ones(n)
        for fn in SHADE.get(ob.name, []):
            g = g * np.clip(np.asarray(fn(p, nr), dtype=float) * np.ones(n), 0, 1)
        if 'Col' in me.color_attributes: me.color_attributes.remove(me.color_attributes['Col'])
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.c_[np.repeat(g[:, None], 3, 1), np.ones(n)].ravel().astype(np.float32))
        for b in BONES: ob.vertex_groups.new(name=b)
        rb = rigid_of(ob.name, side)
        ob['rigid'] = rb or ''
        if rb: ob.vertex_groups[rb].add(list(range(n)), 1.0, 'REPLACE')

# 3) fuente de pesos: copia unida de la piel v2 (ropa, piel, botas)
src_objs = [bpy.data.objects[n] for n in ('Body_Shirt', 'Body_Pants', 'Body_Skin', 'Body_Boots', 'Body_Trim')]
RIG.data.pose_position = 'REST'
for o in bpy.context.selected_objects: o.select_set(False)
cps = []
for o in src_objs:
    c = o.copy(); c.data = o.data.copy(); c.name = 'w_' + o.name; bpy.context.collection.objects.link(c)
    c.hide_viewport = False; c.hide_set(False); c.parent = None; c.matrix_world = o.matrix_world.copy()
    for m in list(c.modifiers): c.modifiers.remove(m)
    cps.append(c)
for c in cps: c.select_set(True)
bpy.context.view_layer.objects.active = cps[0]
bpy.ops.object.join()
WSRC = bpy.context.view_layer.objects.active; WSRC.name = 'w_src'

for mat, lst in PIECES.items():
    for ob, side in lst:
        if ob.get('rigid'): continue
        m = ob.modifiers.new('wt', 'DATA_TRANSFER')
        m.object = WSRC; m.use_object_transform = True
        m.use_vert_data = True; m.data_types_verts = {'VGROUP_WEIGHTS'}; m.vert_mapping = 'POLYINTERP_NEAREST'
        m.layers_vgroup_select_src = 'ALL'; m.layers_vgroup_select_dst = 'NAME'
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier='wt')
        # normalizar y quedarse con 4 huesos
        for v in ob.data.vertices:
            gs = sorted(v.groups, key=lambda g: -g.weight)
            keep = gs[:4]; s = sum(g.weight for g in keep) or 1
            for g in gs[4:]: ob.vertex_groups[g.group].remove([v.index])
            for g in keep: ob.vertex_groups[g.group].add([v.index], g.weight / s, 'REPLACE')

# 4) un objeto por material, en el mismo espacio que las mallas v2 (el juego usa el bind del esqueleto original)
ref = bpy.data.objects['Body_Shirt']
newobjs = []
for mat, lst in PIECES.items():
    if not lst: continue
    for o in bpy.context.selected_objects: o.select_set(False)
    for ob, side in lst: ob.select_set(True)
    bpy.context.view_layer.objects.active = lst[0][0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    old = bpy.data.objects.get('Body_' + mat)
    if old: old.name = 'old_' + mat; old.data.name = 'old_' + mat
    ob.name = 'Body_' + mat; ob.data.name = 'Body_' + mat
    ob.parent = RIG; ob.matrix_parent_inverse = ref.matrix_parent_inverse.copy(); ob.matrix_basis = ref.matrix_basis.copy()
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world.inverted()); ob.data.update()
    am = ob.modifiers.new('Armature', 'ARMATURE'); am.object = RIG
    if bpy.data.materials.get(mat): bpy.data.materials[mat].name = 'old_' + mat   # el juego busca el material por nombre exacto
    m = bpy.data.materials.new(mat); m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    h = COL[mat].lstrip('#'); bs.inputs['Base Color'].default_value = (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, 1)
    bs.inputs['Roughness'].default_value = 0.25 if mat in ('Helmet', 'GoggleLens', 'SkiNavy', 'SkiOrange', 'Boots') else 0.7
    if mat == 'Poles': bs.inputs['Metallic'].default_value = 0.6
    ca = m.node_tree.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
    mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    # el color base queda en el BSDF (lo lee el exportador); el multiplicado solo es para ver el resultado en Blender
    ob.data.materials.clear(); ob.data.materials.append(m)
    for poly in ob.data.polygons: poly.use_smooth = True
    newobjs.append(ob)

RIG.data.pose_position = 'POSE'
# 5) quitar lo viejo y exportar solo el esqueleto con las mallas nuevas
for o in list(bpy.data.objects):
    if o.name.startswith('old_') or o.name in ('w_src', 'bo_lengua', 'bo_lengua.001', 'Icosphere', 'tst'):
        bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.context.selected_objects: o.select_set(False)
RIG.select_set(True)
for o in newobjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False,
                          export_vertex_color='ACTIVE', export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                          export_apply=False, export_yup=True)
result = {o.name: len(o.data.polygons) for o in newobjs}
