"""Biblioteca de modelado del esquiador v2 (se usa desde esquiador_v2.py).

Construye con bmesh / kit8: barridos de sección variable, parches que se adaptan a una superficie,
cintas (costuras, correas, cremalleras), arrugas de tela y utilidades de pesos y exportación.
Unidades en metros; el personaje mira hacia +Y, Z arriba (igual que el esqueleto del juego).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

KIT = os.environ.get("KIT8") or os.path.expanduser("~/.claude/skills/diseno-3d-8-pasos/scripts")
if KIT not in sys.path:
    sys.path.insert(0, KIT)
import kit8 as k  # noqa: E402

def V(*a):
    if not a:
        return Vector((0.0, 0.0, 0.0))
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else (1.0 if x >= b else 0.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ objetos

def nuevo(nombre, verts, caras, col="GEO", suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.update()
    if suave:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return k._enlazar(bpy.data.objects.new(nombre, me), col)


def desde_bm(nombre, bm, col="GEO", suave=True):
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    if suave:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return k._enlazar(bpy.data.objects.new(nombre, me), col)


def bm_de(ob):
    bm = bmesh.new()
    me = ob.data.copy()
    me.transform(ob.matrix_world)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return bm


def unir_simple(nombre, objetos, col="GEO", borrar=True):
    """Junta mallas en una sin fundirlas (conserva atributos y materiales por índice)."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    for o in objetos:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    ob = desde_bm(nombre, bm, col, suave=False)
    if borrar:
        for o in objetos:
            bpy.data.objects.remove(o, do_unlink=True)
    return ob


def suavizar_normales(ob, auto=None):
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.update()


def n_tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


# ------------------------------------------------------------------ barrido

def _lista(x, n):
    return list(x) if isinstance(x, (list, tuple)) else [x] * n


def barrido(nombre, puntos, rx, ry=None, expo=2.0, lados=40, seg=48, hint=(1, 0, 0),
            tapas=(True, True), cap=0.9, col="GEO", extra=None, expo_lista=None):
    """Tubo de sección superelíptica variable a lo largo de un recorrido Catmull-Rom.

    rx es el semiancho en la dirección `hint` (lado); ry el semigrosor en la otra.
    extra(t, ang, rx, ry) -> (fx, fy, dx, dy) multiplica los radios y desplaza la sección.
    """
    pts = [V(p) for p in puntos]
    n = len(pts)
    rxs = _lista(rx, n)
    rys = _lista(ry if ry is not None else rx, n)
    exps = _lista(expo_lista if expo_lista is not None else expo, n)
    ctr, tan = [], []
    for i in range(seg + 1):
        t = i / seg
        ctr.append(k._catmull(pts, t))
    for i in range(seg + 1):
        a, b = ctr[max(i - 1, 0)], ctr[min(i + 1, seg)]
        tan.append((b - a).normalized())
    side = V(hint)
    side = (side - tan[0] * side.dot(tan[0])).normalized()
    frames = []
    for i in range(seg + 1):
        side = (side - tan[i] * side.dot(tan[i]))
        if side.length < 1e-6:
            side = tan[i].orthogonal()
        side = side.normalized()
        frames.append((side, tan[i].cross(side)))
    anillos = []   # (centro, lado, bin, rx, ry, e, t)
    for i in range(seg + 1):
        t = i / seg
        kx = k._catmull(rxs, t) if n > 1 else rxs[0]
        ky = k._catmull(rys, t) if n > 1 else rys[0]
        ke = k._catmull(exps, t) if n > 1 else exps[0]
        anillos.append((ctr[i], frames[i][0], frames[i][1], max(kx, 1e-4), max(ky, 1e-4), max(ke, 1.2), t))
    verts, caras = [], []

    def anillo(c, sd, bn, ax, ay, e, t, fac=1.0, off=0.0, tg=None):
        fila = []
        for s in range(lados):
            a = 2 * math.pi * s / lados
            ca, sa = math.cos(a), math.sin(a)
            ex, ey = 1.0, 1.0
            dx = dy = 0.0
            if extra:
                ex, ey, dx, dy = extra(t, a, ax, ay)
            u = math.copysign(abs(ca) ** (2 / e), ca) * ax * ex * fac + dx
            w = math.copysign(abs(sa) ** (2 / e), sa) * ay * ey * fac + dy
            p = c + sd * u + bn * w
            if tg is not None:
                p = p + tg * off
            fila.append(len(verts))
            verts.append(p)
        return fila

    filas = []
    ncap = 6
    if tapas[0]:
        c0 = anillos[0]
        ln = (c0[3] + c0[4]) * 0.5 * cap
        cap_rows = []
        for j in range(ncap, 0, -1):
            ph = (j / ncap) * math.pi / 2
            cap_rows.append(anillo(*c0, fac=max(math.cos(ph), 0.04), off=-math.sin(ph) * ln, tg=tan[0]))
        filas += cap_rows
    for a in anillos:
        filas.append(anillo(*a))
    if tapas[1]:
        c1 = anillos[-1]
        ln = (c1[3] + c1[4]) * 0.5 * cap
        for j in range(1, ncap + 1):
            ph = (j / ncap) * math.pi / 2
            filas.append(anillo(*c1, fac=max(math.cos(ph), 0.04), off=math.sin(ph) * ln, tg=tan[-1]))
    for r in range(len(filas) - 1):
        for s in range(lados):
            a, b = filas[r][s], filas[r][(s + 1) % lados]
            caras.append((a, b, filas[r + 1][(s + 1) % lados], filas[r + 1][s]))
    # cierre de los extremos: abanico al centro
    for fila, flip in ((filas[0], True), (filas[-1], False)):
        c = sum((verts[i] for i in fila), V()) / len(fila)
        ci = len(verts)
        verts.append(c)
        for s in range(lados):
            a, b = fila[s], fila[(s + 1) % lados]
            caras.append((ci, b, a) if flip else (ci, a, b))
    ob = nuevo(nombre, verts, caras, col)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def elipsoide(nombre, centro, radios, giro=(0, 0, 0), sub=4, col="GEO"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    m = Matrix.Translation(centro) @ Matrix.Rotation(giro[2], 4, "Z") @ Matrix.Rotation(giro[1], 4, "Y") \
        @ Matrix.Rotation(giro[0], 4, "X") @ Matrix.Diagonal(V((radios[0], radios[1], radios[2], 1)))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return desde_bm(nombre, bm, col)


def caja_biselada(nombre, centro, tam, bisel=0.002, seg=2, giro=(0, 0, 0), col="GEO", suave=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal(V((tam[0], tam[1], tam[2], 1))), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bisel, segments=seg, affect="EDGES", profile=0.7)
    m = Matrix.Translation(centro) @ Matrix.Rotation(giro[2], 4, "Z") @ Matrix.Rotation(giro[1], 4, "Y") \
        @ Matrix.Rotation(giro[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return desde_bm(nombre, bm, col, suave)


def cilindro_biselado(nombre, p0, p1, r0, r1=None, lados=24, bisel=0.001, tapas=True, col="GEO"):
    p0, p1 = V(p0), V(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tapas, segments=lados, radius1=r0, radius2=r1 if r1 is not None else r0,
                          depth=d.length)
    if bisel > 0 and tapas:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_boundary and len({f.normal.z > 0.9 or f.normal.z < -0.9 for f in e.link_faces}) == 2],
                        offset=bisel, segments=2, affect="EDGES", profile=0.7)
    q = d.to_track_quat("Z", "Y")
    m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return desde_bm(nombre, bm, col)


def anillo_toro(nombre, centro, eje, radio, grosor, seg=48, lados=12, achatar=1.0, col="GEO"):
    eje = V(eje).normalized()
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(lados):
            b = 2 * math.pi * j / lados
            r = radio + grosor * math.cos(b)
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), grosor * achatar * math.sin(b))))
        vs.append(row)
    for i in range(seg):
        for j in range(lados):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % lados], vs[i][(j + 1) % lados]))
    q = eje.to_track_quat("Z", "Y")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centro) @ q.to_matrix().to_4x4(), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return desde_bm(nombre, bm, col)


# ------------------------------------------------------------------ fusión y remallado

def fundir(nombre, objetos, voxel=0.007, suavizar=6, factor=0.5, col="GEO"):
    return k.unir(nombre, objetos, voxel=voxel, suavizar=suavizar, coleccion=col)


def remallar(ob, voxel):
    r = ob.modifiers.new("Remesh", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    final = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = final
    final.polygons.foreach_set("use_smooth", [True] * len(final.polygons))
    return ob


def suavizar_malla(ob, iter=6, factor=0.5):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _ in range(iter):
        nuevos = []
        for v in bm.verts:
            if not v.link_edges:
                nuevos.append(v.co.copy())
                continue
            m = sum((e.other_vert(v).co for e in v.link_edges), V()) / len(v.link_edges)
            nuevos.append(v.co.lerp(m, factor))
        for v, c in zip(bm.verts, nuevos):
            v.co = c
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


# ------------------------------------------------------------------ desplazamientos (tela, arrugas)

def desplazar(ob, fn, normales_suaves=True):
    """co' = co + normal * fn(co, normal, índice). Las normales se calculan antes de mover."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    nuevos = []
    for i, v in enumerate(bm.verts):
        h = fn(v.co, v.normal, i)
        nuevos.append(v.co + v.normal * h)
    for v, c in zip(bm.verts, nuevos):
        v.co = c
    bm.to_mesh(me)
    bm.free()
    me.update()


def ruido(p, escala, semilla=0.0, oct=3):
    q = Vector((p.x * escala + semilla * 17.3, p.y * escala + semilla * 5.1, p.z * escala + semilla * 9.7))
    return noise.fractal(q, 0.9, 2.0, oct)


def dist_segmento(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length, t, a + ab * t


class Superficie:
    """BVH de una malla (en mundo) para proyectar parches, cintas y puntos."""

    def __init__(self, ob):
        bpy.context.view_layer.update()
        me = ob.data
        vs = [ob.matrix_world @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        tris = [tuple(t.vertices) for t in me.loop_triangles]
        self.bvh = BVHTree.FromPolygons(vs, tris)

    def cercano(self, p):
        loc, n, idx, d = self.bvh.find_nearest(V(p))
        return loc, n

    def rayo(self, origen, direccion, dmax=1.0):
        loc, n, idx, d = self.bvh.ray_cast(V(origen), V(direccion).normalized(), dmax)
        return loc, n


# ------------------------------------------------------------------ parches sobre una superficie

def parche(sup, centro, dir_normal, arriba, ancho, alto, grosor=0.004, borde=0.004, expo=3.5,
           offset=-0.0004, n=26, nombre="parche", col="GEO", borde_alto=0.0, lomo=1.0, hundir=0.0006,
           deforma=None):
    """Plaquita con relieve que sigue la superficie (bolsillo, solapa, parche, panel).

    Se proyecta una rejilla de superelipse sobre la superficie en dirección -dir_normal;
    el grosor sube con un perfil redondeado desde el borde (radio `borde`).
    """
    dn = V(dir_normal).normalized()
    up = (V(arriba) - dn * V(arriba).dot(dn)).normalized()
    lado = up.cross(dn).normalized()
    c = V(centro)
    bm = bmesh.new()
    filas = []
    for i in range(n + 1):
        fila = []
        r = i / n
        for j in range(n * 2):
            a = 2 * math.pi * j / (n * 2)
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** (2 / expo), ca) * r
            w = math.copysign(abs(sa) ** (2 / expo), sa) * r
            fila.append((u, w, r))
        filas.append(fila)
    capas = []
    for fila in filas:
        capa = []
        for (u, w, r) in fila:
            pu, pw = u * ancho * 0.5, w * alto * 0.5
            o = c + lado * pu + up * pw + dn * 0.15
            loc, nrm = sup.rayo(o, -dn, 0.5)
            if loc is None:
                loc, nrm = sup.cercano(c + lado * pu + up * pw)
                if loc is None:
                    return None
            d = (1.0 - r) * min(ancho, alto) * 0.5   # distancia al borde en metros
            f = 0.0 if borde <= 0 else math.sqrt(max(0.0, 1 - (1 - min(d / borde, 1.0)) ** 2))
            if borde_alto > 0 and r >= 0.999:
                f = 0.0
            h = grosor * (lomo * f) + borde_alto
            if deforma:
                h += deforma(u, w, r)
            capa.append(loc + nrm * (offset + h) - nrm * (hundir if r > 0.999 else 0.0))
        capas.append(capa)
    vid = {}
    for i, capa in enumerate(capas):
        for j, p in enumerate(capa):
            if i == 0:
                if j == 0:
                    vid[(0, 0)] = bm.verts.new(p)
                continue
            vid[(i, j)] = bm.verts.new(p)
    for j in range(n * 2):
        a, b = vid[(1, j)], vid[(1, (j + 1) % (n * 2))]
        bm.faces.new((vid[(0, 0)], b, a))
    for i in range(1, n):
        for j in range(n * 2):
            a, b = vid[(i, j)], vid[(i, (j + 1) % (n * 2))]
            c2, d2 = vid[(i + 1, (j + 1) % (n * 2))], vid[(i + 1, j)]
            bm.faces.new((a, b, c2, d2))
    # borde: pared vertical hasta la superficie para dar canto a solapas
    if borde_alto > 0:
        anillo = [vid[(n, j)] for j in range(n * 2)]
        bajo = []
        for j in range(n * 2):
            pp = anillo[j].co
            loc, nrm = sup.cercano(pp)
            bajo.append(bm.verts.new(loc - nrm * 0.0008))
        for j in range(n * 2):
            bm.faces.new((anillo[j], bajo[j], bajo[(j + 1) % (n * 2)], anillo[(j + 1) % (n * 2)]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return desde_bm(nombre, bm, col)


# ------------------------------------------------------------------ cintas

def remuestrear(puntos, paso):
    pts = [V(p) for p in puntos]
    if len(pts) < 2:
        return pts
    out = [pts[0]]
    acum = 0.0
    for i in range(1, len(pts)):
        seg = pts[i] - pts[i - 1]
        L = seg.length
        while acum + L >= paso:
            f = (paso - acum) / L
            p = pts[i - 1] + seg * f
            out.append(p)
            pts[i - 1] = p
            seg = pts[i] - pts[i - 1]
            L = seg.length
            acum = 0.0
        acum += L
    if (out[-1] - pts[-1]).length > paso * 0.3:
        out.append(pts[-1])
    return out


def curva_spline(puntos, muestras):
    pts = [V(p) for p in puntos]
    return [k._catmull(pts, i / muestras) for i in range(muestras + 1)]


def cinta(sup, puntos, ancho, grosor, offset=0.0, paso=0.003, expo=2.6, nombre="cinta", col="GEO",
          perfil=None, cerrada=False, suavizar_trayecto=2, hundir=0.001, lados=9, anchos=None):
    """Cinta con perfil redondeado pegada a la superficie siguiendo `puntos` (3D, cerca de la superficie).

    perfil(t) -> multiplicador opcional del grosor; anchos = lista de anchos por punto.
    """
    ruta = remuestrear(puntos, paso)
    if cerrada and (ruta[0] - ruta[-1]).length > paso * 0.5:
        ruta.append(ruta[0].copy())
    # proyecta a la superficie y suaviza el trayecto
    P, N = [], []
    for p in ruta:
        loc, nrm = sup.cercano(p)
        P.append(loc)
        N.append(nrm)
    for _ in range(suavizar_trayecto):
        P2 = [P[0]] + [(P[i - 1] + 2 * P[i] + P[i + 1]) / 4 for i in range(1, len(P) - 1)] + [P[-1]]
        P = []
        N2 = []
        for p in P2:
            loc, nrm = sup.cercano(p)
            P.append(loc)
            N2.append(nrm)
        N = N2
    m = len(P)
    bm = bmesh.new()
    cols = []
    for i in range(m):
        t = i / max(m - 1, 1)
        tg = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        nr = N[i]
        sd = tg.cross(nr).normalized()
        w = (anchos[min(int(t * (len(anchos) - 1) + 0.5), len(anchos) - 1)] if anchos else ancho) * 0.5
        g = grosor * (perfil(t) if perfil else 1.0)
        fila = []
        for s in range(lados + 1):
            a = math.pi * s / lados
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** (2 / expo), ca)
            hh = abs(sa) ** (2 / expo)
            fila.append(bm.verts.new(P[i] + sd * (u * w) + nr * (offset + g * hh - hundir * (1 - hh))))
        cols.append(fila)
    for i in range(m - 1):
        for s in range(lados):
            bm.faces.new((cols[i][s], cols[i][s + 1], cols[i + 1][s + 1], cols[i + 1][s]))
    if not cerrada:
        for fila, flip in ((cols[0], True), (cols[-1], False)):
            if flip:
                bm.faces.new(list(reversed(fila)))
            else:
                bm.faces.new(fila)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return desde_bm(nombre, bm, col)


# ------------------------------------------------------------------ materiales de trabajo

MATS = {}


def mat_plano(nombre, hexcolor, rug=0.6, metal=0.0):
    m = bpy.data.materials.get(nombre)
    if m is None:
        m = bpy.data.materials.new(nombre)
        m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = k.lin(hexcolor)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = k.lin(hexcolor)
    return m


def asignar(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0


def espejo_x(ob, nombre):
    """Copia reflejada en X (para el lado derecho)."""
    bm = bm_de(ob)
    bmesh.ops.mirror(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), axis="X", merge_dist=-1) if False else None
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1, 1, 1, 1)), verts=bm.verts)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return desde_bm(nombre, bm)
