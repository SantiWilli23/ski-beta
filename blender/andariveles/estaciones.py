"""Estaciones de andarivel de Ski Beta (módulos de superficie dura) en los 8 pasos de la skill diseno-3d-8-pasos.

Todo está en el espacio del JUEGO (Three.js: x derecha, y arriba, z hacia el cable) y en metros; la rueda queda en y=0 y el
juego la sube a la altura del cable. Cada módulo es una lista de objetos `<módulo>__<kind>`; el kind elige el material
compartido del juego (hormigón, acero, pintura grafito/amarilla, goma, madera, vidrio, nieve, luz, acento, piel).

Texturas repetibles compartidas (hormigón, acero, madera, nieve): se generan aquí (ruido periódico, sin descargas), se usan
en los renders de control y se incrustan en el GLB. Cada módulo lleva ademas AO horneada en el color de vértice.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas import Grupo, M, ROT, k  # noqa: E402

# kind -> (nombre del material en el juego, color de base, textura, tamaño de baldosa en m, rugosidad, metal)
KINDS = {
    "cn": ("concrete", "#b3b4af", "concreto", 2.0, (0.72, 0.95), 0.0),
    "st": ("steel-alloy", "#a9b0b8", "acero", 0.8, (0.32, 0.55), 1.0),
    "gr": ("paint-graphite", "#565d66", "acero", 0.8, (0.40, 0.65), 0.15),
    "yl": ("paint-yellow", "#e3b53a", "acero", 0.8, (0.40, 0.62), 0.1),
    "ac": ("paint-accent", "#c4673a", "acero", 0.8, (0.40, 0.62), 0.1),
    "rb": ("rubber", "#2d3035", None, 0.6, (0.75, 0.95), 0.0),
    "wd": ("wood", "#8f6d49", "madera", 1.0, (0.65, 0.92), 0.0),
    "gl": ("glass", "#445766", None, 1.0, (0.04, 0.10), 0.0),
    "sn": ("snow", "#f4f8fc", "nieve", 1.6, (0.38, 0.7), 0.0),
    "lit": ("lit", "#ffdca8", None, 1.0, (0.5, 0.5), 0.0),
    "wh": ("paint-offwhite", "#e3e5e1", "acero", 0.8, (0.40, 0.62), 0.1),
    "sto": ("concrete-stone", "#9b968b", "concreto", 1.2, (0.78, 0.97), 0.0),
    "sk": ("skin", "#c9987a", None, 1.0, (0.6, 0.8), 0.0),
}
ORDEN_KINDS = list(KINDS)


# ------------------------------------------------------------------ texturas periódicas (numpy)
def _fbm(n, beta, rng, ax=1.0, ay=1.0):
    """Ruido periódico 1/f^beta; ax/ay alargan los rasgos (frecuencia efectiva)."""
    f = np.fft.fftfreq(n)
    fx, fy = np.meshgrid(f, f)
    r = np.sqrt((fx / ax) ** 2 + (fy / ay) ** 2)
    r[0, 0] = 1.0
    w = np.fft.fft2(rng.standard_normal((n, n)))
    a = np.real(np.fft.ifft2(w / r ** beta))
    a -= a.mean()
    return a / (a.std() + 1e-9)


def textura_arr(tipo, n=512, semilla=1):
    rng = np.random.default_rng(semilla)
    if tipo == "concreto":
        v = 0.82 + 0.040 * _fbm(n, 1.9, rng) + 0.022 * _fbm(n, 0.7, rng) + 0.012 * _fbm(n, 1.2, rng, 1.0, 0.4)
        poros = _fbm(n, 0.9, rng)
        v -= 0.16 * np.clip((-poros - 2.2) / 1.2, 0, 1)
        v += 0.015 * np.clip((poros - 2.6), 0, 1)
        rgb = np.stack([v * 1.0, v * 0.996, v * 0.985], -1)
    elif tipo == "acero":
        cep = _fbm(n, 0.5, rng, 0.04, 1.0)        # cepillado: líneas largas en u
        v = 0.80 + 0.035 * cep + 0.03 * _fbm(n, 1.6, rng) + 0.012 * _fbm(n, 0.5, rng)
        rayas = _fbm(n, 0.3, rng, 0.015, 1.0)
        v += 0.05 * np.clip(rayas - 2.2, 0, 2)
        v -= 0.05 * np.clip(-rayas - 2.4, 0, 2)
        rgb = np.stack([v * 0.99, v, v * 1.01], -1)
    elif tipo == "madera":
        yy = np.arange(n)[:, None] / n
        xx = np.arange(n)[None, :] / n
        warp = 0.35 * _fbm(n, 2.2, rng, 0.25, 1.0)
        anillos = 0.5 + 0.5 * np.sin(2 * np.pi * (yy * 11 + warp * 1.4 + 0.15 * _fbm(n, 2.4, rng)))
        fibra = _fbm(n, 0.4, rng, 0.02, 1.0)
        v = 0.86 - 0.11 * anillos ** 1.5 + 0.035 * fibra + 0.02 * _fbm(n, 1.5, rng)
        for _ in range(3):   # nudos
            cx, cy = rng.uniform(0, 1), rng.uniform(0, 1)
            dx = (xx - cx + 0.5) % 1 - 0.5
            dy = (yy - cy + 0.5) % 1 - 0.5
            d = np.sqrt((dx / 1.8) ** 2 + dy ** 2)
            v -= 0.16 * np.exp(-(d / 0.018) ** 2) + 0.05 * np.exp(-(d / 0.04) ** 2)
        rgb = np.stack([v * 1.02, v * 0.985, v * 0.94], -1)
    elif tipo == "nieve":
        v = 0.965 + 0.022 * _fbm(n, 2.0, rng) + 0.012 * _fbm(n, 0.8, rng) + 0.008 * _fbm(n, 1.3, rng, 0.3, 1.0)
        rgb = np.stack([v * 0.992, v * 0.998, v * 1.012], -1)
    else:
        raise ValueError(tipo)
    return np.clip(rgb, 0, 1)


_IMG = {}


def imagen_textura(tipo):
    """Imagen de Blender compartida por todos los módulos (una por tipo)."""
    if tipo in _IMG and _IMG[tipo].name in bpy.data.images:
        return _IMG[tipo]
    n = 512
    a = textura_arr(tipo, n, semilla=sum(map(ord, tipo)))
    img = bpy.data.images.new("TX-" + tipo, n, n, alpha=False)
    img.colorspace_settings.name = "sRGB"   # antes de los pixeles (si no, los borra)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = a
    img.pixels.foreach_set(px.ravel())
    img.pack()
    _IMG[tipo] = img
    return img


# ------------------------------------------------------------------ materiales de Blender (control y exportación)
USE_AO = True


def material(kind, paso=4, export=False):
    """paso 2: color plano; 3: textura compartida; 4+: rugosidad variable, metal, barniz, AO. export: color = textura (el AO va en COLOR_0)."""
    nombre, hexa, tex, tile, rug, met = KINDS[kind]
    mat = bpy.data.materials.new(f"M{paso}-{nombre}" if not export else nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    col = nt.nodes.new("ShaderNodeRGB")
    col.outputs[0].default_value = k.lin(hexa)
    base = col.outputs[0]
    if tex and (paso >= 3 or export):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = imagen_textura(tex)
        t.interpolation = "Linear"
        t.extension = "REPEAT"
        if export:
            nt.links.new(t.outputs[0], b.inputs["Base Color"])
            base = None
        else:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs[0].default_value = 1.0
            nt.links.new(col.outputs[0], mx.inputs[6])
            nt.links.new(t.outputs[0], mx.inputs[7])
            base = mx.outputs[2]
    if base is not None:
        if USE_AO and paso >= 4 and not export and kind not in ("lit",):
            ao = nt.nodes.new("ShaderNodeVertexColor")
            ao.layer_name = "Col"
            m2 = nt.nodes.new("ShaderNodeMix")
            m2.data_type = "RGBA"
            m2.blend_type = "MULTIPLY"
            m2.inputs[0].default_value = 1.0
            nt.links.new(base, m2.inputs[6])
            nt.links.new(ao.outputs[0], m2.inputs[7])
            base = m2.outputs[2]
        nt.links.new(base, b.inputs["Base Color"])
    if export:
        b.inputs["Roughness"].default_value = sum(rug) / 2
        b.inputs["Metallic"].default_value = met
        if kind == "gl":
            b.inputs["Alpha"].default_value = 0.35
    elif paso >= 4:
        # rugosidad variable: ruido que mueve entre los dos extremos del rango
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 9.0 * (1.0 / tile)
        nz.inputs["Detail"].default_value = 6.0
        mp = nt.nodes.new("ShaderNodeMapRange")
        mp.inputs["To Min"].default_value = rug[0]
        mp.inputs["To Max"].default_value = rug[1]
        nt.links.new(nz.outputs[0], mp.inputs[0])
        nt.links.new(mp.outputs[0], b.inputs["Roughness"])
        b.inputs["Metallic"].default_value = met
        if kind in ("gr", "yl", "ac"):
            b.inputs["Coat Weight"].default_value = 0.35
            b.inputs["Coat Roughness"].default_value = 0.15
        if kind == "gl":
            b.inputs["Alpha"].default_value = 0.35
            b.inputs["IOR"].default_value = 1.5
        if kind == "sn":
            b.inputs["Subsurface Weight"].default_value = 0.2
            b.inputs["Subsurface Radius"].default_value = (0.6, 0.8, 1.0)
        if kind == "lit":
            b.inputs["Emission Color"].default_value = k.lin(hexa)
            b.inputs["Emission Strength"].default_value = 4.0
    else:
        b.inputs["Roughness"].default_value = 0.8
    if kind == "lit" and (export or paso >= 3):
        b.inputs["Emission Color"].default_value = k.lin(hexa)
        b.inputs["Emission Strength"].default_value = 3.0 if not export else 1.0
    return mat


def aplicar_materiales(obs, paso=4, export=False):
    cache = {}
    for o in obs:
        kd = o["kind"]
        if kd not in cache:
            cache[kd] = material(kd, paso, export)
        o.data.materials.clear()
        o.data.materials.append(cache[kd])


# ------------------------------------------------------------------ grupo con UV por cajas, islas y primitivas nuevas
class GE(Grupo):
    """Geometría de un material (kind). Añade revoluciones de perfil cerrado, mallas libres y UV con baldosa por material."""

    def __init__(self, kind, det=True):
        super().__init__(kind, kind, det)
        self.n = 0

    def raw(self, bm, mat=None):
        self._add(bm, mat or Matrix.Identity(4))

    def aro(self, perfil, lados=96, c=(0, 0, 0), a0=0.0, a1=2 * math.pi, bis=0.0, rot=(0, 0, 0), seg=1):
        """Perfil CERRADO [(r, y), ...] girado alrededor de Y entre los ángulos a0..a1 (0 = +z, hacia +x). Si es parcial se cierra con tapas."""
        comp = abs((a1 - a0) - 2 * math.pi) < 1e-6
        nl = lados if comp else lados + 1
        bm = bmesh.new()
        anillos = []
        for i in range(nl):
            a = a0 + (a1 - a0) * i / lados
            s, co = math.sin(a), math.cos(a)
            anillos.append([bm.verts.new((r * s, y, r * co)) for (r, y) in perfil])
        n = len(perfil)
        for i in range(lados if comp else nl - 1):
            A, B = anillos[i], anillos[(i + 1) % nl]
            for j in range(n):
                bm.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
        if not comp:
            bm.faces.new(anillos[0][::-1])
            bm.faces.new(anillos[-1])
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bis > 0:
            self._bisel(bm, bis, seg, ang=50)
        self._add(bm, M(c, rot))

    def rejilla(self, nx, nz, f, c=(0, 0, 0), rot=(0, 0, 0), s=(1, 1, 1), cuerpo=0.0, faldon=0.0):
        """Superficie (x,z) en [-.5,.5]^2 con altura f(u,v) (u,v en 0..1). Si faldon>0 baja el borde (nieve que cuelga)."""
        bm = bmesh.new()
        g = [[bm.verts.new((u / nx - 0.5, f(u / nx, v / nz), v / nz - 0.5)) for v in range(nz + 1)] for u in range(nx + 1)]
        for u in range(nx):
            for v in range(nz):
                bm.faces.new((g[u][v], g[u][v + 1], g[u + 1][v + 1], g[u + 1][v]))
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if faldon > 0 or cuerpo > 0:
            borde = [e for e in bm.edges if e.is_boundary]
            r = bmesh.ops.extrude_edge_only(bm, edges=borde)
            nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
            for v in nv:
                v.co.y -= faldon
            bm.normal_update()
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._add(bm, M(c, rot, s))

    def caja(self, c, s, rot=(0, 0, 0), bis=0.008, seg=1):
        super().caja(c, s, rot, bis if self.detalle else 0.0, 1)

    def bola(self, c, r, s=(1, 1, 1), sub=2):
        self.esfera(c, r, s, sub)

    def tornillo(self, c, r=0.012, eje="y", alto=0.01):
        self.cil(c, r, alto, eje, 6, bis=0.0)

    # --- UV y objeto
    def _uv(self, bm):
        t = KINDS[self.nombre][3]
        uvl = bm.loops.layers.uv.new("UVMap")
        bm.faces.ensure_lookup_table()
        isla, nisla = {}, 0
        for f in bm.faces:
            if f.index in isla:
                continue
            isla[f.index] = nisla
            pila = [f]
            while pila:
                g = pila.pop()
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in isla:
                            isla[h.index] = nisla
                            pila.append(h)
            nisla += 1
        lo, hi, off = {}, {}, {}
        rnd = random.Random(sum(map(ord, self.nombre)) * 31 + nisla)
        for f in bm.faces:
            i = isla[f.index]
            for v in f.verts:
                co = v.co
                a = lo.setdefault(i, [1e9] * 3), hi.setdefault(i, [-1e9] * 3)
                for q in range(3):
                    a[0][q] = min(a[0][q], co[q])
                    a[1][q] = max(a[1][q], co[q])
            off.setdefault(i, (rnd.random() * 4, rnd.random() * 4))
        madera = self.nombre == "wd"
        for f in bm.faces:
            i = isla[f.index]
            n = f.normal
            ax = max(range(3), key=lambda q: abs(n[q]))
            pa, pb = {1: (0, 2), 0: (2, 1), 2: (0, 1)}[ax]
            swap = False
            if madera:
                ext = [hi[i][q] - lo[i][q] for q in range(3)]
                la = max(range(3), key=lambda q: ext[q])
                swap = la == pb
            for l in f.loops:
                co = l.vert.co
                a, b = (co[pb], co[pa]) if swap else (co[pa], co[pb])
                l[uvl].uv = ((a / t + off[i][0]), (b / t + off[i][1]))

    def objeto(self, nombre, ang=40, ruido=0.0, semilla=0):
        bm = self.bm
        bm.normal_update()
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
        self._uv(bm)
        bm.transform(ROT)
        me = bpy.data.meshes.new(nombre)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(nombre, me)
        k._enlazar(ob, "GEO")
        ob["kind"] = self.nombre
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
        if ruido:
            k.deformar(ob, grande=ruido, medio=ruido * 0.45, fino=ruido * 0.15, escala=0.7, semilla=semilla)
        return ob


def grupos(det=True):
    return {kd: GE(kd, det) for kd in KINDS}


def fin(gs, nombre, ruido=0.0):
    """Convierte los grupos con geometría en objetos `<nombre>__<kind>`."""
    out = []
    for kd, g in gs.items():
        if g.bm.verts:
            out.append(g.objeto(f"{nombre}__{kd}", ruido=ruido))
    return out


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


# ------------------------------------------------------------------ AO horneada en el color de vértice
def hornear_ao(obs, rayos=14, dist=1.3, semilla=1, suelo_y=None):
    """Oclusión ambiental por vértice con trazado de rayos contra todos los objetos del módulo (en su marco local de Blender)."""
    verts, polys, offs = [], [], []
    for o in obs:
        me = o.data
        me.calc_loop_triangles()
        b = len(verts)
        offs.append(b)
        verts += [o.matrix_world @ v.co for v in me.vertices]
        polys += [tuple(b + i for i in t.vertices) for t in me.loop_triangles]
    bvh = BVHTree.FromPolygons(verts, polys, epsilon=1e-6)
    rnd = random.Random(semilla)
    for o, b in zip(obs, offs):
        me = o.data
        me.calc_loop_triangles()
        nv = len(me.vertices)
        nrm = [Vector((0, 0, 0)) for _ in range(nv)]
        for p in me.polygons:
            for vi in p.vertices:
                nrm[vi] += p.normal * p.area
        vals = []
        for vi, v in enumerate(me.vertices):
            n = nrm[vi]
            if n.length < 1e-9:
                vals.append(1.0)
                continue
            n.normalize()
            t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
            bt = n.cross(t)
            p0 = o.matrix_world @ v.co + n * 0.004
            occ = 0.0
            for r in range(rayos):
                u1, u2 = (r + rnd.random()) / rayos, rnd.random()
                rr, ph = math.sqrt(u1), 2 * math.pi * u2
                d = t * (rr * math.cos(ph)) + bt * (rr * math.sin(ph)) + n * math.sqrt(max(0.0, 1 - u1))
                h = bvh.ray_cast(p0, d, dist)
                if h[0] is not None:
                    occ += 1.0 - 0.55 * (h[3] / dist)
            ao = 1.0 - 0.78 * (occ / rayos)
            if suelo_y is not None and p0.z < suelo_y:    # bajo la nieve/suelo: oscuro
                ao *= 0.6
            vals.append(max(0.18, ao) ** 0.9)
        if "Col" in me.color_attributes:
            me.color_attributes.remove(me.color_attributes["Col"])
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        data = np.zeros((nv, 4), np.float32)
        data[:, 0] = data[:, 1] = data[:, 2] = vals
        data[:, 3] = 1.0
        ca.data.foreach_set("color", data.ravel())
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = list(me.color_attributes.keys()).index("Col")
        if o["kind"] == "lit":      # las luces no se oscurecen
            data[:, :3] = 1.0
            ca.data.foreach_set("color", data.ravel())
    return obs


# ------------------------------------------------------------------ utilidades de módulos
def _ruido(x, z, s=1.0, o=0.0):
    return noise.fractal(Vector((x * s + o, z * s, 3.1)), 1.0, 2.0, 3)


def nieve_plano(g, c, w, d, th, rot=(0, 0, 0), res=0.12, faldon=0.05, sem=0, redond=0.35):
    """Capa de nieve sobre un plano w x d (en su marco local): almohadilla con borde caído y ruido."""
    nx, nz = max(6, int(w / res)), max(6, int(d / res))

    def f(u, v):
        e = min(u, 1 - u, v, 1 - v)
        borde = min(1.0, e / redond * (min(w, d) / 2 / max(w, d) * 2 + 0.3))
        borde = borde * borde * (3 - 2 * borde)
        return th * borde * (1 + 0.45 * _ruido(u * w, v * d, 0.9, sem * 7)) / w * w

    g.rejilla(nx, nz, lambda u, v: f(u, v) / 1.0, c, rot, (w, 1, d), faldon=faldon)


def nevar_grupo(src, dst, grosor=0.2, res=0.16, caida=0.55, cornisa=0.45, ruido=0.35, suav=3, sem=0, desde=0.55, copiar=True):
    """Nieve con k.nevar (kit de la skill) sobre la geometría de `src` (un GE de superficies que miran arriba): subdivide, apila nieve
    con ruido, y deja el borde con caída y cornisa (el borde sale y baja). El resultado se añade a `dst`; `src` pasa tal cual a su propio grupo."""
    bm = src.bm.copy()
    for _ in range(8):
        largas = [e for e in bm.edges if e.calc_length() > res]
        if not largas:
            break
        bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.transform(ROT)
    me = bpy.data.meshes.new("nv-ref")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("nv-ref", me)
    k._enlazar(ob, "GEO")
    sn = k.nevar(ob, grosor=grosor, desde=desde, ruido=ruido, suavizar=suav, semilla=sem)
    b2 = bmesh.new()
    b2.from_mesh(sn.data)
    b2.transform(ROT.inverted())
    b2.verts.ensure_lookup_table()
    cen = {}
    for v in b2.verts:
        if v.is_boundary and v.link_faces:
            c = Vector((0, 0, 0))
            for f in v.link_faces:
                c += f.calc_center_median()
            cen[v.index] = c / len(v.link_faces)
    for i, c in cen.items():
        v = b2.verts[i]
        d = Vector((v.co.x - c.x, 0, v.co.z - c.z))
        if d.length > 1e-6:
            d.normalize()
        v.co += d * (cornisa * grosor) + Vector((0, -caida * grosor, 0))
    b2.normal_update()
    dst.raw(b2)
    for o in (sn, ob):
        me2 = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me2)


def tablas(g, x0, x1, y, h, z, sentido=1, sem=0, sombra=0.012):
    """Una hilada de tabla traslapada (machihembrada) de x0 a x1 a la altura y, en el plano z."""
    r = random.Random(sem + int(y * 100))
    g.caja(((x0 + x1) / 2, y, z), (x1 - x0 - 0.004, h, 0.026), rot=(sentido * 3.5, 0, 0), bis=0.0, seg=1)


def pared_con_huecos(g, fn, w, h, y0, huecos, z, sentido, sem=0):
    """Hiladas de tabla de ancho w con los huecos [(x0,x1,ya,yb)] sin tabla."""
    n = int(h / 0.17)
    ph = h / n
    for i in range(n):
        y = y0 + ph * (i + 0.5)
        segs = [(-w / 2, w / 2)]
        for (a, b, ya, yb) in huecos:
            if y + ph / 2 > ya and y - ph / 2 < yb:
                nuevo = []
                for (s0, s1) in segs:
                    if b <= s0 or a >= s1:
                        nuevo.append((s0, s1))
                    else:
                        if a > s0:
                            nuevo.append((s0, a))
                        if b < s1:
                            nuevo.append((b, s1))
                segs = nuevo
        for (s0, s1) in segs:
            if s1 - s0 > 0.02:
                fn(g, s0, s1, y, ph * 1.12, z, sentido, sem + i)


# ------------------------------------------------------------------ RUEDA con carcasa y techo nevado
def rueda(R, det=True, nombre="rueda", lados=None):
    G = grupos(det)
    rb, st, gr, sn, cn = G["rb"], G["st"], G["gr"], G["sn"], G["cn"]
    L = lados or ((int(R * 22) + 22) if det else 24)
    prof = [(-0.12, -0.16), (0.03, -0.16), (0.055, -0.135), (0.055, -0.075), (-0.035, -0.05), (-0.035, 0.05), (0.055, 0.075), (0.055, 0.135), (0.03, 0.16), (-0.12, 0.16)]
    rb.aro([(R + r, y) for r, y in prof], lados=L, bis=0.006)          # forro de goma con canal para el cable
    for sy in (-1, 1):                                                     # bridas laterales con pernos
        st.aro([(R - 0.40, sy * 0.175 - 0.018), (R - 0.10, sy * 0.175 - 0.018), (R - 0.10, sy * 0.175 + 0.018), (R - 0.40, sy * 0.175 + 0.018)], lados=L, bis=0.006)
    gr.aro([(R - 0.52, -0.16), (R - 0.40, -0.16), (R - 0.40, 0.16), (R - 0.52, 0.16)], lados=L, bis=0.008)   # aro de la llanta
    nb = int(R * 10) if det else 0
    for sy in (-1, 1):
        for i in range(nb):
            a = 2 * math.pi * (i + 0.5) / nb
            st.tornillo(((R - 0.25) * math.sin(a), sy * 0.2, (R - 0.25) * math.cos(a)), 0.018, "y", 0.016)
    # radios: 12 vigas de caja + aro intermedio + cartelas
    gr.aro([(R * 0.5 + 0.05 * math.cos(t), 0.05 * math.sin(t) - 0.03) for t in [i * math.pi / 5 for i in range(10)]], lados=L // 2, bis=0.0)
    for i in range(12):
        a = i * math.pi / 6
        rm = (0.5 + R - 0.5) / 2
        c = (rm * math.sin(a), -0.02, rm * math.cos(a))
        gr.caja(c, (R - 1.0, 0.14, 0.07), rot=(0, math.degrees(a) - 90, 0), bis=0.012)
        if det:
            for rr in (0.62, R - 0.62):
                st.caja((rr * math.sin(a), -0.02, rr * math.cos(a)), (0.22, 0.18, 0.1), rot=(0, math.degrees(a) - 90, 0), bis=0.01)
    # cubo
    gr.cil((0, 0, 0), 0.42, 0.5, "y", 28, bis=0.02)
    st.cil((0, 0.27, 0), 0.30, 0.05, "y", 28, bis=0.008)
    st.cil((0, -0.27, 0), 0.52, 0.05, "y", 32, bis=0.008)
    if det:
        for i in range(10):
            a = i * 2 * math.pi / 10
            st.tornillo((0.22 * math.sin(a), 0.31, 0.22 * math.cos(a)), 0.016, "y", 0.02)
            st.tornillo((0.44 * math.sin(a), -0.30, 0.44 * math.cos(a)), 0.018, "y", 0.02)
    st.cil((0, 0.33, 0), 0.07, 0.06, "y", 6, bis=0.004)
    # carcasa trasera (chapa) con costillas, techo y nieve
    a0, a1 = math.pi * 0.5 - 0.10, math.pi * 1.5 + 0.10
    gr.aro([(R + 0.42, -0.24), (R + 0.47, -0.24), (R + 0.47, 0.56), (R + 0.0, 0.56), (R + 0.0, 0.5), (R + 0.42, 0.5)], lados=int(L * 0.55) + 2, a0=a0, a1=a1, bis=0.006)
    nrb = 13
    for i in range(nrb):
        a = a0 + (a1 - a0) * (i + 0.5) / nrb
        st.caja(((R + 0.485) * math.sin(a), 0.16, (R + 0.485) * math.cos(a)), (0.05, 0.62, 0.12), rot=(0, math.degrees(a), 0), bis=0.008)
        if det:
            for yy in (-0.12, 0.38):
                st.tornillo(((R + 0.515) * math.sin(a), yy, (R + 0.515) * math.cos(a)), 0.014, "z", 0.012)
    # techo: plato de chapa con borde, sobre vigas a modo de cabios
    rp = [(0.5, 0.52), (R + 0.52, 0.52), (R + 0.52, 0.60), (0.5, 0.60)]
    rf = GE("gr")                      # plato del techo: sobre él cae la nieve con k.nevar
    rf.aro(rp, lados=int(L * 0.55) + 2, a0=a0, a1=a1, bis=0.008)
    for i in range(7):
        a = a0 + (a1 - a0) * i / 6
        gr.caja(((R / 2 + 0.3) * math.sin(a), 0.47, (R / 2 + 0.3) * math.cos(a)), (R - 0.1, 0.1, 0.07), rot=(0, math.degrees(a) - 90, 0), bis=0.01)
    nevar_grupo(rf, sn, grosor=0.2, res=0.26 if det else 0.8, sem=int(R * 10), caida=0.5, cornisa=0.4, ruido=0.5)
    gr.raw(rf.bm)
    if det:      # carámbanos bajo el borde del techo
        for i in range(22):
            a = a0 + (a1 - a0) * (i + 0.3) / 22
            rr = R + 0.50
            ln = 0.1 + 0.26 * abs(_ruido(i, 3, 1.7))
            sn.cil((rr * math.sin(a), 0.6 - ln / 2 - 0.02, rr * math.cos(a)), 0.02, ln, "y", 5, r2=0.002, bis=0.0)
    cn.cil((0, -0.45, 0), 0.30, 0.3, "y", 24, bis=0.02) if det else None
    return fin(G, nombre)


# ------------------------------------------------------------------ COLUMNA (altura de referencia 3 m hasta la brida)
def columna(det=True, nombre="col"):
    G = grupos(det)
    cn, st, gr = G["cn"], G["st"], G["gr"]
    cn.caja((0, -0.5, 0), (1.5, 1.5, 1.5), bis=0.05, seg=2)
    cn.caja((0, 0.12, 0), (1.3, 0.26, 1.3), bis=0.04, seg=2)
    cn.cil((0, 1.5, 0), 0.47, 2.6, "y", 36 if det else 20, r2=0.34, bis=0.01)
    for y in (0.9, 1.7, 2.5):          # juntas de encofrado
        rr = 0.47 - (y - 0.2) / 2.6 * 0.13
        cn.cil((0, y, 0), rr + 0.012, 0.035, "y", 36 if det else 20, bis=0.004)
    cn.cil((0, 2.88, 0), 0.40, 0.12, "y", 32, bis=0.012)
    st.cil((0, 2.97, 0), 0.56, 0.12, "y", 32, bis=0.012)
    if det:
        for i in range(16):
            a = i * math.pi / 8
            st.tornillo((0.47 * math.sin(a), 3.045, 0.47 * math.cos(a)), 0.02, "y", 0.03)
        for sx in (-1, 1):
            for sz in (-1, 1):
                st.cil((sx * 0.55, 0.32, sz * 0.55), 0.03, 0.12, "y", 8, bis=0.0)
                st.cil((sx * 0.55, 0.28, sz * 0.55), 0.045, 0.03, "y", 6, bis=0.0)
    gr.caja((0.0, 1.0, 0.485), (0.18, 0.3, 0.03), bis=0.006)
    return fin(G, nombre)


# ------------------------------------------------------------------ ANDÉN de hormigón
def anden(w2, z0, z1, det=True, nombre="anden"):
    G = grupos(det)
    cn, st, yl, gr = G["cn"], G["st"], G["yl"], G["gr"]
    L = z1 - z0
    zc = (z0 + z1) / 2
    cn.caja((0, -1.5, zc), (2 * w2 - 0.05, 2.9, L - 0.05), bis=0.05)
    npz = max(3, round(L / 3.2))
    npx = 2
    pz, px = L / npz, 2 * w2 / npx
    for i in range(npz):
        for j in range(npx):
            cn.caja((-w2 + px * (j + 0.5), 0.0, z0 + pz * (i + 0.5)), (px - 0.016, 0.16, pz - 0.016), bis=0.012, seg=2)    # losas con juntas
    cn.caja((0, -0.1, z0 - 0.7), (2 * w2, 0.4, 1.8), rot=(-7, 0, 0), bis=0.03)       # rampa de entrada
    yl.caja((0, 0.088, 2.0), (2 * w2 - 0.5, 0.012, 0.2), bis=0.003)
    for s in (-1, 1):
        yl.caja((s * (w2 - 0.3), 0.088, zc), (0.12, 0.012, L - 1.5), bis=0.003)
        st.caja((s * (w2 - 0.02), 0.04, zc), (0.06, 0.12, L - 0.1), bis=0.01)           # ángulo de borde
    # rayas de zona de espera (cebra amarilla/grafito)
    n = 9
    for i in range(n):
        for s in (-1, 1):
            q = yl if i % 2 == 0 else gr
            q.caja((s * (w2 - 0.9), 0.087, 2.9 + i * 0.22), (0.9, 0.01, 0.1), bis=0.002)
    # rejillas de desagüe
    for z in (z0 + 4.0, z1 - 2.0):
        for s in (-1, 1):
            st.caja((s * (w2 - 1.0), 0.082, z), (0.5, 0.012, 0.3), bis=0.003)
            if det:
                for q in range(7):
                    gr.caja((s * (w2 - 1.0), 0.09, z - 0.12 + q * 0.04), (0.46, 0.006, 0.016), bis=0.0)
    return fin(G, nombre)


# ------------------------------------------------------------------ BARANDA, POSTE DE LUZ, PÓRTICO
def baranda(solo_poste=False, det=True, nombre="baranda"):
    G = grupos(det)
    st, gr, yl = G["st"], G["gr"], G["yl"]
    gr.cil((0, 0.62, 0), 0.028, 1.1, "y", 14, bis=0.003)
    gr.esfera((0, 1.18, 0), 0.034, sub=2)
    st.caja((0, 0.092, 0), (0.15, 0.014, 0.15), bis=0.004)
    if det:
        for sx in (-1, 1):
            for sz in (-1, 1):
                st.tornillo((sx * 0.052, 0.103, sz * 0.052), 0.01, "y", 0.012)
    for y in (1.12, 0.66):
        st.cil((0, y, 0), 0.036, 0.05, "y", 12, bis=0.003)
    if not solo_poste:
        gr.cil((0, 1.12, 1.25), 0.023, 2.5, "z", 12, bis=0.0)
        gr.cil((0, 0.66, 1.25), 0.018, 2.5, "z", 10, bis=0.0)
        yl.caja((0.0, 0.17, 1.25), (0.012, 0.1, 2.46), bis=0.003)
    return fin(G, nombre)


def poste_luz(det=True, nombre="poste"):
    G = grupos(det)
    st, gr, lit, sn = G["st"], G["gr"], G["lit"], G["sn"]
    st.caja((0, 0.095, 0), (0.34, 0.02, 0.34), bis=0.006)
    gr.cil((0, 1.75, 0), 0.085, 3.3, "y", 16, r2=0.05, bis=0.004)
    gr.cil((0, 0.3, 0), 0.12, 0.4, "y", 16, r2=0.09, bis=0.004)
    if det:
        for sx in (-1, 1):
            for sz in (-1, 1):
                st.tornillo((sx * 0.13, 0.115, sz * 0.13), 0.016, "y", 0.03)
    st.caja((0, 0.85, 0.062), (0.12, 0.3, 0.02), bis=0.004)
    gr.ruta([(0, 3.3, 0), (0, 3.5, 0), (-0.14, 3.55, 0), (-0.3, 3.5, 0)], 0.03, 10, curva=0.1)
    gr.caja((-0.42, 3.45, 0), (0.56, 0.09, 0.3), bis=0.03, seg=2)
    lit.caja((-0.42, 3.395, 0), (0.46, 0.012, 0.24), bis=0.0)
    for i in range(5):
        st.caja((-0.42 + (i - 2) * 0.09, 3.51, 0), (0.025, 0.03, 0.26), bis=0.004)
    lc = GE("gr")
    lc.caja((-0.42, 3.505, 0), (0.58, 0.02, 0.32), bis=0.006)
    nevar_grupo(lc, sn, grosor=0.09, res=0.12, sem=1)
    gr.raw(lc.bm)
    return fin(G, nombre)


def portico(Wd, det=True, nombre="portico"):
    G = grupos(det)
    st, gr, sn, yl = G["st"], G["gr"], G["sn"], G["yl"]
    W = Wd / 2
    for s in (-1, 1):
        gr.cil((s * W, 1.85, 0), 0.11, 3.7, "y", 20, r2=0.08, bis=0.004)
        st.caja((s * W, 0.02, 0), (0.34, 0.04, 0.34), bis=0.006)
        for q in (-1, 1):
            for r in (-1, 1):
                st.tornillo((s * W + q * 0.12, 0.05, r * 0.12), 0.018, "y", 0.03)
        gr.caja((s * W, 3.74, 0), (0.28, 0.06, 0.28), bis=0.01)
    ln = Wd + 0.1
    for y in (3.88, 3.58):
        gr.cil((0, y, 0), 0.032, ln, "x", 10, bis=0.0)
    nd = int(ln / 0.4)
    for i in range(nd):
        x = -ln / 2 + (i + 0.5) * ln / nd
        sgn = 1 if i % 2 == 0 else -1
        st.caja((x, 3.73, 0), (0.46, 0.022, 0.022), rot=(0, 0, sgn * 40), bis=0.0)
    mk = 0.045
    x1 = Wd / 2 - 0.12
    for y in (2.5, 3.5):
        st.caja((0, y, 0.0), (2 * x1, mk, mk), bis=0.008)
    for s in (-1, 1):
        st.caja((s * x1, 3.0, 0.0), (mk, 1.0, mk), bis=0.008)
    pc = GE("gr")
    pc.caja((0, 3.935, 0), (ln, 0.05, 0.42), bis=0.01)           # pletina sobre la viga: apoyo de la nieve
    nevar_grupo(pc, sn, grosor=0.11, res=0.12 if det else 0.4, sem=2)
    gr.raw(pc.bm)
    if det:
        for i in range(14):
            x = -ln / 2 + 0.2 + i * (ln - 0.4) / 13
            l2 = 0.08 + 0.2 * abs(_ruido(i, 1, 2.1))
            sn.cil((x, 3.9 - l2 / 2, 0.22), 0.018, l2, "y", 5, r2=0.002, bis=0.0)
    return fin(G, nombre)


# ------------------------------------------------------------------ CASETA del operador
def caseta(det=True, nombre="caseta", w=2.6, d=2.4, h=2.4):
    G = grupos(det)
    cn, st, gr, wd, gl, sn, lit, ac, sk, yl = (G[q] for q in ("cn", "st", "gr", "wd", "gl", "sn", "lit", "ac", "sk", "yl"))
    y0 = 0.25
    cn.caja((0, y0 - 1.3, 0), (w + 0.3, 2.6, d + 0.3), bis=0.04, seg=2)
    cn.caja((0.78, 0.09, d / 2 + 0.3), (1.1, 0.18, 0.5), bis=0.02)               # escalón
    # núcleo y esquineros
    wd.caja((0, y0 + h / 2, 0), (w - 0.06, h, d - 0.06), bis=0.01)
    for sx in (-1, 1):
        for sz in (-1, 1):
            wd.caja((sx * (w / 2 + 0.01), y0 + h / 2, sz * (d / 2 + 0.01)), (0.09, h, 0.09), bis=0.012, seg=2)
    hv = 0.0
    puerta = (0.33, 1.23, y0, y0 + 1.95)
    ventana = (-1.28, 0.1, 1.05, 2.0)
    pared_con_huecos(wd, tablas, w - 0.08, h, y0, [puerta, (ventana[0], ventana[1], ventana[2], ventana[3])], d / 2 + 0.02, 1, 0)
    pared_con_huecos(wd, tablas, w - 0.08, h, y0, [], -d / 2 - 0.02, -1, 3)
    for s in (-1, 1):   # laterales: giramos las hiladas con una ventana
        sub = GE("wd")
        pared_con_huecos(sub, tablas, d - 0.08, h, y0, [(-0.5, 0.5, 1.05, 2.0)], d / 2 * 0 + 0.0, s, 5)
        bm = sub.bm
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(s * math.pi / 2, 3, "Y"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(s * (w / 2 + 0.02), 0, 0))
        wd.raw(bm)
    # puerta con marco, panel, ventanilla y herraje
    wd.caja((0.78, y0 + 0.98, d / 2 + 0.03), (0.88, 1.94, 0.05), bis=0.012)
    for yy in (0.55, 1.4):
        wd.caja((0.78, y0 + yy, d / 2 + 0.065), (0.7, 0.5 if yy < 1 else 0.7, 0.02), bis=0.006)
    gr.caja((0.78, y0 + 1.97, d / 2 + 0.02), (1.0, 0.07, 0.06), bis=0.012)
    for sx in (0.3, 1.26):
        gr.caja((sx, y0 + 0.98, d / 2 + 0.02), (0.07, 1.94, 0.06), bis=0.012)
    st.cil((1.02, y0 + 0.95, d / 2 + 0.1), 0.02, 0.07, "z", 12, bis=0.003)
    st.caja((1.02, y0 + 0.95, d / 2 + 0.07), (0.05, 0.16, 0.014), bis=0.004)
    yl.caja((0.78, y0 + 0.1, d / 2 + 0.07), (0.8, 0.18, 0.012), bis=0.003)
    # ventana de despacho con marco, vidrio, travesaño, alféizar y luz cálida
    cx, cy, ww, hh = (ventana[0] + ventana[1]) / 2, (ventana[2] + ventana[3]) / 2, ventana[1] - ventana[0], ventana[3] - ventana[2]
    zf = d / 2 + 0.04
    for sx in (-1, 1):
        gr.caja((cx + sx * (ww / 2 + 0.04), cy, zf), (0.09, hh + 0.2, 0.08), bis=0.015)
    for sy in (-1, 1):
        gr.caja((cx, cy + sy * (hh / 2 + 0.05), zf), (ww + 0.2, 0.1, 0.08), bis=0.015)
    gr.caja((cx, cy, zf - 0.005), (0.04, hh, 0.05), bis=0.008)
    gl.caja((cx, cy, zf - 0.015), (ww, hh, 0.012), bis=0.0)
    wd.caja((cx, cy - hh / 2 - 0.13, zf + 0.06), (ww + 0.36, 0.05, 0.2), bis=0.015)
    lit.caja((cx, cy, d / 2 - 0.12), (ww - 0.02, hh - 0.02, 0.01), bis=0.0)
    gr.caja((cx, cy - 0.3, d / 2 - 0.35), (ww - 0.1, 0.05, 0.4), bis=0.01)             # mesa
    gr.caja((cx + 0.1, cy - 0.1, d / 2 - 0.4), (0.4, 0.28, 0.04), bis=0.01)             # monitor
    ac.caja((cx - 0.38, cy - 0.12, d / 2 - 0.55), (0.34, 0.42, 0.22), bis=0.07, seg=2)    # operador
    sk.esfera((cx - 0.38, cy + 0.2, d / 2 - 0.55), 0.09, (1, 1.1, 1), sub=2)
    gr.esfera((cx - 0.38, cy + 0.26, d / 2 - 0.55), 0.1, (1.05, 0.7, 1.05), sub=2)
    # ventana lateral (cada lado)
    for s in (-1, 1):
        xs = s * (w / 2 + 0.05)
        gl.caja((xs, 1.5 + y0, 0), (0.012, 0.9, 1.0), bis=0.0)
        lit.caja((xs - s * 0.08, 1.5 + y0, 0), (0.01, 0.88, 0.98), bis=0.0)
        for sz in (-1, 1):
            gr.caja((xs, 1.5 + y0, sz * 0.54), (0.08, 1.0, 0.09), bis=0.015)
        for sy in (-1, 1):
            gr.caja((xs, 1.5 + y0 + sy * 0.47, 0), (0.08, 0.09, 1.1), bis=0.015)
    # lámpara de pared sobre la puerta
    gr.caja((0.78, y0 + 2.25, d / 2 + 0.12), (0.34, 0.12, 0.18), bis=0.03)
    lit.caja((0.78, y0 + 2.185, d / 2 + 0.12), (0.28, 0.01, 0.13), bis=0.0)
    # techo a dos aguas: chapa con costuras, cumbrera, frontones, nieve, canalón y chimenea
    a = 0.40
    sl = (w / 2) / math.cos(a) + 0.42
    yr = y0 + h
    tc = GE("gr")                      # chapa del techo: sobre ella cae la nieve con k.nevar
    for s in (-1, 1):
        cxr, cyr = s * (w / 4 + 0.07), yr + (w / 4) * math.tan(a) + 0.07
        tc.caja((cxr, cyr, 0), (sl, 0.07, d + 0.7), rot=(0, 0, -s * math.degrees(a)), bis=0.012)
        if det:
            for i in range(16):
                z = -d / 2 - 0.3 + i * (d + 0.6) / 15
                dx, dy = math.cos(a) * 0, 0
                st.caja((cxr + s * 0.0, cyr + 0.05, z), (sl - 0.04, 0.025, 0.028), rot=(0, 0, -s * math.degrees(a)), bis=0.004)
    nevar_grupo(tc, sn, grosor=0.2, res=0.14 if det else 0.45, sem=4)
    gr.raw(tc.bm)
    wd.caja((0, yr + (w / 2) * math.tan(a) + 0.14, 0), (0.1, 0.1, d + 0.74), bis=0.015)
    for s in (-1, 1):                        # frontón de tablas
        for q in (1, 2, 3):
            wb = w * (1 - q * 0.24)
            tablas(wd, -wb / 2, wb / 2, yr + 0.07 + q * 0.22, 0.2, s * (d / 2 + 0.08), s, q)
        gr.caja((0, yr + 0.02, s * (d / 2 + 0.04)), (w + 0.06, 0.1, 0.05), bis=0.01)
    st.cil((-w * 0.3, yr + 0.7, -d * 0.25), 0.1, 1.3, "y", 14, bis=0.004)
    st.cil((-w * 0.3, yr + 1.38, -d * 0.25), 0.16, 0.05, "y", 14, bis=0.004)
    sn.esfera((-w * 0.3, yr + 1.43, -d * 0.25), 0.15, (1, 0.35, 1), sub=2)
    if det:
        for i in range(16):
            x = -w / 2 - 0.2 + i * (w + 0.4) / 15
            ln = 0.1 + 0.3 * abs(_ruido(i, 5, 1.9))
            sn.cil((x, yr - 0.05 - ln / 2, d / 2 + 0.36), 0.02, ln, "y", 5, r2=0.002, bis=0.0)
        # leña apilada junto a la pared trasera
        for r in range(3):
            for c in range(5 - r):
                wd.cil((w / 2 + 0.28, 0.15 + r * 0.17, -d / 2 + 0.3 + c * 0.17 + r * 0.085), 0.075, 0.5, "x", 10, bis=0.0)
    return fin(G, nombre)


def monton(variante=0, nombre="monton"):
    G = grupos()
    sn = G["sn"]
    r = random.Random(variante * 17 + 3)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        n = noise.fractal(v.co * 1.7 + Vector((variante * 5, 0, 0)), 1.0, 2.0, 3)
        v.co.x *= 1.0 + 0.2 * n
        v.co.z *= 1.0 + 0.2 * n
        v.co.y = max(v.co.y, -0.15) * (0.9 + 0.2 * n)
    nu = GE("cn")                       # núcleo (no se exporta): k.nevar apila la nieve encima
    nu.raw(bm, M((0, 0, 0), (0, variante * 40, 0), (1.0, 0.45, 1.5 - 0.3 * variante)))
    nevar_grupo(nu, sn, grosor=0.34, res=0.26, ruido=0.55, caida=0.2, cornisa=0.1, desde=0.15, suav=4, sem=variante + 2)
    return fin(G, nombre)
