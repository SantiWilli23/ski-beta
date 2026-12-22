"""versión liviana para el visor: python ligero.py a|b|c|ropa"""
import bpy, sys, os, numpy as np
from PIL import Image
i = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'glb/{i}.glb')
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere') or (i != 'ropa' and any(o.name.startswith('Barba%d' % k) for k in (1, 2, 3, 4, 5))): bpy.data.objects.remove(o, do_unlink=True)
for im in bpy.data.images:
    if 'barba' in im.name: im.unpack(method='REMOVE') if im.packed_file else 0; im.source = 'FILE'; im.filepath = os.path.abspath(f'tex/{i}_barba_web.png'); im.reload(); print('barba', im.size[:])
if i == 'ropa':
    import bmesh
    for o in list(bpy.data.objects):
        if o.type != 'MESH': continue
        o.modifiers.clear(); o.parent = None; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .98 or (abs(v.co.x) > .19 and v.co.z < 1.02)], context='VERTS'); bm.to_mesh(o.data); bm.free(); o.vertex_groups.clear()
        if len(o.data.polygons) < 20: bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE': bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=f'web/{i}0.glb', export_format='GLB', export_morph=True, export_morph_normal=False, export_animations=False, export_skins=False, export_yup=True)
print(i, os.path.getsize(f'web/{i}0.glb') // 1024)
