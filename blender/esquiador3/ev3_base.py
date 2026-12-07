"""Base del esquiador v3: lee el volcado del cuerpo hiperrealista original (hecho en JS por buildBody),
lo pasa a Blender y reune utilidades de pesos, camara y renders de control.

Coordenadas: three (x, y, z) -> Blender (x, -z, y). El personaje mira hacia +Y, Z arriba.
"""
import json
import math
import os
import shutil
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("EV3_REPO") or os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(REPO, "blender", "esquiador"))
import ev2_lib as L  # noqa: E402
from ev2_lib import V, k  # noqa: E402

HUESOS = ["Root", "Pelvis", "Spine", "Chest", "Head", "UpperArmL", "ForearmL", "HandL", "UpperArmR", "ForearmR",
          "HandR", "ThighL", "ShinL", "FootL", "ThighR", "ShinR", "FootR"]
IH = {n: i for i, n in enumerate(HUESOS)}


def b3(x, y, z):
    return Vector((x, -z, y))


# ------------------------------------------------------------------ escena y armadura

def armadura():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = tempfile.mkdtemp()
    g = os.path.join(t, "skier_real.glb")
    shutil.copy(os.path.join(REPO, "models", "old", "skier_real.wasm"), g)
    bpy.ops.import_scene.gltf(filepath=g)
    rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    for o in list(bpy.data.objects):
        if o != rig:
            bpy.data.objects.remove(o, do_unlink=True)
    rig.hide_render = True
    J = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}
    return rig, J


# ------------------------------------------------------------------ volcado

class Pieza:
    """Una malla del volcado: vertices (Blender), triangulos, material por triangulo y pesos (n x 17)."""

    def __init__(self, m):
        P = np.array(m["position"], dtype=np.float64).reshape(-1, 3)
        self.nombre = m["name"]
        self.v = np.stack([P[:, 0], -P[:, 2], P[:, 1]], axis=1)
        idx = np.array(m["index"] if m.get("index") else range(len(P)), dtype=np.int64).reshape(-1, 3)
        self.t = idx
        self.mats = [x["name"] or "Logo" for x in m["mats"]]
        self.tm = np.zeros(len(idx), dtype=np.int32)
        for g in (m.get("groups") or []):
            a = g["start"] // 3
            self.tm[a:a + g["count"] // 3] = g["materialIndex"]
        W = np.zeros((len(P), len(HUESOS)), dtype=np.float32)
        if m.get("skinIndex"):
            si = np.array(m["skinIndex"], dtype=np.int64).reshape(-1, 4)
            sw = np.array(m["skinWeight"], dtype=np.float32).reshape(-1, 4)
            nb = np.array([IH[n] for n in m["bones"]])
            for j in range(4):
                np.add.at(W, (np.arange(len(P)), nb[si[:, j]]), sw[:, j])
        s = W.sum(axis=1, keepdims=True)
        s[s == 0] = 1
        self.w = W / s
        c = [x["color"] for x in m["mats"]]
        self.color = [tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) for h in c]

    def objeto(self, nombre=None, mat=None, col="GEO", filtro=None):
        """Crea la malla en Blender (solo los triangulos del material `mat` o que cumplan `filtro`)."""
        sel = np.ones(len(self.t), dtype=bool)
        if mat is not None:
            sel &= np.isin(self.tm, [i for i, n in enumerate(self.mats) if n in ([mat] if isinstance(mat, str) else mat)])
        if filtro is not None:
            cen = self.v[self.t].mean(axis=1)
            sel &= filtro(cen)
        T = self.t[sel]
        usados, inv = np.unique(T, return_inverse=True)
        ob = L.nuevo(nombre or self.nombre, [Vector(p) for p in self.v[usados]], [tuple(map(int, t)) for t in inv.reshape(-1, 3)], col)
        return ob


def leer(ruta):
    d = json.load(open(ruta, encoding="utf-8"))
    out = {}
    for m in d:
        p = Pieza(m)
        out[p.nombre] = p
    return out


def soldar(ob, dist=1e-5):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


# ------------------------------------------------------------------ pesos

class Fuente:
    """Pesos de las piezas originales, interpolados desde el triangulo mas cercano."""

    def __init__(self, piezas):
        vs, ts, ws = [], [], []
        n = 0
        for p in piezas:
            vs.append(p.v)
            ts.append(p.t + n)
            ws.append(p.w)
            n += len(p.v)
        self.v = np.concatenate(vs)
        self.t = np.concatenate(ts)
        self.w = np.concatenate(ws)
        self.bvh = BVHTree.FromPolygons([tuple(p) for p in self.v], [tuple(map(int, t)) for t in self.t])

    def en(self, co):
        loc, nrm, i, d = self.bvh.find_nearest(co)
        t = self.t[i]
        a, b, c = (self.v[q] for q in t)
        p = np.array(loc)
        v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
        d20, d21 = v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-18:
            return self.w[t[0]]
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        u = 1 - v - w
        bar = np.clip([u, v, w], 0, 1)
        bar = bar / bar.sum()
        return bar[0] * self.w[t[0]] + bar[1] * self.w[t[1]] + bar[2] * self.w[t[2]]


def coords(ob):
    n = len(ob.data.vertices)
    a = np.empty(n * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(np.float64)


def poner_coords(ob, a):
    ob.data.vertices.foreach_set("co", np.asarray(a, dtype=np.float32).ravel())
    ob.data.update()


def normales(ob):
    n = len(ob.data.vertices)
    a = np.empty(n * 3, dtype=np.float32)
    ob.data.vertex_normals.foreach_get("vector", a)
    return a.reshape(-1, 3).astype(np.float64)


def aristas(ob):
    n = len(ob.data.edges)
    e = np.empty(n * 2, dtype=np.int32)
    ob.data.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def alisar_pesos(ob, W, veces=4):
    e = aristas(ob)
    n = len(W)
    deg = np.zeros(n)
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    deg[deg == 0] = 1
    for _ in range(veces):
        acc = np.zeros_like(W)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        np.add.at(acc, e[:, 1], W[e[:, 0]])
        W = 0.5 * W + 0.5 * acc / deg[:, None]
    return W


def limitar4(W):
    ord_ = np.argsort(-W, axis=1)[:, :4]
    out = np.zeros_like(W)
    r = np.arange(len(W))[:, None]
    out[r, ord_] = W[r, ord_]
    s = out.sum(axis=1, keepdims=True)
    s[s == 0] = 1
    return out / s


def pesar(ob, rig, fuente=None, hueso=None, alisar=2, mezcla=None):
    """Pone grupos de vertices y modificador de armadura. `hueso` = rigido; si no, transfiere de `fuente`."""
    n = len(ob.data.vertices)
    W = np.zeros((n, len(HUESOS)), dtype=np.float32)
    if hueso is not None:
        W[:, IH[hueso]] = 1
    else:
        for v in ob.data.vertices:
            W[v.index] = fuente.en(v.co)
        if alisar:
            W = alisar_pesos(ob, W, alisar)
        if mezcla:
            W = mezcla(coords(ob), W)
    W = limitar4(W)
    ob.vertex_groups.clear()
    grupos = [ob.vertex_groups.new(name=h) for h in HUESOS]
    for j in range(len(HUESOS)):
        nz = np.nonzero(W[:, j] > 0.002)[0]
        q = np.round(W[nz, j] * 255).astype(int)
        for val in np.unique(q):
            grupos[j].add([int(i) for i in nz[q == val]], float(val) / 255, "REPLACE")
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    ob.parent = rig
    return W


# ------------------------------------------------------------------ renders de control

def camara_orbita(nombre, objetivo, dist, ang, alto=0.2, fov=36):
    """ang = 0 mira al personaje de frente (camara en +Y)."""
    cam = bpy.data.cameras.new(nombre)
    cam.sensor_fit = "VERTICAL"
    cam.angle = math.radians(fov)
    ob = bpy.data.objects.new(nombre, cam)
    bpy.context.scene.collection.objects.link(ob)
    t = Vector(objetivo)
    ob.location = t + Vector((math.sin(ang) * dist, math.cos(ang) * dist, alto))
    ob.rotation_euler = (t - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def escena_control(motor="BLENDER_EEVEE"):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.42, 0.47, 0.55, 1)
    bg.inputs[1].default_value = 0.75
    for nombre, rot, e, col in (("sol", (50, 0, 150), 3.2, (1.0, 0.95, 0.88)), ("relleno", (65, 0, -60), 0.9, (0.8, 0.87, 1.0)),
                                ("contra", (60, 0, 10), 1.4, (0.85, 0.9, 1.0))):
        lz = bpy.data.lights.new(nombre, "SUN")
        lz.energy, lz.color = e, col
        lz.angle = math.radians(4)
        o = bpy.data.objects.new(nombre, lz)
        sc.collection.objects.link(o)
        o.rotation_euler = tuple(math.radians(a) for a in rot)
    sc.view_settings.view_transform = "Standard"


VISTAS = {"frente": (0.0, 4.6, 0.2, 0.75, 36), "34": (0.7, 4.6, 0.2, 0.75, 36), "lado": (math.pi / 2, 4.6, 0.2, 0.75, 36),
          "atras": (math.pi, 4.6, 0.2, 0.75, 36), "34atras": (3.84, 4.6, 0.2, 0.75, 36),
          "torso": (0.45, 1.75, 0.12, 1.07, 36), "cabeza": (0.5, 0.95, 0.04, 1.28, 32), "botas": (0.9, 1.3, 0.2, 0.2, 36),
          "manos": (0.75, 1.2, 0.1, 0.9, 36), "codo": (0.55, 0.85, 0.1, 1.0, 36), "codo2": (1.7, 0.85, 0.15, 1.0, 36), "pierna": (1.25, 1.8, 0.1, 0.5, 36), "espalda": (3.5, 1.9, 0.2, 1.02, 36),
          "cuello": (0.2, 0.75, 0.16, 1.17, 32), "cara": (0.0, 0.62, -0.05, 1.27, 30), "cara34": (0.8, 0.62, -0.03, 1.27, 30),
          "perfil": (1.5708, 0.8, 0.0, 1.31, 32), "casco": (0.55, 1.0, 0.35, 1.40, 32), "nuca": (3.5, 0.9, 0.2, 1.36, 32),
          "rostro": (0.0, 0.5, 0.02, 1.30, 30), "rostro34": (0.75, 0.5, 0.02, 1.30, 30), "rostrolado": (1.5708, 0.5, 0.02, 1.30, 30),
          "rostroabajo": (0.35, 0.5, -0.12, 1.30, 30)}


CENTROS = {"codo": (-.2, .08), "codo2": (.2, .08), "perfil": (0, .14), "cara": (0, .1), "cara34": (0, .12), "rostro": (0, .17), "rostro34": (0, .15), "rostrolado": (0, .14), "rostroabajo": (0, .16)}


def renderizar(salida, vistas, ancho=760, alto=900, motor="BLENDER_EEVEE", muestras=32, prefijo=""):
    sc = bpy.context.scene
    sc.render.engine = motor
    if motor == "CYCLES":
        sc.cycles.samples = muestras
        sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = ancho, alto
    sc.render.film_transparent = False
    for n in vistas:
        a, d, h, z, f = VISTAS[n]
        centro = CENTROS.get(n, (0, 0))
        cam = camara_orbita("cam_" + n, (centro[0], centro[1], z), d, a, h, f)
        sc.camera = cam
        sc.render.filepath = os.path.join(salida, prefijo + n + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam)


def material_plano(nombre, color, rug=0.7, metal=0.0):
    m = bpy.data.materials.get(nombre)
    if m is None:
        m = bpy.data.materials.new(nombre)
        m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rug
    p.inputs["Metallic"].default_value = metal
    return m
