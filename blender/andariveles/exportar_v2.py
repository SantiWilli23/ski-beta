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
# AO por vertice: rayos en el hemisferio contra el propio vehiculo (se guarda como color de vertice)
import bmesh, math, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
rnd = random.Random(5)
DIRS = []
for _ in range(14):
    u, w = rnd.random(), rnd.random() * 2 * math.pi
    r = math.sqrt(u); DIRS.append((r * math.cos(w), r * math.sin(w), math.sqrt(1 - u)))
for n, obs in m.items():
    bms = []
    for ob in obs:
        b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.transform(b, matrix=ob.matrix_world, verts=b.verts); bms.append(b)
    allb = bmesh.new()
    for b in bms:
        me_ = bpy.data.meshes.new("t"); b.to_mesh(me_); allb.from_mesh(me_); bpy.data.meshes.remove(me_)
    tree = BVHTree.FromBMesh(allb)
    for ob, b in zip(obs, bms):
        me = ob.data
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        nrm = ob.matrix_world.to_3x3()
        for i, vt in enumerate(me.vertices):
            p = ob.matrix_world @ vt.co; nn = (nrm @ vt.normal).normalized()
            t1 = nn.cross(Vector((0.3, 0.9, 0.1)) if abs(nn.y) < 0.9 else Vector((1, 0, 0))).normalized(); t2 = nn.cross(t1)
            hit = 0
            for d in DIRS:
                dv = t1 * d[0] + t2 * d[1] + nn * d[2]
                if tree.ray_cast(p + nn * 0.006, dv, 0.45)[0] is not None:
                    hit += 1
            ao = 1.0 - 0.75 * hit / len(DIRS)
            ca.data[i].color = (ao, ao, ao, 1.0)
        b.free()
    allb.free()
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
                          export_materials="NONE", export_yup=True, export_texcoords=False, export_normals=True, export_attributes=True)
os.replace(_tmp, salida) if os.path.exists(_tmp) else None
print("TAM", os.path.getsize(salida))
