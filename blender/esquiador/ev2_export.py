"""Exportador del esquiador v2: GLB con armadura, pesos, materiales por nombre y Draco.

Se usa el exportador glTF de Blender (conserva la armadura y la piel, lo que k.exportar_juego no hace) con
compresion Draco en la geometria. Las texturas van en JPEG/PNG porque el GLTFLoader de three r128 no lee WebP.
El archivo se llama .wasm solo por el alojamiento del juego (es un GLB).
"""
import os

import bpy


def exportar(salida, repo, destino=None, draco=True):
    bpy.ops.wm.open_mainfile(filepath=(os.path.join(salida, "esquiador_v2_tex.blend") if os.path.exists(os.path.join(salida, "esquiador_v2_tex.blend")) else os.path.join(salida, "esquiador_v2.blend")))
    viejo = bpy.data.objects.get("SkierBody")
    if viejo:
        bpy.data.objects.remove(viejo, do_unlink=True)
    destino = destino or os.path.join(repo, "models", "skier_v2.wasm")
    tmp = os.path.join(salida, "skier_v2.glb")
    kw = dict(filepath=tmp, export_format="GLB", export_skins=True, export_yup=True, export_apply=False,
              export_image_format="JPEG", export_image_quality=88 if hasattr(bpy.types, "x") else 88,
              export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False,
              export_texcoords=True, export_vertex_color="ACTIVE", export_normals=True, use_selection=False)
    kw = {k: v for k, v in kw.items()}
    if draco:
        kw.update(export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
                  export_draco_position_quantization=14, export_draco_normal_quantization=10,
                  export_draco_texcoord_quantization=12, export_draco_color_quantization=8,
                  export_draco_generic_quantization=12)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = {k: v for k, v in kw.items() if k in props}
    bpy.ops.export_scene.gltf(**kw)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    import shutil
    shutil.copy(tmp, destino)
    print("EXPORT_OK", os.path.getsize(destino))
