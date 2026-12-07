"""Utilidades comunes del esquiador v3: registro de piezas, cortes, pliegues, bandas y superficies."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ev3_base as B
from ev3_base import IH, L, V, k

NH = len(B.HUESOS)

# colores lineales del cuerpo original (nombre de material -> color, rugosidad, metal)
COLORES = {
    "Shirt": ("a71502", .72, 0), "JacketSeam": ("5d0c01", .66, 0), "Pants": ("02040d", .74, 0),
    "PantSeam": ("050a1c", .66, 0), "PantPanel": ("03050f", .56, 0), "Collar": ("02040d", .80, 0),
    "PantCuff": ("010206", .62, 0), "Zipper": ("010206", .42, .55), "Skin": ("8c5038", .56, 0),
    "Lips": ("9a4a3c", .45, 0), "Hair": ("0b0503", .62, 0),
    "Helmet": ("02040d", .30, .05), "HelmetRidge": ("03060f", .38, .05), "Vent": ("010107", .85, 0),
    "Gloves": ("02040d", .60, 0), "GloveSeam": ("070b1f", .55, 0), "Strap": ("020208", .78, 0),
    "BootSole": ("040508", .85, 0), "Boots": ("adb5c4", .34, 0), "BootStrap": ("02040d", .45, 0),
    "Metal": ("7a8699", .28, .95), "GoggleLens": ("0cc1ff", .07, .92), "GoggleFrame": ("a71502", .38, 0),
    "SkiOrange": ("a71502", .35, 0), "Eye": ("c4b6aa", .12, 0), "Iris": ("ffffff", .10, 0),
}


def lineal(hexa):
    return tuple(int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Modelo:
    """Acumula piezas (objeto, material, pesos) y al final las junta en un objeto por material."""

    def __init__(self, rig):
        self.rig = rig
        self.partes = []

    def add(self, ob, mat, hueso=None, W=None, fuente=None, alisar=2, fn=None, liso=None):
        if ob is None:
            return None
        n = len(ob.data.vertices)
        if W is None:
            W = np.zeros((n, NH), dtype=np.float32)
            if hueso is not None:
                W[:, IH[hueso]] = 1
            elif fn is not None:
                W = fn(B.coords(ob))
            else:
                for v in ob.data.vertices:
                    W[v.index] = fuente.en(v.co)
                if alisar:
                    W = B.alisar_pesos(ob, W, alisar)
        self.partes.append((ob, mat, W.astype(np.float32), liso))
        return ob

    def juntar(self, prefijo="V3_"):
        porm = {}
        for p in self.partes:
            porm.setdefault(p[1], []).append(p)
        out = []
        bpy.context.view_layer.update()
        for mat, lista in porm.items():
            vs, fs, ws, ts, uvs, n = [], [], [], [], [], 0
            for ob, _, W, _l in lista:
                me = ob.data
                co = B.coords(ob)
                M = np.array(ob.matrix_world)
                co = co @ M[:3, :3].T + M[:3, 3]
                vs.append(co)
                fs += [tuple(i + n for i in p.vertices) for p in me.polygons]
                ws.append(W)
                at = me.color_attributes.get("tinte")
                col = np.ones(len(co) * 4, dtype=np.float32)
                if at is not None:
                    at.data.foreach_get("color", col)
                ts.append(col.reshape(-1, 4))
                uvs.append(_uv_por_cara(me))
                n += len(co)
            nuevo = L.nuevo(prefijo + mat, np.concatenate(vs).tolist(), fs, "FINAL")
            bm = bmesh.new()
            bm.from_mesh(nuevo.data)
            bm.faces.ensure_lookup_table()
            bm.normal_update()
            for e in bm.edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(52):
                    e.smooth = False
            bm.to_mesh(nuevo.data)
            bm.free()
            at = nuevo.data.color_attributes.new("tinte", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", np.concatenate(ts).astype(np.float32).ravel())
            if any(u is not None for u in uvs):   # piezas con UV propia (la cara): se conservan
                uv = np.concatenate([u if u is not None else np.zeros((sum(len(p.vertices) for p in o.data.polygons), 2), np.float32)
                                     for u, (o, _, _, _) in zip(uvs, lista)])
                nuevo.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
                nuevo["uv_propia"] = True
            out.append((nuevo, mat, np.concatenate(ws)))
        for ob, _, _, _ in self.partes:
            bpy.data.objects.remove(ob, do_unlink=True)
        self.partes = []
        return out


def _uv_por_cara(me):
    """UV por esquina en el orden de las caras (el mismo con que juntar() rehace la malla), o None."""
    if not me.uv_layers:
        return None
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    idx = np.concatenate([np.arange(p.loop_start, p.loop_start + p.loop_total) for p in me.polygons])
    return uv[idx]


def poner_pesos(ob, rig, W):
    W = B.limitar4(W)
    ob.vertex_groups.clear()
    grupos = [ob.vertex_groups.new(name=h) for h in B.HUESOS]
    for j in range(NH):
        nz = np.nonzero(W[:, j] > 0.002)[0]
        q = np.round(W[nz, j] * 255).astype(int)
        for val in np.unique(q):
            grupos[j].add([int(i) for i in nz[q == val]], float(val) / 255, "REPLACE")
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    ob.parent = rig


# ------------------------------------------------------------------ superficies

class Sup:
    def __init__(self, vs, ts):
        self.bvh = BVHTree.FromPolygons([tuple(map(float, p)) for p in vs], [tuple(map(int, t)) for t in ts])

    def cercano(self, p):
        loc, n, i, d = self.bvh.find_nearest(V(p))
        return loc, n

    def rayo(self, origen, direccion, dmax=1.0):
        loc, n, i, d = self.bvh.ray_cast(V(origen), V(direccion).normalized(), dmax)
        return loc, n


def sup_de(ob, mascara=None):
    me = ob.data
    me.calc_loop_triangles()
    T = np.array([t.vertices for t in me.loop_triangles], dtype=np.int64)
    if mascara is not None:
        T = T[mascara[T].all(axis=1)]
    return Sup(B.coords(ob), T)


def copiar(ob, nombre, col="GEO"):
    me = ob.data.copy()
    o = bpy.data.objects.new(nombre, me)
    return k._enlazar(o, col)


# ------------------------------------------------------------------ cortes

def cortar(ob, p, n, zona=None):
    """Corta por el plano (p, n) y borra lo que queda del lado de n (solo caras cuyo centro cumpla `zona`)."""
    p, n = V(p), V(n).normalized()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    caras = [f for f in bm.faces if zona is None or zona(f.calc_center_median())]
    geom = set(caras)
    for f in caras:
        geom.update(f.edges)
        geom.update(f.verts)
    r = bmesh.ops.bisect_plane(bm, geom=list(geom), plane_co=p, plane_no=n, dist=1e-6)
    borrar = [f for f in bm.faces if (f.calc_center_median() - p).dot(n) > 0
              and (zona is None or zona(f.calc_center_median()))]
    bmesh.ops.delete(bm, geom=borrar, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def borrar_caras(ob, fn):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if fn(f.calc_center_median())], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def decimar(ob, ratio):
    """Colapso de aristas: aligera las superficies remalladas sin cambiar la silueta."""
    m = ob.modifiers.new("Decimate", "DECIMATE")
    m.ratio = ratio
    final = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = final
    final.polygons.foreach_set("use_smooth", [True] * len(final.polygons))
    return ob


def islas_grandes(ob, minimo=400):
    """Quita restos sueltos pequeños que dejan los cortes."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    vistos = set()
    fuera = []
    for v in bm.verts:
        if v in vistos:
            continue
        pila, isla = [v], []
        vistos.add(v)
        while pila:
            a = pila.pop()
            isla.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in vistos:
                    vistos.add(b)
                    pila.append(b)
        if len(isla) < minimo:
            fuera += isla
    bmesh.ops.delete(bm, geom=fuera, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def doblar_borde(ob, zona, hondo=0.006, subir=(0, 0, 0)):
    """Mete el borde abierto hacia dentro para que la tela tenga canto."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    es = [e for e in bm.edges if e.is_boundary and zona((e.verts[0].co + e.verts[1].co) / 2)]
    normales = {v: v.normal.copy() for e in es for v in e.verts}
    cur = es
    pasos = ((hondo * 0.45, 0.45), (hondo * 0.55, 0.9))
    for d, s in pasos:
        r = bmesh.ops.extrude_edge_only(bm, edges=cur)
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        ne = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge) and all(v in set(nv) for v in g.verts)]
        for v in nv:
            origen = None
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in normales:
                    origen = o
                    break
            nr = normales.get(origen, Vector())
            normales[v] = nr
            v.co += -nr * d + Vector(subir) * hondo * s * 0.6
        cur = ne
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def lineas_en_plano(ob, p, n, zona=None, tol=2e-5):
    """Cadenas de aristas que quedan sobre un plano (después de bisecar): sirven para coser el corte."""
    p, n = V(p), V(n).normalized()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    es = set(e for e in bm.edges if all(abs((v.co - p).dot(n)) < tol for v in e.verts)
             and (zona is None or zona((e.verts[0].co + e.verts[1].co) / 2)))
    cadenas = []
    while es:
        e = es.pop()
        cad = [e.verts[0], e.verts[1]]
        for lado in (1, 0):
            while True:
                fin = cad[-1] if lado else cad[0]
                sig = [x for x in fin.link_edges if x in es]
                if not sig:
                    break
                es.discard(sig[0])
                o = sig[0].other_vert(fin)
                if lado:
                    cad.append(o)
                else:
                    cad.insert(0, o)
        pts = [v.co.copy() for v in cad]
        if sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)) > 0.03:
            cadenas.append(pts)
    bm.free()
    return cadenas


def partir(ob, p, n, zona=None):
    """Biseca sin borrar: deja una arista limpia para separar materiales."""
    p, n = V(p), V(n).normalized()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    caras = [f for f in bm.faces if zona is None or zona(f.calc_center_median())]
    geom = set(caras)
    for f in caras:
        geom.update(f.edges)
        geom.update(f.verts)
    bmesh.ops.bisect_plane(bm, geom=list(geom), plane_co=p, plane_no=n, dist=1e-6)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def separar(ob, clasif, nombre):
    """clasif(centro) -> nombre de material. Devuelve {material: objeto}."""
    me = ob.data
    cos = B.coords(ob)
    etiquetas = []
    for poly in me.polygons:
        c = cos[list(poly.vertices)].mean(axis=0)
        etiquetas.append(clasif(Vector(c)))
    out = {}
    polys = [tuple(p.vertices) for p in me.polygons]
    for m in sorted(set(etiquetas)):
        sel = [polys[i] for i, e in enumerate(etiquetas) if e == m]
        usados = sorted(set(i for p in sel for i in p))
        mapa = {v: j for j, v in enumerate(usados)}
        out[m] = (L.nuevo(nombre + "_" + m, cos[usados].tolist(), [tuple(mapa[i] for i in p) for p in sel]),
                  np.array(usados))
    return out


# ------------------------------------------------------------------ pliegues de tela

def densificar(pts, paso=0.002):
    pts = [V(p) for p in pts]
    largo = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    n = max(int(largo / paso), 4)
    if len(pts) > 2:
        return L.curva_spline(pts, n)
    return [pts[0].lerp(pts[1], i / n) for i in range(n + 1)]


def alisar_zona(ob, centro, radio, veces=20):
    """Alisado laplaciano limitado a una esfera, con transición suave."""
    P = B.coords(ob)
    d = np.linalg.norm(P - np.array(centro), axis=1)
    m = np.clip((radio - d) / (radio * .45), 0, 1)[:, None]
    e = B.aristas(ob)
    deg = np.zeros(len(P))
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    deg[deg == 0] = 1
    for _ in range(veces):
        acc = np.zeros_like(P)
        np.add.at(acc, e[:, 0], P[e[:, 1]])
        np.add.at(acc, e[:, 1], P[e[:, 0]])
        P = P + (acc / deg[:, None] - P) * .62 * m
    B.poner_coords(ob, P)


def recortar_boca(ob, zona, eje_y, radio=.074, hasta=.084, veces=14):
    """Redondea y alisa el borde abierto del cuello; devuelve (ángulo, radio, z) ordenados por ángulo."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    vec = {}
    for e in bm.edges:
        if len(e.link_faces) == 1 and all(zona(v.co) for v in e.verts):
            a, b = e.verts
            vec.setdefault(a.index, []).append(b.index)
            vec.setdefault(b.index, []).append(a.index)
    for i in vec:
        co = bm.verts[i].co
        dx, dy = co.x, (co.y - eje_y(co.z)) / 1.07
        r = math.hypot(dx, dy)
        if 1e-5 < r < hasta:
            co.x = dx / r * radio
            co.y = eje_y(co.z) + dy / r * radio * 1.07
    for _ in range(veces):
        nuevo = {i: bm.verts[i].co * .5 + sum((bm.verts[j].co for j in v), Vector()) / len(v) * .5 for i, v in vec.items()}
        for i, c in nuevo.items():
            bm.verts[i].co = c
    tabla = []
    for i in vec:
        co = bm.verts[i].co
        dx, dy = co.x, (co.y - eje_y(co.z)) / 1.07
        tabla.append((math.atan2(dx, dy) % (2 * math.pi), math.hypot(dx, dy), co.z))
    bm.to_mesh(ob.data)
    bm.free()
    return sorted(tabla)


def pliegues(P, N, sup, lista):
    """Altura (a lo largo de la normal) de un conjunto de pliegues dibujados como polilíneas sobre la tela.

    lista: (puntos, amplitud, ancho). Cada pliegue es una loma junto a un surco (perfil asimétrico).
    """
    H = np.zeros(len(P))
    for pts, amp, w in lista:
        pts = [p for p in pts if p is not None]
        if len(pts) < 2:
            continue
        d = densificar(pts, 0.0025)
        S, Ns = [], []
        for p in d:
            loc, nr = sup.cercano(p)
            S.append(loc)
            Ns.append(nr)
        S = np.array([tuple(p) for p in S])
        Ns = np.array([tuple(p) for p in Ns])
        T = np.gradient(S, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        Bn = np.cross(T, Ns)
        Bn /= np.linalg.norm(Bn, axis=1)[:, None] + 1e-12
        cand = np.nonzero(np.all((P > S.min(axis=0) - 3.5 * w) & (P < S.max(axis=0) + 3.5 * w), axis=1))[0]
        if not len(cand):
            continue
        D = ((P[cand][:, None, :] - S[None, :, :]) ** 2).sum(axis=2)
        i = D.argmin(axis=1)
        v = P[cand] - S[i]
        dist = np.sqrt(D[np.arange(len(cand)), i])
        lado = np.sign((v * Bn[i]).sum(axis=1))
        s = lado * dist
        t = i / (len(S) - 1)
        taper = np.clip(np.sin(math.pi * np.clip(t, 0.015, 0.985)), 0, 1) ** 0.7
        cara = np.clip(((N[cand] * Ns[i]).sum(axis=1) - 0.1) / 0.5, 0, 1)
        h = amp * taper * cara * (np.exp(-((s - 0.85 * w) / w) ** 2) - 0.9 * np.exp(-((s + 0.1 * w) / (0.48 * w)) ** 2))
        H[cand] += h
    return H


def caja_suave(P, mn, mx, borde):
    """1 dentro de la caja, 0 a partir de `borde` fuera."""
    d = np.maximum(np.maximum(np.array(mn) - P, P - np.array(mx)), 0)
    r = np.linalg.norm(d, axis=1)
    t = np.clip(1 - r / borde, 0, 1)
    return t * t * (3 - 2 * t)


def ruido_np(P, escala, semilla, oct=3, estira=(1, 1, 1)):
    e = Vector(estira)
    return np.array([L.ruido(Vector((p[0] * e.x, p[1] * e.y, p[2] * e.z)), escala, semilla, oct) for p in P])


# ------------------------------------------------------------------ cintas y piezas

def cinta(sup, pts, ancho, grosor, **kw):
    pts = [p for p in pts if p is not None]
    if len(pts) < 2:
        return None
    return L.cinta(sup, pts, ancho, grosor, **kw)


def pespunte(M, sup, pts, mat, fn=None, W=None, fuente=None, sep=0.0042, g=0.0011, w=0.0021, offset=0.0, cerrada=False):
    """Costura doble: dos cordoncillos paralelos pegados a la tela."""
    pts = [p for p in pts if p is not None]
    if len(pts) < 2:
        return
    d = densificar(pts, 0.004)
    S = [sup.cercano(p) for p in d]
    for signo in (-1, 1):
        q = []
        for i, (p, n) in enumerate(S):
            tg = (S[min(i + 1, len(S) - 1)][0] - S[max(i - 1, 0)][0])
            if tg.length < 1e-6:
                continue
            q.append(p + tg.normalized().cross(n).normalized() * signo * sep * 0.5)
        ob = cinta(sup, q, w, g, offset=offset, paso=0.0052, lados=4, cerrada=cerrada, hundir=0.0006, nombre="costura")
        M.add(ob, mat, fuente=fuente, alisar=1)


def diente(a, b, c):
    """Diente de cremallera: cuñita achaflanada de pocas caras (sin tapa inferior)."""
    x, y, z = a / 2, b / 2, c / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * .72, -y * .66, z), (x * .72, -y * .66, z),
         (x * .72, y * .66, z), (-x * .72, y * .66, z)]
    f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return L.nuevo("diente", v, f, suave=False)


def cremallera(M, sup, pts, fuente, ancho=0.014, dientes=True, tirador=True, mat="Zipper", offset=0.0, hacia=None,
               paso=0.0042):
    d = densificar([p for p in pts if p is not None], 0.003)
    ob = cinta(sup, d, ancho, 0.0012, offset=offset, paso=0.003, expo=6, nombre="cinta_cierre")
    M.add(ob, mat, fuente=fuente)
    S = []
    for p in L.remuestrear(d, paso * 0.5):
        S.append(sup.cercano(p))
    if dientes:
        obs = []
        for i in range(1, len(S) - 1, 1):
            p, n = S[i]
            tg = (S[i + 1][0] - S[i - 1][0]).normalized()
            sd = tg.cross(n).normalized()
            s = -1 if i % 2 else 1
            c = p + n * (offset + 0.0021) + sd * s * 0.0009
            m = Matrix((sd, tg, sd.cross(tg).normalized())).transposed().to_4x4()
            m.translation = c
            o = diente(0.0033, paso * 0.38, 0.0019)
            o.data.transform(m)
            obs.append(o)
        if obs:
            u = L.unir_simple("dientes", obs)
            M.add(u, "Metal", fuente=fuente, alisar=1)
    if tirador:
        i = 3
        p, n = S[-i]
        tg = (S[-i][0] - S[-i - 2][0]).normalized() if hacia is None else V(hacia).normalized()
        tirador_en(M, p + n * (offset + 0.0045), n, -tg, fuente)


def tirador_en(M, p, n, abajo, fuente, escala=1.0):
    """Carro metálico, anilla y lengüeta de tela."""
    n = V(n).normalized()
    t = (V(abajo) - n * V(abajo).dot(n)).normalized()
    sd = t.cross(n).normalized()
    e = escala

    def caja(c, tam, bis, mat, nombre):
        o = L.caja_biselada(nombre, (0, 0, 0), tam, bisel=bis, seg=2)
        m = Matrix((sd, t, n)).transposed().to_4x4()
        m.translation = c
        o.data.transform(m)
        M.add(o, mat, fuente=fuente, alisar=0)

    caja(p, (0.0085 * e, 0.0105 * e, 0.0048 * e), 0.0014 * e, "Metal", "carro")
    anilla = L.anillo_toro("anilla", p + t * 0.0085 * e + n * 0.0012, n, 0.0042 * e, 0.0011 * e, seg=20, lados=8)
    M.add(anilla, "Metal", fuente=fuente, alisar=0)
    caja(p + t * 0.0215 * e + n * 0.0004, (0.0075 * e, 0.019 * e, 0.0026 * e), 0.0011 * e, "Strap", "lengueta")


def disco(M, p, n, r, alto, mat, **kw):
    n = V(n).normalized()
    o = L.cilindro_biselado("disco", V(p) - n * alto * 0.3, V(p) + n * alto, r, r * 0.86, lados=18, bisel=min(alto, r) * 0.25)
    M.add(o, mat, **kw)
    return o


def loft(nombre, filas, cerrar_u=True, cerrar_v=False, col="GEO", tapas=False):
    """Malla a partir de filas de puntos (todas del mismo largo)."""
    n, m = len(filas), len(filas[0])
    verts = [p for f in filas for p in f]
    caras = []
    for i in range(n - (0 if cerrar_v else 1)):
        for j in range(m - (0 if cerrar_u else 1)):
            a = i * m + j
            b = i * m + (j + 1) % m
            c = ((i + 1) % n) * m + (j + 1) % m
            d = ((i + 1) % n) * m + j
            caras.append((a, b, c, d))
    if tapas:
        caras.append(tuple(range(m))[::-1])
        caras.append(tuple((n - 1) * m + j for j in range(m)))
    ob = L.nuevo(nombre, verts, caras, col)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob
