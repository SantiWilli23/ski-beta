"""Cabeza del esquiador v3: cara con nariz, labios y mentón, casco con rejillas y antiparras."""
import math

import bmesh
import numpy as np
from mathutils import Matrix, Vector

import ev3_base as B
import ev3_util as U
from ev3_base import IH, L, V, k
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


def radio(az, el):
    a = abs((az + 180) % 360 - 180) / 30
    e = (min(max(el, -30), 90) + 30) / 15
    return _cr([_cr(f, a) for f in RADIOS], e)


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
    lo, hi = -30.0, 60.0
    for _ in range(30):
        m = (lo + hi) / 2
        if pc(az, m).z < z:
            lo = m
        else:
            hi = m
    return lo


# ------------------------------------------------------------------ cara

def pesos_cuello(P):
    W = np.zeros((len(P), NH), dtype=np.float32)
    t = np.clip((P[:, 2] - 1.205) / .055, 0, 1)
    t = t * t * (3 - 2 * t)
    W[:, IH["Head"]] = t
    W[:, IH["Chest"]] = 1 - t
    return W


def _g(d, s):
    return math.exp(-(d / s) ** 2)


def cabeza(M):
    ps = [L.elipsoide("craneo", (0, .085, 1.372), (.081, .090, .094), sub=4),
          L.elipsoide("cara", (0, .143, 1.304), (.0725, .0800, .0680), sub=4),
          L.elipsoide("boca", (0, .187, 1.2645), (.0370, .0315, .0245), sub=4),
          L.elipsoide("menton", (0, .1955, 1.2455), (.0275, .0215, .0190), sub=3),
          L.barrido("cuello", [(0, .062, 1.165), (0, .072, 1.215), (0, .090, 1.262), (0, .100, 1.300)],
                    [.054, .052, .051, .055], expo=2, lados=32, seg=24)]
    for s in (1, -1):
        ps.append(L.barrido("mandibula", [(s * .066, .082, 1.305), (s * .060, .122, 1.262), (s * .042, .165, 1.247),
                                          (s * .012, .193, 1.2445)], [.014, .0165, .0165, .0155], expo=2, lados=24, seg=28))
        ps.append(L.elipsoide("pomulo", (s * .043, .172, 1.295), (.0245, .0270, .0245), sub=3))
        ps.append(L.elipsoide("ala", (s * .0105, .2250, 1.2905), (.0082, .0095, .0066), sub=3))
        ps.append(L.elipsoide("oreja", (s * .080, .082, 1.318), (.011, .018, .028), sub=3))
    ps.append(L.barrido("nariz", [(0, .2060, 1.348), (0, .2255, 1.3250), (0, .2362, 1.3045), (0, .2378, 1.2960)],
                        [.0070, .0072, .0088, .0086], [.0072, .0078, .0092, .0088], expo=2, lados=28, seg=30))
    ps.append(L.barrido("nariz_base", [(0, .1960, 1.348), (0, .2110, 1.3230), (0, .2215, 1.3030), (0, .2250, 1.2940)],
                        [.0105, .0125, .0158, .0150], [.0080, .0090, .0095, .0085], expo=2, lados=28, seg=30))
    ps.append(L.elipsoide("punta", (0, .2378, 1.2958), (.0092, .0092, .0082), sub=3))
    ob = L.unir_simple("cabeza", ps)
    L.remallar(ob, .0023)
    L.suavizar_malla(ob, 9, .55)
    for s in (1, -1):
        U.alisar_zona(ob, (s * .046, .192, 1.285), .036, 22)
        U.alisar_zona(ob, (s * .052, .150, 1.252), .034, 22)
    # mas resolucion en boca y nariz para que el desplazamiento no salga dentado
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    es = [e for e in bm.edges if all(v.co.y > .175 and 1.232 < v.co.z < 1.300 and abs(v.co.x) < .042 for v in e.verts)]
    bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(ob.data)
    bm.free()
    U.alisar_zona(ob, (0, .222, 1.265), .050, 3)

    def rasgos(co, n, i):
        if co.y < .15 or co.z > 1.36:
            return 0.0
        x, z = co.x, co.z
        ax = abs(x)
        u = x / .024
        h = 0.0
        # labio superior con arco de cupido, comisura y labio inferior
        zs = 1.2706 - .0022 * u * u + .0011 * _g(ax - .0068, .0042)
        h += .0035 * _g(z - zs, .0030) * L.smooth(.029, .017, ax)
        zl = 1.2640 + .0017 * u * u - .0006 * _g(x, .005)
        h -= .0030 * _g(z - zl, .00160) * L.smooth(.029, .020, ax)
        h -= .0016 * _g(math.hypot(ax - .0262, z - 1.2662), .0030)
        zi = 1.2572 + .0021 * u * u
        h += .0044 * _g(z - zi, .0036) * L.smooth(.026, .010, ax)
        h -= .0026 * _g(z - (1.2478 + .0010 * u * u), .0031) * L.smooth(.027, .014, ax)
        # surco del labio y sus dos crestas
        banda = L.smooth(1.2735, 1.277, z) * L.smooth(1.2875, 1.2845, z)
        h += banda * (-.0009 * _g(x, .0022) + .0007 * _g(ax - .0048, .0018))
        # aletas, fosas y pliegue de la nariz a la boca
        for s in (1, -1):
            h -= .0042 * _g((co - V(s * .0062, .2365, 1.2862)).length, .0034)
            d = L.dist_segmento(co, V(s * .0175, .232, 1.2935), V(s * .0335, .212, 1.2655))[0]
            h -= .0015 * _g(d, .0026)
            h -= .0012 * _g((co - V(s * .0125, .2335, 1.2955)).length, .0034)
        h += .0014 * _g(math.hypot(x, z - 1.2405), .008) - .0007 * _g(x, .0022) * _g(z - 1.236, .006)
        h += .00016 * L.ruido(co, 190, 5.0, 3) + .00012 * L.ruido(co, 60, 15.0, 2)
        return h

    L.desplazar(ob, rasgos)
    U.borrar_caras(ob, lambda c: c.z > 1.405 or c.z < 1.188 or (c.y < .062 and c.z > 1.315))
    U.decimar(ob, .50)
    P = B.coords(ob)
    col = np.ones((len(P), 4), dtype=np.float32)

    def mezcla(i, rgb, w):
        col[i, :3] *= 1 + (np.array(rgb) - 1) * min(max(w, 0), 1)

    for i, p in enumerate(P):
        co = Vector(p)
        x, y, z = co
        ax = abs(x)
        u = x / .024
        if y > .17 and z < 1.36:
            zs = 1.2718 - .0024 * u * u + .0012 * _g(ax - .0068, .0042)
            zb = 1.2560 + .0034 * u * u
            lab = L.smooth(zs + .0030, zs + .0006, z) * L.smooth(zb - .0046, zb - .0012, z) * L.smooth(.028, .021, ax)
            mezcla(i, (.86, .56, .60), lab)
            zl = 1.2640 + .0017 * u * u
            mezcla(i, (.42, .30, .30), _g(z - zl, .0011) * L.smooth(.029, .022, ax))
            for s in (1, -1):
                mezcla(i, (1.0, .80, .78), .75 * _g((co - V(s * .046, .200, 1.288)).length, .022))
                mezcla(i, (.28, .20, .18), _g((co - V(s * .0062, .2365, 1.2852)).length, .0036))
            mezcla(i, (1.02, .82, .80), .8 * _g((co - V(0, .248, 1.298)).length, .016))
            # sombra de barba muy suave
            mezcla(i, (.91, .90, .91), L.smooth(1.285, 1.262, z) * (1 - lab) * (.6 + .4 * L.ruido(co, 300, 2.0, 2)))
        v = 1 + .07 * L.ruido(co, 85, 31.0, 3)
        col[i, :3] *= (v, v * (1 - .02 * L.ruido(co, 40, 3.0, 2)), v)
    at = ob.data.color_attributes.new("tinte", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", col.ravel())
    M.add(ob, "Skin", W=pesos_cuello(B.coords(ob)))
    pelo(M)


def pelo(M):
    """Casquete de nuca con mechones en relieve y borde irregular, mas patillas pegadas a la cara."""
    o = L.elipsoide("nuca_pelo", (0, .082, 1.348), (.0845, .0940, .0900), sub=5)

    def borde(c):
        a = math.atan2(c.x, c.y - .082)
        return 1.272 + .010 * math.cos(2 * a) + .006 * L.ruido(V(c.x, c.y, 0), 130, 2.0, 2)

    U.borrar_caras(o, lambda c: c.y > .092 or c.z > 1.372 or c.z < borde(c))

    def hebras(co, n, i):
        a = math.atan2(co.x, co.y - .082)
        w = L.ruido(co, 55, 9.0, 2)
        h = .0019 * abs(math.sin(a * 34 + 3.2 * w + 60 * co.z * w)) + .0009 * abs(math.sin(a * 83 + 5 * w))
        return h - .0016 + .0008 * L.ruido(co, 240, 1.0, 2)

    L.desplazar(o, hebras)
    M.add(o, "Hair", W=pesos_cuello(B.coords(o)))
    for s in (1, -1):
        o = L.barrido("patilla", [(s * .0790, .128, 1.352), (s * .0795, .134, 1.328), (s * .0755, .139, 1.304)],
                      [.0095, .0080, .0016], [.0030, .0026, .0008], expo=2, lados=22, seg=18, hint=(0, 1, 0))
        L.desplazar(o, lambda co, n, i: .0009 * abs(math.sin(co.y * 2100 + 4 * L.ruido(co, 80, 3.0, 2))) - .0004)
        M.add(o, "Hair", W=pesos_cuello(B.coords(o)))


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
        e = borde_el(90)
        c = pc(s * 94, e) - direccion(s * 94, e) * .016 + V(0, -.002, -.006)
        o = L.elipsoide("orejera", c, (.0125, .0360, .0285), sub=4)
        L.desplazar(o, lambda co, n, i, c=c: -.0019 * _g(math.hypot((co.y - c.y) / .026, (co.z - c.z) / .0205) - 1, .075)
                    + .0004 * L.ruido(co, 120, 4.0, 2))
        U.borrar_caras(o, lambda f, c=c, s=s: (f.x - c.x) * s < -.006)
        M.add(o, "Collar", hueso="Head")
        # barboquejo: dos ramales que nacen dentro de la orejera y bajan hasta el mentón
        print("OREJERA", s, tuple(round(v, 4) for v in c))
        ruta = [tuple(c + V(s * .004, .018, -.014)), (s * .122, .076, 1.252), (s * .099, .112, 1.2340), (s * .066, .156, 1.2225), (s * .034, .188, 1.2205),
                (0, .2025, 1.2220)]
        o = L.barrido("barbo", ruta, .0062, .0017, expo=4, lados=14, seg=30, hint=(0, 0, 1), tapas=(True, False))
        M.add(o, "Strap", hueso="Head")
        o = L.barrido("barbo2", [tuple(c + V(0, -.008, -.016)), (s * .104, .040, 1.247), (s * .100, .075, 1.236), (s * .090, .118, 1.2320)], .0048,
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
    M.add(marco, "GoggleFrame", hueso="Head")
    espuma = D["Body_Collar"].objeto("espuma", col="GEO", filtro=lambda c: (c[:, 2] > 1.27) & (c[:, 1] > .12))
    B.soldar(espuma)
    L.desplazar(espuma, lambda co, n, i: .0005 * L.ruido(co, 380, 8.0, 2))
    M.add(espuma, "Vent", hueso="Head")

    # correa con grosor siguiendo el casco
    def el_z(az, z):
        lo, hi = -25.0, 75.0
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


def construir(D, rig, M, version):
    cabeza(M)
    sup = casco(M, version)
    antiparras(M, D, sup)
