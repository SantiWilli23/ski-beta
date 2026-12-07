"""Color, textura y sombreado del esquiador v3.

Cada materia tiene su mapa propio (generado aqui con numpy, sin descargas): un detalle en grises que multiplica el
color (asi el juego puede teñir cada material) y un mapa de normales. La oclusion ambiental y la suciedad de las
cavidades van en el color de vertice, junto con el tinte de la cara (labios, mejillas).
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import ev3_base as B
import ev3_util as U
from ev3_base import L
import ev2_textura as T2

TAM = 512
CHICAS = ("canale", "cordura", "cuero", "cincha", "goma", "piel", "pelo")  # con la mitad de lado basta
UVE = 10.0  # unidades UV por metro (una repeticion cada 10 cm)

# material -> (textura, fuerza de normal, rugosidad, metal)
BASE = {
    "Shirt": ("tela", 1.0, .72, 0), "JacketSeam": ("tela", .9, .64, 0), "Pants": ("tela", .9, .76, 0),
    "PantSeam": ("tela", .8, .66, 0), "PantPanel": ("cordura", .9, .60, 0), "PantCuff": ("cordura", .8, .64, 0),
    "Collar": ("canale", 1.0, .84, 0), "Gloves": ("cuero", .8, .58, 0), "GloveSeam": ("cuero", .7, .52, 0),
    "Strap": ("cincha", .7, .74, 0), "BootStrap": ("goma", .35, .44, 0), "BootSole": ("goma", .8, .86, 0),
    "Boots": (None, 0, .32, 0), "Helmet": (None, 0, .27, .05), "HelmetRidge": ("goma", .30, .44, .05),
    "GoggleFrame": (None, 0, .38, 0), "SkiOrange": (None, 0, .34, 0), "Skin": ("piel", .14, .56, 0),
    "Hair": ("pelo", .9, .62, 0), "Vent": (None, 0, .86, 0), "Zipper": (None, 0, .42, .55),
    "Metal": (None, 0, .30, .95), "GoggleLens": (None, 0, .06, .92),
}
POR_VERSION = {
    "a": {},
    "b": {"Shirt": ("ripstop", .9, .60, 0), "Pants": ("ripstop", .8, .66, 0), "JacketSeam": ("cordura", 1.0, .74, 0),
          "Collar": ("tela", .9, .70, 0)},
    "c": {"Shirt": ("nylon", .75, .50, 0), "JacketSeam": ("nylon", .65, .46, 0), "Collar": ("tela", .9, .74, 0),
          "Pants": ("tela", 1.0, .70, 0)},
}
# detalle de albedo: minimo del multiplicador por textura
SUELO = {"tela": .82, "ripstop": .84, "nylon": .90, "cordura": .74, "canale": .74, "cuero": .80, "cincha": .72,
         "goma": .86, "piel": .93, "pelo": .55}


def _linea(x, ancho):
    d = np.abs(x - np.round(x))
    return np.clip(1 - d / ancho, 0, 1)


def altura(tipo, rng):
    n = TAM // 2 if tipo in CHICAS else TAM
    u = np.arange(n, dtype=np.float32) / n
    X, Y = np.meshgrid(u, u)
    N = lambda f: T2._tile_noise(n, f, rng)  # noqa: E731
    dos = 2 * np.pi
    if tipo in ("tela", "ripstop", "nylon"):
        wx = X + .004 * (N(16) - .5)
        wy = Y + .004 * (N(16) - .5)
        sarga = (np.sin(dos * (wx * 40 + wy * 20)) * .5 + .5) * .6 + (np.sin(dos * wy * 40) * .5 + .5) * .4
        if tipo == "tela":
            h = sarga * .52 + N(96) * .18 + N(32) * .14 + N(9) * .16
        elif tipo == "ripstop":
            g = np.maximum(_linea(wx * 16, .16), _linea(wy * 16, .16))
            h = sarga * .22 + g * .50 + N(96) * .12 + N(10) * .16
        else:
            g = np.maximum(_linea(wx * 24, .12), _linea(wy * 24, .12))
            arruga = 1 - np.abs(N(11) - .5) * 2
            h = sarga * .10 + g * .16 + arruga ** 3 * .50 + N(28) * .24
    elif tipo == "cordura":
        px = np.sin(dos * X * 28) * .5 + .5
        py = np.sin(dos * Y * 28) * .5 + .5
        damero = ((np.floor(X * 28) + np.floor(Y * 28)) % 2).astype(np.float32)
        h = (px * damero + py * (1 - damero)) * .68 + N(128) * .20 + N(12) * .12
    elif tipo == "canale":
        wx = X + .006 * (N(8) - .5)
        h = np.abs(np.sin(np.pi * wx * 30)) ** .55 * .74 + (np.sin(dos * (Y * 60 + wx * 30)) * .5 + .5) * .12 + N(90) * .14
    elif tipo == "cuero":
        c = N(36)
        d = N(58)
        h = np.minimum(np.abs(c - .5) * 3.0, 1) * .55 + np.minimum(np.abs(d - .5) * 3.0, 1) * .25 + N(140) * .20
    elif tipo == "cincha":
        h = np.abs(np.sin(np.pi * (Y * 44 + .15 * np.sin(dos * X * 44)))) * .62 + (np.sin(dos * X * 44) * .5 + .5) * .2 + N(80) * .18
    elif tipo == "goma":
        h = N(110) * .45 + N(40) * .35 + N(9) * .20
    elif tipo == "piel":
        h = N(150) * .42 + N(64) * .28 + N(18) * .18 + N(6) * .12
    else:  # pelo
        h = (np.sin(dos * X * 70 + N(7) * 9 + N(24) * 3) * .5 + .5) * .6 + (np.sin(dos * X * 151 + N(11) * 8) * .5 + .5) * .25 + N(64) * .15
    h = (h - h.min()) / (h.max() - h.min() + 1e-6)
    return h.astype(np.float32)


_IMG = {}


def mapas(tipo):
    """(detalle, normal) como imagenes empaquetadas; una pareja por textura, compartida entre materiales."""
    if tipo in _IMG:
        return _IMG[tipo]
    rng = np.random.default_rng(sum(map(ord, tipo)))
    h = altura(tipo, rng)
    suelo = SUELO[tipo]
    base = suelo + (1 - suelo) * h
    n = h.shape[0]
    base *= 1 - .035 * T2._tile_noise(n, 4, rng)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2.2
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.2
    largo = np.sqrt(gx * gx + gy * gy + 1)
    normal = np.stack([-gx / largo * .5 + .5, -gy / largo * .5 + .5, 1 / largo * .5 + .5], -1)
    out = []
    for nombre, arr, espacio in (("v3_%s_d" % tipo, base, "sRGB"), ("v3_%s_n" % tipo, normal, "Non-Color")):
        img = bpy.data.images.new(nombre, n, n, alpha=False)
        img.colorspace_settings.name = espacio
        rgba = np.ones((n, n, 4), dtype=np.float32)
        rgba[..., :3] = arr if arr.ndim == 3 else arr[..., None]
        img.pixels.foreach_set(rgba.astype(np.float32).ravel())
        img.file_format = "JPEG"
        img.pack()
        out.append(img)
    _IMG[tipo] = out
    return out


def uv_caja(ob):
    """UV de caja: la textura mantiene su tamaño real en todas las piezas."""
    me = ob.data
    nl = len(me.loops)
    vi = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", vi)
    total = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_total", total)
    nor = np.empty(len(me.polygons) * 3, dtype=np.float32)
    me.polygons.foreach_get("normal", nor)
    nor = np.repeat(nor.reshape(-1, 3), total, axis=0)
    P = B.coords(ob)[vi]
    eje = np.argmax(np.abs(nor) * np.array((1.0, 1.04, .92)), axis=1)
    signo = np.where(nor[np.arange(nl), eje] >= 0, 1.0, -1.0)
    uv = np.zeros((nl, 2))
    m = eje == 0
    uv[m] = np.stack([P[m, 1] * signo[m], P[m, 2]], 1)
    m = eje == 1
    uv[m] = np.stack([-P[m, 0] * signo[m], P[m, 2]], 1)
    m = eje == 2
    uv[m] = np.stack([P[m, 0] * signo[m], P[m, 1]], 1)
    capa = me.uv_layers.new(name="UVMap")
    capa.data.foreach_set("uv", (uv * UVE).astype(np.float32).ravel())


def vecinos(ob):
    e = B.aristas(ob)
    n = len(ob.data.vertices)
    deg = np.zeros(n)
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    return e, np.maximum(deg, 1)


def media(v, e, deg):
    acc = np.zeros_like(v)
    np.add.at(acc, e[:, 0], v[e[:, 1]])
    np.add.at(acc, e[:, 1], v[e[:, 0]])
    return acc / (deg[:, None] if v.ndim == 2 else deg)


# material -> (peso de la oclusion, peso de la cavidad)
OCL = {"Skin": (.55, .35), "Boots": (.55, .55), "Helmet": (.5, .4), "HelmetRidge": (.5, .4), "Metal": (.45, .45),
       "GoggleLens": (.0, .0), "GoggleFrame": (.45, .3), "Vent": (.6, .3), "Hair": (.6, .5), "Shirt": (.72, .80),
       "JacketSeam": (.72, .6), "Pants": (.72, .75), "Collar": (.72, .6)}


def sombreado_vertices(piezas, rayos=14, dist=.085):
    vs, tr, off = [], [], 0
    for ob, mat, W in piezas:
        if mat == "GoggleLens":
            continue
        me = ob.data
        me.calc_loop_triangles()
        vs += [tuple(p) for p in B.coords(ob)]
        tr += [tuple(off + i for i in t.vertices) for t in me.loop_triangles]
        off += len(me.vertices)
    bvh = BVHTree.FromPolygons(vs, tr)
    rng = np.random.default_rng(5)
    # direcciones de coseno repartidas, giradas al azar en cada vertice
    k = np.arange(rayos) + .5
    r = np.sqrt(k / rayos)
    fi = k * 2.399963
    local = np.stack([r * np.cos(fi), r * np.sin(fi), np.sqrt(np.maximum(1 - r * r, 0))], 1)
    for ob, mat, W in piezas:
        P, Nn = B.coords(ob), B.normales(ob)
        e, deg = vecinos(ob)
        po, pc = OCL.get(mat, (.66, .55))
        ao = np.ones(len(P))
        if po:
            a = np.where(np.abs(Nn[:, 2:3]) < .9, np.array((0., 0, 1)), np.array((1., 0, 0)))
            t = np.cross(Nn, a)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            bi = np.cross(Nn, t)
            giro = rng.random(len(P)) * 2 * np.pi
            c, s = np.cos(giro)[:, None], np.sin(giro)[:, None]
            t, bi = t * c + bi * s, bi * c - t * s
            for i in range(len(P)):
                D = local[:, 0:1] * t[i] + local[:, 1:2] * bi[i] + local[:, 2:3] * Nn[i]
                o = Vector(P[i] + Nn[i] * .0012)
                acc = 0.0
                for d in D.tolist():
                    h = bvh.ray_cast(o, d, dist)
                    if h[0] is not None:
                        acc += 1 - .75 * h[3] / dist
                ao[i] = 1 - acc / rayos
            for _ in range(2):
                ao = .45 * ao + .55 * media(ao, e, deg)
        largo = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)
        lm = np.zeros(len(P))
        np.add.at(lm, e[:, 0], largo)
        np.add.at(lm, e[:, 1], largo)
        lm = np.maximum(lm / deg, 1e-5)
        cur = ((media(P, e, deg) - P) * Nn).sum(1) / lm
        cur = .5 * cur + .5 * media(cur, e, deg)
        val = (1 - po * (1 - np.clip(ao * 1.08, 0, 1))) * (1 - pc * np.clip(cur * 1.5 - .02, 0, .42))
        # lo que sobresale queda un poco mas claro que lo hundido (desgaste), sin pasar de 1
        val *= .955 + .045 * np.clip(.35 - cur * 3.0, 0, 1)
        if mat in ("Shirt", "Pants", "JacketSeam", "Collar", "Gloves", "Boots"):
            val *= 1 - .05 * np.clip(U.ruido_np(P, 14, 21.0, 3), -1, 1) * (0.4 if mat == "Boots" else 1)
        col = np.ones((len(P), 4), dtype=np.float32)
        at = ob.data.color_attributes.get("tinte")
        if at is not None:
            tmp = np.empty(len(P) * 4, dtype=np.float32)
            at.data.foreach_get("color", tmp)
            col = tmp.reshape(-1, 4)
            ob.data.color_attributes.remove(at)
        col[:, :3] = np.clip(col[:, :3] * val[:, None], 0, 1)
        col[:, 3] = 1
        nuevo = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        nuevo.data.foreach_set("color", col.astype(np.float32).ravel())
        ob.data.color_attributes.active_color = nuevo
        ob.data.color_attributes.render_color_index = 0


def material(mat, spec, modo):
    tipo, fuerza, rug, met = spec
    hx = U.COLORES.get(mat, ("808080",))[0]
    col = U.lineal(hx) + (1,)
    viejo = bpy.data.materials.get(mat)
    if viejo:
        viejo.name = "viejo_" + mat
    m = bpy.data.materials.new(mat)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = col
    bs.inputs["Roughness"].default_value = rug
    bs.inputs["Metallic"].default_value = met
    salida = None
    if tipo:
        det, nor = mapas(tipo)
        ib = nt.nodes.new("ShaderNodeTexImage")
        ib.image = det
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(ib.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = col
        salida = mix.outputs[2]
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = nor
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = fuerza
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
        if modo in ("4", "final"):
            # rugosidad variable (en el juego se toma del mismo mapa de detalle)
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = .45, 1.0
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rug * .78, min(rug * 1.14, 1)
            nt.links.new(ib.outputs["Color"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bs.inputs["Roughness"])
    if modo in ("4", "final"):
        vc = nt.nodes.new("ShaderNodeAttribute")
        vc.attribute_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(vc.outputs["Color"], mix.inputs[7])
        if salida is not None:
            nt.links.new(salida, mix.inputs[6])
        else:
            mix.inputs[6].default_value = col
        salida = mix.outputs[2]
        if tipo in ("tela", "ripstop", "canale", "nylon", "cordura"):
            bs.inputs["Sheen Weight"].default_value = .25
            bs.inputs["Sheen Roughness"].default_value = .5
            bs.inputs["Sheen Tint"].default_value = (min(col[0] * 3 + .05, 1), min(col[1] * 3 + .06, 1),
                                                     min(col[2] * 3 + .08, 1), 1)
        if mat in ("Boots", "Helmet"):
            bs.inputs["Coat Weight"].default_value = .25
            bs.inputs["Coat Roughness"].default_value = .1
    if salida is not None:
        nt.links.new(salida, bs.inputs["Base Color"])
    return m


def aplicar(piezas, D, modo, version="a"):
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    tabla = dict(BASE)
    tabla.update(POR_VERSION[version])
    for ob, mat, W in piezas:
        spec = tabla.get(mat, (None, 0, .6, 0))
        if spec[0]:
            if ob.get("uv_propia"):          # la cara trae la UV del paquete; el poro va en caja como el resto
                for capa in list(ob.data.uv_layers):
                    ob.data.uv_layers.remove(capa)
            uv_caja(ob)
    if modo in ("4", "final", "export"):
        sombreado_vertices(piezas)
    for ob, mat, W in piezas:
        spec = tabla.get(mat, (None, 0, .6, 0))
        ob.data.materials.clear()
        ob.data.materials.append(material(mat, spec, modo))


def luces_finales():
    """Pasos 5 a 8 para los renders de control: sol bajo calido, cielo frio, contraluz, nieve y polvo en el aire."""
    sc = bpy.context.scene
    for o in list(sc.collection.objects):
        if o.type == "LIGHT" and o.data.type == "SUN":
            bpy.data.objects.remove(o)
    w = sc.world
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -.35, .75
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], rampa.inputs["Fac"])
    cr = rampa.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (.55, .60, .68, 1)
    cr.elements[1].position, cr.elements[1].color = 1.0, (.10, .22, .46, 1)
    e = cr.elements.new(.36)
    e.color = (.72, .80, .90, 1)
    nt.links.new(rampa.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .85
    for nombre, rot, en, col, ang in (("sol", (52, 0, 142), 3.4, (1.0, .92, .80), 1.8), ("relleno", (72, 0, -70), .55, (.70, .80, 1.0), 20),
                                      ("contra", (62, 0, 24), 2.4, (.86, .91, 1.0), 3)):
        lz = bpy.data.lights.new(nombre + "_f", "SUN")
        lz.energy, lz.color, lz.angle = en, col, math.radians(ang)
        o = bpy.data.objects.new(nombre + "_f", lz)
        sc.collection.objects.link(o)
        o.rotation_euler = tuple(math.radians(a) for a in rot)
    n = 90
    verts, caras = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - .5) * 14, (j / n - .5) * 14
            lejos = L.smooth(.35, 1.2, math.hypot(x, y * .6))
            verts.append((x, y, -.004 + lejos * (.05 * L.ruido(Vector((x, y, 0)), 1.6, 3.0, 3) + .006 * L.ruido(Vector((x, y, 0)), 11, 5.0, 2))))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            caras.append((a, a + 1, a + n + 2, a + n + 1))
    suelo = L.nuevo("nieve", verts, caras, "CTX")
    suelo.data.materials.append(B.material_plano("nieve_suelo", (.74, .78, .84), .55))
    suelo.data.polygons.foreach_set("use_smooth", [True] * len(caras))
    rnd = np.random.RandomState(3)
    copo = B.material_plano("copo", (.9, .93, .98), .4)
    base = L.elipsoide("copo", (0, 0, 0), (1, 1, 1), sub=1)
    base.data.materials.append(copo)
    for i in range(90):
        o = base.copy()
        sc.collection.objects.link(o)
        o.location = (rnd.uniform(-1.4, 1.4), rnd.uniform(-1.6, .8), rnd.uniform(.02, 1.9))
        o.scale = (rnd.uniform(.0015, .0035),) * 3
    base.hide_render = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -.12
