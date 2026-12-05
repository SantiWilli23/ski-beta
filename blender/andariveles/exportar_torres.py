"""Exporta las torres de andarivel a un GLB (geometría + oclusión ambiental horneada en color de vértice).
Uso: blender -b --factory-startup -P exportar_torres.py -- <salida.glb> [rayos=14]
Nodos: <módulo>__<tipo> (tipo: metal, dark, conc, snow, paint, plate); módulos lejanos con sufijo _lo.
El color de vértice (atributo Col) trae el AO: el juego lo multiplica con el color del material."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import torres as T

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
salida = args[0]
RAYOS = int(args[1]) if len(args) > 1 else 14
bpy.ops.wm.read_factory_settings(use_empty=True)
m = T.todo(True)
random.seed(5)


def hemi(n, rng):
    """Dirección aleatoria en el hemisferio de la normal, con peso coseno."""
    while True:
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        if v.length > 1e-4:
            v.normalize()
            break
    v = n + v
    return v.normalized() if v.length > 1e-3 else n


def hornear(obs, dist=0.9):
    """AO por vértice de un módulo contra todas sus propias piezas (en espacio local, escala 1)."""
    vs, ps, owners = [], [], []
    for ob in obs:
        base = len(vs)
        vs += [v.co.copy() for v in ob.data.vertices]
        ps += [tuple(base + i for i in p.vertices) for p in ob.data.polygons]
    if not ps:
        return
    tri = []
    for p in ps:
        for i in range(1, len(p) - 1):
            tri.append((p[0], p[i], p[i + 1]))
    bvh = BVHTree.FromPolygons(vs, tri)
    rng = random.Random(7)
    for ob in obs:
        me = ob.data
        me.calc_normals() if hasattr(me, "calc_normals") else None
        col = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        for v in me.vertices:
            n = v.normal
            o = v.co + n * 0.004
            hit = 0.0
            for _ in range(RAYOS):
                d = hemi(n, rng)
                r = bvh.ray_cast(o, d, dist)
                if r[0] is not None:
                    hit += 1.0 - r[3] / dist * 0.5
            a = max(0.0, 1.0 - hit / RAYOS)
            a = 0.35 + 0.65 * a        # el juego ya pone su propio AO de pantalla: no oscurecer de más
            col.data[v.index].color = (a, a, a, 1.0)


tris = {}
for n, obs in m.items():
    t = 0
    for ob in obs:
        t += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[n] = t
    if not n.endswith("_lo"):
        hornear(obs)
    else:
        for ob in obs:
            col = ob.data.color_attributes.new("Col", "BYTE_COLOR", "POINT")
            for i in range(len(ob.data.vertices)):
                col.data[i].color = (1, 1, 1, 1)
print("TRIS", tris, "TOTAL_HI", sum(v for n, v in tris.items() if not n.endswith("_lo")), "TOTAL_LO", sum(v for n, v in tris.items() if n.endswith("_lo")))
bpy.ops.object.select_all(action="DESELECT")
for obs in m.values():
    for ob in obs:
        ob.select_set(True)
_tmp = salida + ".glb"
bpy.ops.export_scene.gltf(filepath=_tmp, export_format="GLB", use_selection=True, export_apply=True,
                          export_materials="NONE", export_yup=True, export_texcoords=False, export_normals=True,
                          export_vertex_color="ACTIVE", export_active_vertex_color_when_no_material=True)
os.replace(_tmp, salida) if os.path.exists(_tmp) else None
print("TAM", os.path.getsize(salida))
