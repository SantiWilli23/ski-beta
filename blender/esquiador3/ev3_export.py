"""Exportador del esquiador v3: un objeto por material con el esqueleto del juego, GLB con Draco.

El archivo se llama .wasm solo por el alojamiento del juego (es un GLB).
"""
import os
import shutil

import bpy

import ev3_base as B
import ev3_util as U
from ev3_base import L

# fraccion de triangulos que se conserva por material (las superficies remalladas admiten aligerar sin verse)
ALIGERAR = {"Shirt": .70, "Pants": .66, "JacketSeam": .78, "Collar": .80, "Skin": .72, "Gloves": .70, "Boots": .80,
            "Helmet": .80, "Vent": .80}


def preparar(rig, piezas):
    """Pone los pesos como grupos de vertices y aligera las mallas grandes (los pesos se interpolan solos)."""
    antes = despues = 0
    for ob, mat, W in piezas:
        U.poner_pesos(ob, rig, W)
        antes += L.n_tris(ob)
        r = ALIGERAR.get(mat)
        if r:
            U.decimar(ob, r)
            m = ob.modifiers.new("Armature", "ARMATURE")
            m.object = rig
        despues += L.n_tris(ob)
    print("ALIGERADO", antes, "->", despues, flush=True)


def exportar(rig, piezas, version, salida):
    nombre = "skier_v3%s" % version
    rig.hide_viewport = False
    rig.hide_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [rig] + [p[0] for p in piezas]:
        if ob.name not in bpy.context.scene.collection.all_objects:
            bpy.context.scene.collection.objects.link(ob)
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = rig
    tmp = os.path.join(salida, nombre + ".glb")
    kw = dict(filepath=tmp, export_format="GLB", use_selection=True, export_skins=True, export_yup=True,
              export_apply=False, export_image_format="JPEG", export_image_quality=70, export_materials="EXPORT",
              export_cameras=False, export_lights=False, export_animations=False, export_texcoords=True,
              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True,
              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=10,
              export_draco_position_quantization=13, export_draco_normal_quantization=8,
              export_draco_texcoord_quantization=12, export_draco_color_quantization=8,
              export_draco_generic_quantization=12)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    bpy.ops.export_scene.gltf(**{k: v for k, v in kw.items() if k in props})
    destino = os.path.join(B.REPO, "models", nombre + ".wasm")
    shutil.copy(tmp, destino)
    print("EXPORT_OK", nombre, os.path.getsize(destino), flush=True)
