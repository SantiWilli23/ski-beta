"""Esquiador v2 de Ski Beta: modelado propio sobre la armadura de models/old/skier.wasm.

Uso (desde la raiz del repo):
  blender -b --factory-startup -P blender/esquiador/esquiador_v2.py -- construir <carpeta_salida>
  blender -b --factory-startup -P blender/esquiador/esquiador_v2.py -- poses <carpeta_salida>
  blender -b --factory-startup -P blender/esquiador/esquiador_v2.py -- exportar <carpeta_salida>

construir: arma todas las piezas, calcula pesos y guarda esquiador_v2.blend (cache).
poses:     hoja de contacto con la armadura en distintas poses (control de la piel).
exportar:  GLB con la armadura, pesos y Draco (ver ev2_export.py).
El kit se busca en la variable KIT8 o en ~/.claude/skills/diseno-3d-8-pasos/scripts.
"""
import math
import os
import shutil
import sys
import tempfile
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("EV2_REPO") or os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)

import ev2_lib as L  # noqa: E402
import ev2_cuerpo as C  # noqa: E402
import ev2_equipo as E  # noqa: E402
from ev2_lib import V  # noqa: E402

HUESOS = ["Root", "Pelvis", "Spine", "Chest", "Head", "UpperArmL", "ForearmL", "HandL", "UpperArmR", "ForearmR",
          "HandR", "ThighL", "ShinL", "FootL", "ThighR", "ShinR", "FootR"]
# las piezas rigidas (equipo) van a un solo hueso; la ropa y la piel heredan los pesos de la malla vieja
RIGIDAS = {"Helmet", "GoggleFrame", "GoggleLens", "Gloves", "Boots", "SkiNavy", "SkiOrange", "Poles", "Trim"}
GRUPOS = ["Hair", "Shirt", "Pants", "Trim", "Helmet", "Gloves", "Boots", "Skin", "GoggleFrame", "GoggleLens", "SkiNavy",
          "SkiOrange", "Poles"]
COLOR_ARCILLA = (0.62, 0.62, 0.6, 1.0)


def preparar_armadura():
    tmp = tempfile.mkdtemp()
    glb = os.path.join(tmp, "skier_old.glb")
    shutil.copy(os.path.join(REPO, "models", "old", "skier.wasm"), glb)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
    rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    viejo = bpy.data.objects["SkierBody"]
    return rig, viejo


def pesos_viejos(viejo):
    n = len(viejo.data.vertices)
    idx = {g.index: HUESOS.index(g.name) for g in viejo.vertex_groups}
    W = np.zeros((n, len(HUESOS)), dtype=np.float32)
    for v in viejo.data.vertices:
        for g in v.groups:
            W[v.index, idx[g.group]] = g.weight
    return W


def transferir(ob, viejo, Wv, bvh):
    """Pesos de la malla vieja interpolados desde el triangulo mas cercano, suavizados y limitados a 4."""
    me = ob.data
    n = len(me.vertices)
    W = np.zeros((n, len(HUESOS)), dtype=np.float32)
    pol = viejo.data.polygons
    for v in me.vertices:
        loc, nrm, i, d = bvh.find_nearest(v.co)
        p = pol[i]
        vs = list(p.vertices)
        ws = [1.0 / max((viejo.data.vertices[q].co - loc).length, 1e-5) ** 2 for q in vs]
        s = sum(ws)
        acc = np.zeros(len(HUESOS), dtype=np.float32)
        for q, w in zip(vs, ws):
            acc += Wv[q] * (w / s)
        W[v.index] = acc
    return W


def suavizar_pesos(me, W, iter=3, f=0.5):
    e = np.array([(a, b) for a, b in (tuple(x.vertices) for x in me.edges)], dtype=np.int64)
    n = W.shape[0]
    for _ in range(iter):
        S = np.zeros_like(W)
        Cn = np.zeros(n, dtype=np.float32)
        np.add.at(S, e[:, 0], W[e[:, 1]])
        np.add.at(S, e[:, 1], W[e[:, 0]])
        np.add.at(Cn, e[:, 0], 1)
        np.add.at(Cn, e[:, 1], 1)
        W = (1 - f) * W + f * S / np.maximum(Cn, 1)[:, None]
    return W


def limitar(W, m=4):
    idx = np.argsort(-W, axis=1)[:, m:]
    np.put_along_axis(W, idx, 0.0, axis=1)
    s = W.sum(axis=1, keepdims=True)
    s[s < 1e-6] = 1
    return W / s


def escribir_pesos(ob, W):
    for h in HUESOS:
        if h not in ob.vertex_groups:
            ob.vertex_groups.new(name=h)
    for j, h in enumerate(HUESOS):
        g = ob.vertex_groups[h]
        col = np.nonzero(W[:, j] > 0.003)[0]
        for i in col:
            g.add([int(i)], float(W[i, j]), "REPLACE")


def materiales_arcilla():
    out = {}
    for n in GRUPOS:
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = COLOR_ARCILLA
        b.inputs["Roughness"].default_value = 0.6
        out[n] = m
    return out


def construir(salida):
    t0 = time.time()
    rig, viejo = preparar_armadura()
    C.leer_esqueleto(rig)
    viejo.hide_set(True)
    viejo.hide_render = True
    bpy.context.view_layer.update()
    bvh = BVHTree.FromObject(viejo, bpy.context.evaluated_depsgraph_get())
    Wv = pesos_viejos(viejo)

    partes = []   # (objeto, grupo, hueso rigido o None)

    def add(ob, mat, hueso=None):
        partes.append((ob, mat, hueso))

    ch, pa = C.chaqueta(), C.pantalon()
    add(ch, "Shirt")
    add(pa, "Pants")
    for o in E.detalles_ropa(ch, pa):
        add(o, o["mat"], None)
    add(E.cuello(), "Pants")
    cab_ = E.cabeza()
    add(cab_, "Skin")
    add(E.pelo(cab_), "Hair", "Head")
    cas = E.casco()
    gaf = E.gafas(cas[0])
    for o in cas + gaf:
        add(o, o["mat"], o.get("hueso"))
    for S in "LR":
        for o in E.guante(S) + E.baston(S) + E.bota(S) + E.esqui(S):
            add(o, o["mat"], o.get("hueso"))
    print("PARTES", len(partes), round(time.time() - t0, 1), "s")

    mats = materiales_arcilla()
    por_mat = {g: [] for g in GRUPOS}
    pesos = {g: [] for g in GRUPOS}
    for ob, mat, hueso in partes:
        n = len(ob.data.vertices)
        if mat in RIGIDAS and hueso:
            W = np.zeros((n, len(HUESOS)), dtype=np.float32)
            W[:, HUESOS.index(hueso)] = 1.0
            if ob.get("mezcla"):
                zz = np.array([v.co.z for v in ob.data.vertices])
                t = np.clip((zz - 0.12) / 0.14, 0, 1)
                t = t * t * (3 - 2 * t)
                W[:, HUESOS.index(hueso)] = 1.0 - t
                W[:, HUESOS.index(ob["mezcla"])] = t
        else:
            W = limitar(suavizar_pesos(ob.data, transferir(ob, viejo, Wv, bvh), 4, 0.5))
        por_mat[mat].append(ob)
        pesos[mat].append(W)
    print("PESOS", round(time.time() - t0, 1), "s")

    res = {}
    tot = 0
    for g in GRUPOS:
        if not por_mat[g]:
            continue
        nuevo = L.unir_simple("Body_" + g, por_mat[g])
        nuevo.data.materials.append(mats[g])
        W = np.concatenate(pesos[g], axis=0)
        escribir_pesos(nuevo, W)
        nuevo.parent = rig
        mod = nuevo.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        res[g] = nuevo
        t = L.n_tris(nuevo)
        tot += t
        print("MALLA", g, t)
    print("TRIS_TOTAL", tot)
    os.makedirs(salida, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(salida, "esquiador_v2.blend"))
    print("BUILD_OK", round(time.time() - t0, 1), "s")


# ------------------------------------------------------------------ poses

def pose(rig, rot):
    """rot: {hueso: (eje_mundo, grados)}; gira cada hueso sobre su cabeza (en orden de jerarquia)."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()

    def visita(pb, acumulada):
        # acumulada: matriz mundo que ya se aplico a los padres (rotaciones acumuladas)
        r = rot.get(pb.name)
        Rm = Matrix.Identity(4)
        if r:
            eje, gr = r
            Rm = Matrix.Rotation(math.radians(gr), 4, V(eje))
        head = acumulada @ pb.bone.head_local
        M = Matrix.Translation(head) @ Rm @ Matrix.Translation(-head)
        nueva = M @ acumulada
        pb.matrix = nueva @ pb.bone.matrix_local
        bpy.context.view_layer.update()
        for h in pb.children:
            visita(h, nueva)

    for pb in rig.pose.bones:
        if pb.parent is None:
            visita(pb, Matrix.Identity(4))
    bpy.ops.object.mode_set(mode="OBJECT")


POSES = {
    "reposo": {},
    "agachado": {"Spine": ((1, 0, 0), 14), "Pelvis": ((1, 0, 0), -10), "ThighL": ((1, 0, 0), -18), "ThighR": ((1, 0, 0), -18),
                 "ShinL": ((1, 0, 0), 22), "ShinR": ((1, 0, 0), 22)},
    "giro_izq": {"Spine": ((0, 0, 1), 18), "Pelvis": ((0, 1, 0), 8), "ThighL": ((0, 1, 0), 6), "ThighR": ((0, 1, 0), 6),
                 "Head": ((0, 0, 1), -14)},
    "giro_der": {"Spine": ((0, 0, 1), -18), "Pelvis": ((0, 1, 0), -8), "ThighL": ((0, 1, 0), -6), "ThighR": ((0, 1, 0), -6),
                 "Head": ((0, 0, 1), 14)},
    "salto": {"Spine": ((1, 0, 0), -8), "ThighL": ((1, 0, 0), 28), "ThighR": ((1, 0, 0), 28), "ShinL": ((1, 0, 0), -34),
              "ShinR": ((1, 0, 0), -34), "UpperArmL": ((0, 1, 0), 40), "UpperArmR": ((0, 1, 0), -40)},
    "caida": {"Pelvis": ((1, 0, 0), -55), "Spine": ((1, 0, 0), -25), "Head": ((1, 0, 0), -20), "ThighL": ((1, 0, 0), -35),
              "ThighR": ((1, 0, 0), -35), "UpperArmL": ((0, 1, 0), 70), "UpperArmR": ((0, 1, 0), -70)},
    "celebra": {"UpperArmL": ((0, 1, 0), 120), "UpperArmR": ((0, 1, 0), -120), "ForearmL": ((1, 0, 0), -20),
                "ForearmR": ((1, 0, 0), -20), "Head": ((1, 0, 0), 8)},
    "sentado": {"Pelvis": ((1, 0, 0), 15), "ThighL": ((1, 0, 0), -55), "ThighR": ((1, 0, 0), -55), "ShinL": ((1, 0, 0), 60),
                "ShinR": ((1, 0, 0), 60), "Spine": ((1, 0, 0), -8)},
}


def poses(salida):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(salida, "esquiador_v2.blend"))
    rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 420, 560
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.54, 0.6, 1)
    for nm, e, ang in (("s", 3.5, (50, 0, 30)), ("f", 1.5, (60, 0, -140))):
        sun = bpy.data.lights.new(nm, "SUN")
        sun.energy = e
        so = bpy.data.objects.new(nm, sun)
        sc.collection.objects.link(so)
        so.rotation_euler = [math.radians(a) for a in ang]
    cam = bpy.data.cameras.new("c")
    cam.lens = 45
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    tgt = V(0, 0.1, 0.75)
    vistas = {"lado": (1, 0.0, 0.1), "frente": (0.35, 1, 0.1)}
    for nm, rot in POSES.items():
        pose(rig, rot)
        for vn, d in vistas.items():
            co.location = tgt + V(d).normalized() * 3.6
            co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(salida, "pose_%s_%s.png" % (nm, vn))
            bpy.ops.render.render(write_still=True)
        print("POSE", nm)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    modo = a[0]
    salida = a[1]
    if modo == "construir":
        construir(salida)
    elif modo == "poses":
        poses(salida)
    elif modo == "texturar":
        import ev2_textura
        ev2_textura.texturar(os.path.join(salida, "esquiador_v2.blend"), os.path.join(salida, "esquiador_v2_tex.blend"))
    elif modo == "exportar":
        import ev2_export
        ev2_export.exportar(salida, REPO)
