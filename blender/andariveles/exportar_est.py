"""Exporta las estaciones v2 a un GLB (materiales con texturas compartidas y AO en COLOR_0).
Uso: blender -b --factory-startup -P exportar_est.py -- <salida.glb>
Nodos: <módulo>__<kind> (alta) y <módulo>_lo__<kind> (lejos)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import estaciones as E

salida = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
mods = {}
for R in (1.0, 1.95, 2.4):
    mods[f"rueda{R}"] = E.rueda(R, True, f"rueda{R}")
    mods[f"rueda{R}_lo"] = E.rueda(R, False, f"rueda{R}_lo")
mods["col"] = E.columna(True, "col"); mods["col_lo"] = E.columna(False, "col_lo")
for n, a in (("f", (3.75, -5.15, 14)), ("d", (4.15, -5.55, 14)), ("g", (5.8, -9.7, 18))):
    mods["anden" + n] = E.anden(*a, True, "anden" + n)
mods["baranda"] = E.baranda(False, True, "baranda"); mods["barandaf"] = E.baranda(True, True, "barandaf")
mods["poste"] = E.poste_luz(True, "poste")
mods["porticof"] = E.portico(7.5, True, "porticof"); mods["porticod"] = E.portico(8.3, True, "porticod")
mods["caseta"] = E.caseta(True, "caseta"); mods["caseta_lo"] = E.caseta(False, "caseta_lo")
for i in range(3):
    mods[f"monton{i}"] = E.monton(i, f"monton{i}")
tot = 0
for n, obs in mods.items():
    if not n.endswith("_lo"):
        E.hornear_ao(obs, rayos=10 if "rueda" in n else 12)
    else:
        E.hornear_ao(obs, rayos=4)
    E.aplicar_materiales(obs, export=True)
    t = sum(E.tris(o) for o in obs); tot += t
    print("TRIS", n, t)
print("TRIS_TOTAL", tot)
bpy.ops.object.select_all(action="DESELECT")
for obs in mods.values():
    for o in obs:
        o.select_set(True)
_tmp = salida + ".tmp.glb"
bpy.ops.export_scene.gltf(filepath=_tmp, export_format="GLB", use_selection=True, export_apply=True, export_materials="EXPORT",
                          export_yup=True, export_texcoords=True, export_normals=True, export_vertex_color="ACTIVE", export_image_format="JPEG", export_image_quality=82)
os.replace(_tmp, salida)
print("TAM", os.path.getsize(salida))
