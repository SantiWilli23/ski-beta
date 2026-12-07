"""Cabeza del esquiador v3: casco con rejillas, orejeras, barboquejo y antiparras (la cara esta en ev3_cara)."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ev3_base as B
import ev3_util as U
from ev3_base import IH, L, V, k
from ev3_cara import muesca
from ev3_equipo import bloque, varilla

PI = math.pi
NH = len(B.HUESOS)
C = Vector((0, .075, 1.37))
ELEV = [-30, -15, 0, 15, 30, 45, 60, 75, 90]
RADIOS = [  # filas por elevación, columnas por |azimut| 0..180 de 30 en 30
    [.150, .146, .165, .161, .152, .151, .151],
    [.148, .148, .161, .154, .148, .150, .150],
    [.162, .160, .149, .142, .141, .145, .145],
    [.164, .162, .147, .136, .135, .140, .141],
    [.162, .159, .147, .135, .134, .137, .140],
    [.158, .156, .146, .137, .133, .136, .138],
    [.152, .151, .144, .140, .137, .135, .137],
    [.146, .145, .142, .140, .137, .137, .139],
    [.1405, .1405, .1405, .1405, .1405, .1405, .1405]]
BORDE_AZ = [0, 20, 34, 46, 58, 70, 82, 92, 110, 125, 150, 180]
BORDE_Z = [1.383, 1.382, 1.374, 1.356, 1.322, 1.288, 1.270, 1.264, 1.267, 1.272, 1.282, 1.286]


def _cr(p, t):
    """Catmull-Rom uniforme sobre la lista p en la posición t (en índices)."""
    n = len(p)
    i = int(min(max(math.floor(t), 0), n - 2))
    f = t - i
    p0, p1, p2, p3 = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n - 1)]
    return .5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)


MOLDE = None            # radios ajustados al cráneo: filas el -60..90, columnas |az| 0..180, de 5 en 5
HUECO = .0172            # separación entre la piel y la cara exterior del casco
CIMA = .1300             # radio en la coronilla
LLENO = 2.35             # 2 = cúpula elíptica; más alto, más redonda de hombros
SALIDA = .016            # cuánto sobresale la parte trasera
SUBE = .028              # cuánto sube la cabeza entera para que se vea el cuello


def _tabla(az, el):
    a = abs((az + 180) % 360 - 180) / 30
    e = (min(max(el, -30), 90) + 30) / 15
    return _cr([_cr(f, a) for f in RADIOS], e)


def radio(az, el):
    if MOLDE is None:
        return _tabla(az, el)
    a = abs((az + 180) % 360 - 180) / 5
    e = (min(max(el, -60), 90) + 60) / 5
    i, j = min(int(e), len(MOLDE) - 2), min(int(a), len(MOLDE[0]) - 2)
    u, v = e - i, a - j
    return float((MOLDE[i, j] * (1 - v) + MOLDE[i, j + 1] * v) * (1 - u)
                 + (MOLDE[i + 1, j] * (1 - v) + MOLDE[i + 1, j + 1] * v) * u)


def _final(p):
    """Dónde acaba un punto del diseño después de cenir()."""
    return Vector((p.x * CENIDO[0], PIVOTE.y + (p.y - PIVOTE.y) * CENIDO[1], PIVOTE.z + (p.z - PIVOTE.z) * CENIDO[2]))


def moldear(piel):
    """Cierra lados y nuca sobre el cráneo real. El frente (donde van las antiparras) no cambia."""
    global MOLDE
    MOLDE = None
    verts, caras = [], []
    for ob in piel:
        n = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        caras += [[n + i for i in p.vertices] for p in ob.data.polygons]
    bvh = BVHTree.FromPolygons(verts, caras)
    els, azs = np.arange(-60, 91, 5), np.arange(0, 181, 5)
    base = np.array([[_tabla(a, e) for a in azs] for e in els])
    meta = base.copy()
    o = _final(C)
    for i, el in enumerate(els):
        for j, az in enumerate(azs):
            r = []
            for s in (1, -1):
                d = _final(C + direccion(s * az, el)) - o
                largo = d.length
                d.normalize()
                hit = bvh.ray_cast(o + d * .4, -d, .4)
                if hit[0] is not None:
                    r.append(((hit[0] - o).length + HUECO) / largo)
            if r:
                meta[i, j] = max(r)
    # ensanchar y suavizar para que no copie orejas ni quede dentado
    def vecinos(m, f, k):
        p = np.pad(m, k, mode="edge")
        return np.array([[f(p[i:i + 2 * k + 1, j:j + 2 * k + 1]) for j in range(m.shape[1])] for i in range(m.shape[0])])
    meta = vecinos(vecinos(meta, np.max, 1), np.mean, 3)
    t = np.clip((azs - 48) / 37, 0, 1)
    w = t * t * (3 - 2 * t)
    MOLDE = base + (np.minimum(meta, base) - base) * w[None, :]
    bajo = np.clip((20 - els) / 45, 0, 1)            # el borde bajo se curva hacia orejas y cuello
    MOLDE *= 1 - .09 * (bajo * bajo * (3 - 2 * bajo))[:, None] * w[None, :]
    # copa redonda: sobre los 10 grados cada meridiano es un cuarto de superelipse, todos con la misma cima
    c10, s10 = math.cos(math.radians(10)), math.sin(math.radians(10))
    r10 = MOLDE[list(els).index(10)]
    rh = c10 / (r10 ** -LLENO - (s10 / CIMA) ** LLENO) ** (1 / LLENO)
    rad = np.radians(els)[:, None]
    copa = ((np.abs(np.cos(rad)) / rh[None, :]) ** LLENO + (np.abs(np.sin(rad)) / CIMA) ** LLENO) ** (-1 / LLENO)
    t = np.clip((els - 0) / 20, 0, 1)
    MOLDE += (copa - MOLDE) * (t * t * (3 - 2 * t))[:, None]
    # la parte trasera sale un poco, sobre todo a media altura; el borde y la cima casi no se mueven
    t = np.clip((azs - 95) / 70, 0, 1)
    alto = np.exp(-((els - 18) / 38) ** 2) * np.clip((80 - els) / 30, 0, 1)
    MOLDE += SALIDA * np.outer(alto, t * t * (3 - 2 * t))
    for az, el in ((90, -45), (90, -15), (180, -45), (180, -15), (180, 15)):
        print("MOLDE az", az, "el", el, round(_tabla(az, el), 3), "->", round(radio(az, el), 3), flush=True)


def direccion(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def pc(az, el, extra=0.0):
    return C + direccion(az, el) * (radio(az, el) + extra)


def borde_z(az):
    a = abs((az + 180) % 360 - 180)
    z = [float(np.interp(a + d, BORDE_AZ, BORDE_Z)) for d in (-6, -3, 0, 3, 6)]
    return float(np.average(z, weights=(1, 2, 3, 2, 1)))


def borde_el(az):
    z = borde_z(az)
    lo, hi = -60.0, 60.0
    for _ in range(30):
        m = (lo + hi) / 2
        if pc(az, m).z < z:
            lo = m
        else:
            hi = m
    return lo


def _g(d, s):
    return math.exp(-(d / s) ** 2)


# ------------------------------------------------------------------ casco

def casco(M, version):
    n_az, n_out = 144, 52
    filas = []
    for j in range(n_az):
        az = 360 * j / n_az
        e0 = borde_el(az)
        col = []
        for i in range(n_out):
            el = 90 - (90 - e0) * ((i + 1) / n_out)
            col.append(pc(az, el))
        d = direccion(az, e0)
        abajo = (pc(az, e0 - 1) - pc(az, e0)).normalized()
        p0 = pc(az, e0)
        for g in np.linspace(PI / 7, PI, 7):
            col.append(p0 - d * .0045 * (1 - math.cos(g)) + abajo * .0050 * math.sin(g))
        for i in range(1, 7):
            col.append(pc(az, e0 + 5.2 * i, -.0090 - .0008 * i))
        filas.append(col)
    m = len(filas[0])
    verts = [pc(0, 90)] + [p for f in filas for p in f]
    caras = []
    for j in range(n_az):
        a, b = 1 + j * m, 1 + ((j + 1) % n_az) * m
        caras.append((0, a, b))
        for i in range(m - 1):
            caras.append((a + i, a + i + 1, b + i + 1, b + i))
    ob = L.nuevo("casco", verts, caras, "GEO")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    cen = B.coords(ob)
    partes = U.separar(ob, lambda c: "Vent" if (c - C).length < radio(math.degrees(math.atan2(c.x, c.y - C.y)),
                                                                     math.degrees(math.asin(max(-1, min(1, (c.z - C.z) / max((c - C).length, 1e-6)))))) - .0075 else "Helmet",
                       "casco")
    sup = U.sup_de(partes["Helmet"][0])
    for mat, (o, idx) in partes.items():
        M.add(o, mat, hueso="Head")
    F = Fija("Head")

    def cinta(pts, w, g, mat, **kw):
        kw.setdefault("paso", .0045)
        kw.setdefault("lados", 7)
        M.add(U.cinta(sup, pts, w, g, **kw), mat, hueso="Head")

    # ribete del borde y línea de unión de la carcasa
    cinta([pc(az, borde_el(az) + 1.4) for az in range(0, 361, 5)], .0078, .0030, "HelmetRidge", cerrada=True, expo=4,
          paso=.006)
    cinta([pc(az, borde_el(az) + 9.0) for az in range(44, 317, 5)], .0018, .0011, "Vent", expo=3, paso=.006, lados=5)
    # nervio central de delante a atrás
    meridiano = [pc(0, e) for e in np.linspace(borde_el(0) + 4, 88, 12)]
    meridiano += [pc(180, e) for e in np.linspace(88, borde_el(180) + 4, 22)]
    cinta(meridiano, .0230, .0033, "HelmetRidge", expo=5, offset=.0002, lados=9)
    for dx in (-.0138, .0138):
        cinta([p + V(dx, 0, 0) for p in meridiano[1:-1]], .0016, .0017, "Vent", expo=3, lados=5)
    # rejillas: fondo oscuro, marco y lamas
    rejillas = []
    for s in (1, -1):
        rejillas += [(s * 23, 43, .036, .0120), (s * 156, 58, .042, .0120), (s * 137, 36, .036, .0115)]
    for az, el, largo, ancho in rejillas:
        c = pc(az, el)
        n = direccion(az, el)
        arr = (pc(az, el + 2) - pc(az, el - 2)).normalized()
        lat = arr.cross(n).normalized()
        o = L.parche(sup, c, n, arr, ancho, largo, grosor=.0008, borde=.0025, expo=3.2, offset=.0002, n=10,
                     nombre="rejilla")
        M.add(o, "Vent", hueso="Head")
        lazo = []
        for t in np.linspace(0, 2 * PI, 30):
            u = math.copysign(abs(math.cos(t)) ** .62, math.cos(t)) * (ancho / 2 + .0008)
            w = math.copysign(abs(math.sin(t)) ** .62, math.sin(t)) * (largo / 2 + .0008)
            lazo.append(sup.cercano(c + lat * u + arr * w)[0])
        cinta(lazo, .0040, .0037, "HelmetRidge", cerrada=True, expo=2.4, paso=.0035)
        for f in (-.24, .02, .28):
            cinta([sup.cercano(c + lat * u + arr * (f * largo + u * .25))[0] for u in np.linspace(-.45, .45, 5) * ancho],
                  .0017, .0023, "HelmetRidge", expo=2.4, paso=.003, lados=5)
    # orejeras acolchadas con su costura
    for s in (1, -1):
        # a la altura de la oreja, no en el borde (que ahora se mete hacia el cuello)
        lo, hi = -60.0, 30.0
        for _ in range(28):
            e = (lo + hi) / 2
            lo, hi = (e, hi) if pc(94, e).z < 1.300 else (lo, e)
        c = pc(s * 94, e) - direccion(s * 94, e) * .012 + V(0, -.002, -.006)
        o = L.elipsoide("orejera", c, (.0125, .0360, .0285), sub=4)
        L.desplazar(o, lambda co, n, i, c=c: -.0019 * _g(math.hypot((co.y - c.y) / .026, (co.z - c.z) / .0205) - 1, .075)
                    + .0004 * L.ruido(co, 120, 4.0, 2))
        U.borrar_caras(o, lambda f, c=c, s=s: (f.x - c.x) * s < -.006)
        # nada de la orejera puede atravesar la calota, que aquí se curva hacia dentro
        def dentro(p, margen):
            d = p - C
            r = d.length
            lim = radio(math.degrees(math.atan2(d.x, d.y)), math.degrees(math.asin(d.z / r))) - margen
            return C + d * (lim / r) if r > lim else p.copy()

        for v in o.data.vertices:
            v.co = dentro(v.co, .0040)
        M.add(o, "Collar", hueso="Head")
        # barboquejo: dos ramales que nacen dentro de la orejera y bajan hasta el mentón
        print("OREJERA", s, tuple(round(v, 4) for v in c))
        ruta = [tuple(dentro(c + V(-s * .006, .006, -.002), .013)), tuple(dentro(V(s * .097, .076, 1.252), .008)), (s * .099, .112, 1.2340), (s * .066, .156, 1.2225), (s * .034, .188, 1.2205),
                (0, .2025, 1.2220)]
        o = L.barrido("barbo", ruta, .0062, .0017, expo=4, lados=14, seg=30, hint=(0, 0, 1), tapas=(True, False))
        M.add(o, "Strap", hueso="Head")
        o = L.barrido("barbo2", [tuple(dentro(c + V(-s * .006, -.006, -.004), .013)), tuple(dentro(V(s * .088, .048, 1.250), .008)), (s * .100, .075, 1.236), (s * .090, .118, 1.2320)], .0048,
                      .0015, expo=4, lados=12, seg=14, hint=(0, 0, 1))
        M.add(o, "Strap", hueso="Head")
        bloque(M, "regulador", V(s * .092, .1195, 1.2322), V(s * -.3, .5, -.12), V(s, .55, 0), (.012, .0155, .0050),
               "BootStrap", hueso="Head")
    o = L.elipsoide("mentonera", (0, .2025, 1.2218), (.0175, .0052, .0078), sub=3)
    M.add(o, "Strap", hueso="Head")
    bloque(M, "cierre", V(.040, .1835, 1.2210), V(1, -.75, 0), V(.55, .83, -.1), (.019, .0135, .0058), "BootStrap",
           hueso="Head")
    bloque(M, "cierre_boton", V(.0415, .1862, 1.2210), V(1, -.75, 0), V(.55, .83, -.1), (.0075, .0075, .0030), "Metal",
           hueso="Head")
    # rueda de ajuste en la nuca
    e = borde_el(180)
    n = direccion(180, 8)
    c = pc(180, e + 8.5, .001)
    U.disco(M, c, n, .0135, .0065, "Strap", hueso="Head")
    U.disco(M, c + n * .0063, n, .0058, .0028, "Metal", hueso="Head")
    lat = n.orthogonal().normalized()
    lat2 = n.cross(lat)
    for t in np.linspace(0, 2 * PI, 17)[:-1]:
        p = c + (lat * math.cos(t) + lat2 * math.sin(t)) * .0122 + n * .0042
        bloque(M, "estria", p, lat * math.cos(t) + lat2 * math.sin(t), n, (.0032, .0019, .0042), "BootStrap", seg=1,
               hueso="Head")
    return sup


class Fija:
    def __init__(self, hueso):
        self.w = np.zeros(NH, dtype=np.float32)
        self.w[IH[hueso]] = 1

    def en(self, co):
        return self.w


# ------------------------------------------------------------------ antiparras

def islas(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    vistos, out = set(), []
    for v in bm.verts:
        if v.index in vistos:
            continue
        pila, isla, caras = [v], [], set()
        vistos.add(v.index)
        while pila:
            a = pila.pop()
            isla.append(a.index)
            caras.update(f.index for f in a.link_faces)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in vistos:
                    vistos.add(b.index)
                    pila.append(b)
        out.append((isla, len(caras)))
    bm.free()
    return out


def antiparras(M, D, sup):
    lente = D["Body_GoggleLens"].objeto("lente", col="GEO")
    B.soldar(lente)
    bm = bmesh.new()
    bm.from_mesh(lente.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True, smooth=.65)
    bm.to_mesh(lente.data)
    bm.free()
    lente.data.polygons.foreach_set("use_smooth", [True] * len(lente.data.polygons))
    B.poner_coords(lente, muesca(B.coords(lente)))
    M.add(lente, "GoggleLens", hueso="Head")
    # montura original (aro y junta); la correa y los enganches se rehacen
    marco = D["Body_GoggleFrame"].objeto("marco", col="GEO")
    B.soldar(marco)
    quitar = set()
    for vs, nf in islas(marco):
        if nf not in (3200, 162):
            quitar.update(vs)
    bm = bmesh.new()
    bm.from_mesh(marco.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in quitar], context="VERTS")
    bm.to_mesh(marco.data)
    bm.free()
    print("montura caras", len(marco.data.polygons), "quitados", len(quitar), flush=True)
    B.poner_coords(marco, muesca(B.coords(marco)))
    M.add(marco, "GoggleFrame", hueso="Head")
    espuma = D["Body_Collar"].objeto("espuma", col="GEO", filtro=lambda c: (c[:, 2] > 1.27) & (c[:, 1] > .12))
    B.soldar(espuma)
    B.poner_coords(espuma, muesca(B.coords(espuma)))
    L.desplazar(espuma, lambda co, n, i: .0005 * L.ruido(co, 380, 8.0, 2))
    M.add(espuma, "Vent", hueso="Head")

    # correa con grosor siguiendo el casco
    def el_z(az, z):
        lo, hi = -55.0, 75.0
        for _ in range(28):
            m = (lo + hi) / 2
            if pc(az, m).z < z:
                lo = m
            else:
                hi = m
        return lo

    def zc(az):
        a = math.radians(az)
        return 1.3435 - .004 * (1 - math.cos(a)) / 2

    ruta = [pc(az, el_z(az, zc(az)), .004) for az in np.linspace(57, 303, 60)]

    def cinta(pts, w, g, mat, **kw):
        kw.setdefault("paso", .0045)
        M.add(U.cinta(sup, pts, w, g, **kw), mat, hueso="Head")

    cinta(ruta, .0340, .0044, "GoggleFrame", offset=.0012, expo=9, lados=9, hundir=.0016)
    for dz, w, mat in ((.0105, .0030, "Strap"), (-.0105, .0030, "Strap"), (.0, .0070, "Strap")):
        cinta([p + V(0, 0, dz) for p in ruta[1:-1]], w, .0007, mat, offset=.0056, expo=8, lados=4, hundir=.0)
    for s in (1, -1):
        az = s * 55
        p = pc(az, el_z(az, 1.343), .009)
        n = direccion(az, el_z(az, 1.343))
        tg = pc(s * 61, el_z(s * 61, 1.343)) - pc(s * 50, el_z(s * 50, 1.343))
        bloque(M, "enganche", p, tg, n, (.024, .040, .0085), "GoggleFrame", bis=.0032, hueso="Head")
        bloque(M, "enganche_int", p + n * .0044, tg, n, (.0125, .027, .0030), "Strap", bis=.0012, hueso="Head")
        U.disco(M, p + n * .0058, n, .0042, .0022, "Metal", hueso="Head")
    # pasador de ajuste trasero
    az = 197
    p = pc(az, el_z(az, zc(az)), .0082)
    n = direccion(az, el_z(az, zc(az)))
    tg = pc(az + 6, el_z(az + 6, zc(az))) - pc(az - 6, el_z(az - 6, zc(az)))
    bloque(M, "pasador_c", p, tg, n, (.0085, .0420, .0062), "BootStrap", bis=.0020, hueso="Head")
    bloque(M, "pasador_d", p + tg.normalized() * .0085, tg, n, (.0042, .0390, .0038), "BootStrap", bis=.0012,
           hueso="Head")


# ------------------------------------------------------------------ talla

PIVOTE = Vector((0, .190, 1.340))   # junto a los ojos: la lente apenas se mueve
CENIDO = (.81, .85, .875)            # ancho, fondo y alto de casco y antiparras


def cenir(M, desde):
    """Ajusta casco y antiparras a la cabeza. Bajo el mentón solo se estrecha, para no clavar el barboquejo."""
    bpy.context.view_layer.update()
    for ob, *_ in M.partes[desde:]:
        mw = ob.matrix_world.copy()
        inv = mw.inverted()
        for v in ob.data.vertices:
            p = mw @ v.co
            t = min(max((p.z - 1.230) / .028, 0), 1)
            t = t * t * (3 - 2 * t)
            p.x *= CENIDO[0]
            p.y = PIVOTE.y + (p.y - PIVOTE.y) * (1 - (1 - CENIDO[1]) * t)
            p.z = PIVOTE.z + (p.z - PIVOTE.z) * (1 - (1 - CENIDO[2]) * t)
            v.co = inv @ p
        ob.data.update()


def alzar(M):
    """Sube cabeza, casco y antiparras; la piel del cuello se estira desde dentro del buff."""
    import ev3_cara
    bpy.context.view_layer.update()
    for ob, mat, *_ in M.partes[M.desde_cabeza:]:
        mw = ob.matrix_world.copy()
        inv = mw.inverted()
        for v in ob.data.vertices:
            p = mw @ v.co
            t = 1.0
            if mat == "Skin":
                tope = ev3_cara.borde_buff(p.x, p.y)
                t = min(max((p.z - tope + .014) / .030, 0), 1)
                t = t * t * (3 - 2 * t)
            p.z += SUBE * t
            v.co = inv @ p
        ob.data.update()


def construir(D, rig, M, version):
    import ev3_cara
    M.desde_cabeza = len(M.partes)
    ev3_cara.construir(M, D)
    desde = len(M.partes)
    bpy.context.view_layer.update()
    moldear([p[0] for p in M.partes if p[1] == "Skin"])
    sup = casco(M, version)
    if not os.environ.get('EV3_SIN_GAFAS'):      # solo para mirar el rostro en los renders de control
        antiparras(M, D, sup)
    cenir(M, desde)
    alzar(M)
    # holgura: 1.0 = la piel toca la carcasa
    peor = 0
    for ob, mat, *_ in M.partes[:desde]:
        if mat != "Skin":
            continue
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co - Vector((0, 0, SUBE))
            q = Vector((p.x / CENIDO[0], PIVOTE.y + (p.y - PIVOTE.y) / CENIDO[1], PIVOTE.z + (p.z - PIVOTE.z) / CENIDO[2])) - C
            az = math.degrees(math.atan2(q.x, q.y))
            el = math.degrees(math.asin(q.z / max(q.length, 1e-6)))
            if el > borde_el(az) + 3 if p.z > 1.30 else False:
                peor = max(peor, q.length / radio(az, el))
    for a in (0, 90, 135, 180):
        print("MOLDE borde az", a, "z", round(_final(pc(a, borde_el(a))).z, 3), "y", round(_final(pc(a, borde_el(a))).y, 3), flush=True)
    print("HOLGURA piel/casco", round(peor, 3), flush=True)
