"""Exporta los vehículos de andarivel a un GLB (solo geometría, sin materiales: el juego pone colores por tipo).
Uso: blender -b --factory-startup -P exportar_v2.py -- <salida.glb> [detalle=1|0]
Nodos: <modelo>__<tipo> (tipo: metal, paint, dark, glass, fabric) y percha: fix_*, bar_*, plat_*."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import vehiculos as v

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
salida = args[0]
detalle = (args[1] != "0") if len(args) > 1 else True
bpy.ops.wm.read_factory_settings(use_empty=True)
m = v.todo(detalle)
bpy.ops.object.select_all(action="DESELECT")
if not detalle:   # LOD lejano: se simplifica la malla
    for obs in m.values():
        for ob in obs:
            md = ob.modifiers.new("lod", "DECIMATE"); md.ratio = 0.22
tris = {}
for n, obs in m.items():
    t = 0
    for ob in obs:
        ob.select_set(True)
        t += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[n] = t
print("TRIS", tris)
_tmp = salida + ".glb"
bpy.ops.export_scene.gltf(filepath=_tmp, export_format="GLB", use_selection=True, export_apply=True,
                          export_materials="NONE", export_yup=True, export_texcoords=False, export_normals=True)
os.replace(_tmp, salida) if os.path.exists(_tmp) else None
print("TAM", os.path.getsize(salida))
