"""Fase M1: junta los GLB temporales de env.py en un solo GLB con Draco (models/env_v2.wasm).

Uso: blender -b --factory-startup -P env_combinar.py -- <prefijo_temporales> <salida.glb>
Los nombres salen sin el sufijo .NNN que pone exportar_juego (roca0_masa, roca0_nieve, cornisa0, pino0_tronco...).
"""
import os
import re
import sys

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
pref, salida = a[0], os.path.abspath(a[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
for suf in ("rocas", "nieve", "corn", "tronco", "agujas", "pnieve"):
    bpy.ops.import_scene.gltf(filepath=f"{pref}.{suf}.glb")
for o in bpy.data.objects:
    o.name = re.sub(r"\.\d{3}$", "", o.name)
    if o.data:
        o.data.name = o.name
        for m in o.data.materials if hasattr(o.data, "materials") else []:
            pass
    print("OBJ", o.name, o.type, len(o.data.polygons) if o.type == "MESH" else "")
for o in list(bpy.data.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
# peso: el juego no usa mapas de normales y la nieve va blanca y lisa sin textura -> se quitan (los de nieve tambien sin UV)
for o in bpy.data.objects:
    nieve = "nieve" in o.name or o.name.startswith("cornisa")
    for m in o.data.materials:
        if not m or not m.node_tree:
            continue
        for n in list(m.node_tree.nodes):
            if n.type == "NORMAL_MAP" or (n.type == "TEX_IMAGE" and (nieve or (n.image and n.image.colorspace_settings.name == "Non-Color"))):
                m.node_tree.nodes.remove(n)
    if nieve:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
for im in list(bpy.data.images):
    if im.users == 0:
        bpy.data.images.remove(im)
kw = dict(filepath=salida, export_format="GLB", export_yup=True, export_apply=False,
          export_image_format="JPEG", export_image_quality=76, export_materials="EXPORT",
          export_cameras=False, export_lights=False, export_animations=False, export_skins=False,
          export_texcoords=True, export_vertex_color="ACTIVE", export_normals=True, use_selection=False,
          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=10,
          export_draco_position_quantization=12, export_draco_normal_quantization=8,
          export_draco_texcoord_quantization=10, export_draco_color_quantization=6,
          export_draco_generic_quantization=0)
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
bpy.ops.export_scene.gltf(**{k: v for k, v in kw.items() if k in props})
print("COMBINADO", salida, os.path.getsize(salida))
