"""Piezas fabricadas (superficie dura) para los andariveles de Ski Beta.

Todo se construye en el espacio del JUEGO (Three.js: x derecha, y arriba, z adelante) y al crear el
objeto se gira 90 grados sobre X para que el exportador glTF de Blender lo devuelva tal cual.
Cada `Grupo` es un material (kind): acumula geometría con bisel en todos los cantos.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.environ.get("KIT8") or os.path.expanduser("~/.claude/skills/diseno-3d-8-pasos/scripts"))
import kit8 as k  # noqa: E402

ROT = Matrix.Rotation(math.pi / 2, 4, "X")  # (x, y, z)juego -> (x, -z, y)Blender


def M(c=(0, 0, 0), rot=(0, 0, 0), s=(1, 1, 1)):
    """Matriz de juego: escala, giro XYZ en grados y traslación."""
    r = Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
    sc = Matrix.Diagonal((s[0], s[1], s[2], 1))
    return Matrix.Translation(c) @ r @ sc


class Grupo:
    """Geometría de un material. Cada método añade una pieza con bisel."""

    def __init__(self, nombre, kind, detalle=True):
        self.nombre, self.kind, self.bm = nombre, kind, bmesh.new()
        self.detalle = detalle

    # ---- interno
    def _add(self, tmp, mat):
        tmp.transform(mat)
        me = bpy.data.meshes.new("t")
        tmp.to_mesh(me)
        tmp.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    @staticmethod
    def _bisel(bm, off, seg=2, ang=35):
        if off <= 0:
            return
        bm.normal_update()
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang)]
        if ed:
            bmesh.ops.bevel(bm, geom=ed, offset=off, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)

    # ---- primitivas
    def caja(self, c, s, rot=(0, 0, 0), bis=0.008, seg=2):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, verts=bm.verts, vec=Vector(s))
        self._bisel(bm, min(bis, min(s) * 0.45), seg)
        self._add(bm, M(c, rot))

    def cil(self, c, r, h, eje="y", lados=16, r2=None, bis=0.004, rot=(0, 0, 0), seg=1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=lados, radius1=r, radius2=(r if r2 is None else r2), depth=h)
        # create_cone: eje Z; lo giramos al eje pedido
        self._bisel(bm, min(bis, r * 0.4, h * 0.4), seg, ang=40)
        q = {"z": M(), "y": M(rot=(90, 0, 0)), "x": M(rot=(0, 90, 0))}[eje]
        bm.transform(q)
        self._add(bm, M(c, rot))

    def esfera(self, c, r, s=(1, 1, 1), sub=3, rot=(0, 0, 0)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        self._add(bm, M(c, rot, s))

    def ruta(self, pts, r, lados=12, curva=0.06, rs=None, tapa=True, ovalo=1.0):
        """Tubo por una polilínea con esquinas redondeadas. rs = radios por punto (opcional)."""
        P = [Vector(p) for p in pts]
        R = list(rs) if rs else [r] * len(P)
        path, rad = [P[0]], [R[0]]
        for i in range(1, len(P) - 1):
            a, b, c = P[i - 1], P[i], P[i + 1]
            d1, d2 = (a - b), (c - b)
            l1, l2 = d1.length, d2.length
            if l1 < 1e-6 or l2 < 1e-6:
                continue
            rc = min(curva, l1 * 0.45, l2 * 0.45)
            p1, p2 = b + d1.normalized() * rc, b + d2.normalized() * rc
            for j in range(7):
                t = j / 6
                path.append(p1 * (1 - t) * (1 - t) + b * (2 * t * (1 - t)) + p2 * (t * t))
                rad.append(R[i])
        path.append(P[-1])
        rad.append(R[-1])
        keep = [0] + [i for i in range(1, len(path)) if (path[i] - path[i - 1]).length > 1e-5]
        path, rad = [path[i] for i in keep], [rad[i] for i in keep]
        # sección con transporte paralelo
        bm = bmesh.new()
        anillos = []
        n = None
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            if t.length < 1e-9:
                t = Vector((0, 1, 0))
            t.normalize()
            if n is None:
                n = t.cross(Vector((0, 1, 0)))
                if n.length < 1e-3:
                    n = t.cross(Vector((1, 0, 0)))
            n = n - t * n.dot(t)
            n.normalize()
            bn = t.cross(n).normalized()
            ring = []
            for s in range(lados):
                a = 2 * math.pi * s / lados
                ring.append(bm.verts.new(p + n * math.cos(a) * rad[i] + bn * math.sin(a) * rad[i] * ovalo))
            anillos.append(ring)
        for i in range(len(anillos) - 1):
            for s in range(lados):
                bm.faces.new((anillos[i][s], anillos[i][(s + 1) % lados], anillos[i + 1][(s + 1) % lados], anillos[i + 1][s]))
        if tapa:
            bm.faces.new(anillos[0][::-1])
            bm.faces.new(anillos[-1])
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._add(bm, Matrix.Identity(4))

    def lofteo(self, secciones, lados=40, c=(0, 0, 0), rot=(0, 0, 0), tapas=True, expo=4.0):
        """Casco por secciones superelípticas apiladas en Y: [(y, semiancho_x, semilargo_z, cx, cz), ...]."""
        bm = bmesh.new()
        anillos = []
        for (y, hx, hz, cx, cz) in secciones:
            ring = []
            for s in range(lados):
                a = 2 * math.pi * s / lados
                co, si = math.cos(a), math.sin(a)
                x = hx * math.copysign(abs(co) ** (2 / expo), co)
                z = hz * math.copysign(abs(si) ** (2 / expo), si)
                ring.append(bm.verts.new((cx + x, y, cz + z)))
            anillos.append(ring)
        for i in range(len(anillos) - 1):
            for s in range(lados):
                bm.faces.new((anillos[i][s], anillos[i + 1][s], anillos[i + 1][(s + 1) % lados], anillos[i][(s + 1) % lados]))
        if tapas:
            bm.faces.new(anillos[0])
            bm.faces.new(anillos[-1][::-1])
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._add(bm, M(c, rot))

    def revol(self, perfil, c=(0, 0, 0), eje="y", lados=32, rot=(0, 0, 0), s=(1, 1, 1)):
        """Sólido de revolución; perfil [(radio, altura)] de abajo a arriba."""
        bm = bmesh.new()
        anillos = []
        for (r, h) in perfil:
            anillos.append([bm.verts.new((r * math.cos(2 * math.pi * i / lados), h, r * math.sin(2 * math.pi * i / lados))) for i in range(lados)])
        for i in range(len(anillos) - 1):
            for j in range(lados):
                bm.faces.new((anillos[i][j], anillos[i][(j + 1) % lados], anillos[i + 1][(j + 1) % lados], anillos[i + 1][j]))
        if perfil[0][0] > 1e-6:
            bm.faces.new(anillos[0][::-1])
        if perfil[-1][0] > 1e-6:
            bm.faces.new(anillos[-1])
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.transform({"y": M(), "z": M(rot=(90, 0, 0)), "x": M(rot=(0, 0, -90))}[eje])
        self._add(bm, M(c, rot, s))

    def extruir(self, poly, grosor, c=(0, 0, 0), rot=(0, 0, 0), bis=0.006, seg=2):
        """Perfil 2D (x, y) extruido en z centrado."""
        bm = bmesh.new()
        vs = [bm.verts.new((x, y, 0)) for x, y in poly]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z += grosor
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -grosor / 2))
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._bisel(bm, bis, seg)
        self._add(bm, M(c, rot))

    def perno(self, c, r=0.012, eje="z", alto=0.01):
        """Cabeza hexagonal de perno con arandela."""
        self.cil(c, r * 1.5, alto * 0.4, eje, 20, bis=0.0006)
        d = {"z": (0, 0, alto * 0.7), "y": (0, alto * 0.7, 0), "x": (alto * 0.7, 0, 0)}[eje]
        self.cil((c[0] + d[0], c[1] + d[1], c[2] + d[2]), r, alto, eje, 6, bis=0.0008)

    def objeto(self, col="GEO", ruido=0.0, semilla=0, ang=40):
        self.bm.normal_update()
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.00005)
        self.bm.transform(ROT)
        me = bpy.data.meshes.new(self.nombre)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(self.nombre, me)
        k._enlazar(ob, col)
        ob["kind"] = self.kind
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


def jitter(rnd, mm=0.002):
    return (rnd.uniform(-mm, mm), rnd.uniform(-mm, mm), rnd.uniform(-mm, mm))


def hex_color(h):
    return h


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)
