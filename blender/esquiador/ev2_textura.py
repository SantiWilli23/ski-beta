"""Texturas y sombreado del esquiador v2: UV, mapas de detalle propios (tela, goma, plastico, piel, metal),
oclusion ambiental horneada en el color de vertice y materiales PBR con base blanca teñible.

El color por material sale multiplicado sobre un mapa de detalle en grises, asi el juego puede recolorear con
material.color sin perder el tejido. Todo se genera aqui con numpy (sin descargas).
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# nombre: (color, rugosidad, metal, detalle, repeticiones de UV, fuerza de normal)
MATS = {
    "Shirt": ((0.93, 0.40, 0.07), 0.78, 0.0, "tela", 9, 0.9),
    "Pants": ((0.05, 0.09, 0.30), 0.74, 0.0, "tela", 9, 0.9),
    "Trim": ((0.92, 0.36, 0.05), 0.55, 0.0, "goma", 6, 0.4),
    "Helmet": ((0.05, 0.12, 0.48), 0.22, 0.0, "plastico", 3, 0.25),
    "Gloves": ((0.05, 0.07, 0.25), 0.7, 0.0, "cuero", 7, 0.8),
    "Boots": ((0.82, 0.83, 0.86), 0.32, 0.0, "plastico", 3, 0.03),
    "Hair": ((0.10, 0.065, 0.045), 0.8, 0.0, "cuero", 6, 0.5),
    "Skin": ((0.80, 0.56, 0.44), 0.55, 0.0, "piel", 5, 0.3),
    "GoggleFrame": ((0.92, 0.40, 0.06), 0.5, 0.0, "goma", 5, 0.4),
    "GoggleLens": ((0.42, 0.62, 0.78), 0.06, 0.0, None, 1, 0.0),
    "SkiNavy": ((0.05, 0.10, 0.40), 0.28, 0.0, "plastico", 2, 0.2),
    "SkiOrange": ((0.92, 0.40, 0.06), 0.3, 0.0, "plastico", 2, 0.2),
    "Poles": ((0.04, 0.04, 0.045), 0.38, 0.35, "metal", 4, 0.3),
}
TAM = 768


def _tile_noise(n, f, rng):
    """Ruido de valor teselable (n x n) con f celdas."""
    g = rng.random((f, f)).astype(np.float32)
    x = np.linspace(0, f, n, endpoint=False)
    i0 = x.astype(int)
    t = x - i0
    t = t * t * (3 - 2 * t)
    i1 = (i0 + 1) % f
    a = g[np.ix_(i0, i0)] * (1 - t)[:, None] * (1 - t)[None, :]
    b = g[np.ix_(i0, i1)] * (1 - t)[:, None] * t[None, :]
    c = g[np.ix_(i1, i0)] * t[:, None] * (1 - t)[None, :]
    d = g[np.ix_(i1, i1)] * t[:, None] * t[None, :]
    return a + b + c + d


def altura(tipo, rng):
    n = TAM
    u = np.arange(n, dtype=np.float32) / n
    X, Y = np.meshgrid(u, u)
    if tipo == "tela":
        # sarga de poliester: hilos cruzados con desplazamiento diagonal y fibra irregular
        N = 48
        a = np.sin(2 * np.pi * (X * N + Y * N * 0.5)) * 0.5 + 0.5
        b = np.sin(2 * np.pi * (Y * N)) * 0.5 + 0.5
        sarga = np.maximum(a * 0.6 + b * 0.4, 0)
        h = sarga * 0.65 + _tile_noise(n, 64, rng) * 0.25 + _tile_noise(n, 8, rng) * 0.10
    elif tipo == "goma":
        h = _tile_noise(n, 96, rng) * 0.4 + _tile_noise(n, 12, rng) * 0.2 + 0.4 * (np.sin(2 * np.pi * Y * 24) * 0.5 + 0.5) * 0.5
    elif tipo == "cuero":
        c = _tile_noise(n, 40, rng)
        h = np.abs(c - 0.5) * 1.6 + _tile_noise(n, 120, rng) * 0.2
    elif tipo == "piel":
        h = _tile_noise(n, 128, rng) * 0.5 + _tile_noise(n, 32, rng) * 0.3 + _tile_noise(n, 8, rng) * 0.2
    elif tipo == "metal":
        h = _tile_noise(n, 256, rng) * 0.2 + (np.sin(2 * np.pi * Y * 180 + _tile_noise(n, 6, rng) * 6) * 0.5 + 0.5) * 0.15 + 0.6
    else:  # plastico: piel de naranja muy fina y algun roce
        h = _tile_noise(n, 24, rng) * 0.06 + 0.55
    h = (h - h.min()) / (h.max() - h.min() + 1e-6)
    return h.astype(np.float32)


def a_imagen(nombre, arr, no_color=True):
    img = bpy.data.images.new(nombre, TAM, TAM, alpha=False)
    img.colorspace_settings.name = "Non-Color" if no_color else "sRGB"
    rgba = np.ones((TAM, TAM, 4), dtype=np.float32)
    rgba[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    img.file_format = "JPEG"
    return img


def mapas(tipo, fuerza, rng):
    h = altura(tipo, rng)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza * 6
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza * 6
    nz = np.ones_like(h)
    L = np.sqrt(gx * gx + gy * gy + nz * nz)
    normal = np.stack([-gx / L * 0.5 + 0.5, -gy / L * 0.5 + 0.5, nz / L * 0.5 + 0.5], -1)
    base = 0.80 + 0.20 * h        # detalle multiplicable, casi blanco
    if tipo == "plastico":
        base = 0.96 + 0.04 * h    # plastico duro: casi liso, sin manchas de albedo
    return base, normal


def uv(ob, rep):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # repeticion del detalle: el tejido se repite rep veces por unidad
    me = ob.data
    capa = me.uv_layers.active
    a = np.empty(len(capa.data) * 2, dtype=np.float32)
    capa.data.foreach_get("uv", a)
    a = a.reshape(-1, 2)
    a -= a.min(0)
    m = a.max()
    a = a / (m if m > 0 else 1) * rep
    capa.data.foreach_set("uv", a.ravel())


def ao_vertices(obs, rayos=14, dist=0.14, semilla=3):
    """Oclusion ambiental por vertice, lanzando rayos contra todo el cuerpo; se guarda como color de vertice."""
    dg = bpy.context.evaluated_depsgraph_get()
    vs, tr = [], []
    off = 0
    for ob in obs:
        me = ob.data
        mw = ob.matrix_world
        for v in me.vertices:
            vs.append(mw @ v.co)
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            tr.append(tuple(off + i for i in t.vertices))
        off += len(me.vertices)
    bvh = BVHTree.FromPolygons(vs, tr)
    rng = np.random.default_rng(semilla)
    for ob in obs:
        me = ob.data
        mw3 = ob.matrix_world.to_3x3()
        ao = np.ones(len(me.vertices), dtype=np.float32)
        for i, v in enumerate(me.vertices):
            p = ob.matrix_world @ v.co
            n = (mw3 @ v.normal).normalized()
            t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = n.cross(t)
            acc = 0.0
            for _ in range(rayos):
                r1, r2 = rng.random(2)
                s = math.sqrt(r1)
                ph = 2 * math.pi * r2
                d = (t * (s * math.cos(ph)) + b * (s * math.sin(ph)) + n * math.sqrt(max(0.0, 1 - r1))).normalized()
                hit = bvh.ray_cast(p + n * 0.0015, d, dist)
                if hit[0] is not None:
                    acc += 1 - hit[3] / dist
            ao[i] = 1 - acc / rayos
        ao = 0.35 + 0.65 * ao
        # suavizado de 2 pasadas sobre aristas para quitar el ruido de muestreo
        pares = np.array([e.vertices[:] for e in me.edges], dtype=np.int32)
        for _ in range(2):
            s = np.zeros_like(ao)
            c = np.zeros_like(ao)
            np.add.at(s, pares[:, 0], ao[pares[:, 1]])
            np.add.at(s, pares[:, 1], ao[pares[:, 0]])
            np.add.at(c, pares[:, 0], 1)
            np.add.at(c, pares[:, 1], 1)
            ao = 0.5 * ao + 0.5 * s / np.maximum(c, 1)
        if "AO" in me.color_attributes:
            me.color_attributes.remove(me.color_attributes["AO"])
        ca = me.color_attributes.new("AO", "BYTE_COLOR", "POINT")
        col = np.ones((len(me.vertices), 4), dtype=np.float32)
        col[:, :3] = ao[:, None]
        ca.data.foreach_set("color", col.ravel())
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = list(me.color_attributes).index(ca)


def material(nombre, spec, rng, ao=True):
    col, rug, met, tipo, rep, fuerza = spec
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    bs.inputs["Roughness"].default_value = rug
    bs.inputs["Metallic"].default_value = met
    if nombre == "GoggleLens":
        bs.inputs["Base Color"].default_value = col + (1,)
        bs.inputs["IOR"].default_value = 1.45
        bs.inputs["Alpha"].default_value = 0.55
        m.surface_render_method = "BLENDED"
        return m
    base, normal = mapas(tipo, fuerza, rng)
    ib = nt.nodes.new("ShaderNodeTexImage")
    ib.image = a_imagen("%s_detalle" % nombre, base, False)
    ib.image.colorspace_settings.name = "sRGB"
    ib.extension = "REPEAT"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = col + (1,)
    nt.links.new(ib.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
    inn = nt.nodes.new("ShaderNodeTexImage")
    inn.image = a_imagen("%s_normal" % nombre, normal)
    inn.extension = "REPEAT"
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.0
    nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if tipo == "tela":
        bs.inputs["Sheen Weight"].default_value = 0.6
        bs.inputs["Sheen Roughness"].default_value = 0.45
    if tipo == "plastico":
        bs.inputs["Coat Weight"].default_value = 0.6
        bs.inputs["Coat Roughness"].default_value = 0.08
    return m


def texturar(blend_in, blend_out):
    bpy.ops.wm.open_mainfile(filepath=blend_in)
    rng = np.random.default_rng(11)
    cuerpos = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Body_")]
    for ob in cuerpos:
        g = ob.name[5:]
        spec = MATS[g]
        uv(ob, spec[4])
        ob.data.materials.clear()
        ob.data.materials.append(material(g, spec, rng))
    ao_vertices(cuerpos)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("TEXTURA_OK", len(cuerpos))
