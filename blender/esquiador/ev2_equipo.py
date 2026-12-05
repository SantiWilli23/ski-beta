"""Equipo del esquiador v2: cabeza y cara, casco, gafas, guantes, botas, esquís, fijaciones y bastones."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from ev2_lib import (V, Superficie, anillo_toro, barrido, caja_biselada, cilindro_biselado, cinta, desde_bm,
                     desplazar, elipsoide, fundir, k, nuevo, parche, ruido, smooth, suavizar_malla, unir_simple)
from ev2_cuerpo import hj

HC = V(0, 0.13, 1.235)   # centro de la cabeza


def marca(ob, mat, hueso=None):
    ob["mat"] = mat
    if hueso:
        ob["hueso"] = hueso
    return ob


# ------------------------------------------------------------------ cabeza (mitad baja de la cara visible)

def _g(P, c, s):
    import numpy as np
    return np.exp(-0.5 * (((P[:, 0] - c[0]) / s[0]) ** 2 + ((P[:, 1] - c[1]) / s[1]) ** 2 + ((P[:, 2] - c[2]) / s[2]) ** 2))


def _campo(P):
    """Desplazamiento radial (m) de la cara sobre el elipsoide base. P: (n,3)."""
    import numpy as np
    x = np.abs(P[:, 0])
    Q = np.stack([x, P[:, 1], P[:, 2]], 1)
    h = np.zeros(len(P))
    fr = np.clip((P[:, 1] - 0.09) / 0.07, 0, 1)
    fr = fr * fr * (3 - 2 * fr)
    Y = 0.27
    # ojos: cuenca, ceja y puente
    h += -0.015 * _g(Q, (0.040, Y, 1.185), (0.020, 0.06, 0.017))
    h += 0.010 * _g(Q, (0.045, Y, 1.222), (0.026, 0.06, 0.007))
    h += 0.007 * _g(Q, (0.0, Y, 1.205), (0.012, 0.06, 0.012))
    # nariz: dorso, punta, alas, base
    for z, a in ((1.19, 0.004), (1.17, 0.008), (1.15, 0.012), (1.13, 0.016)):
        h += a * _g(Q, (0.0, Y, z), (0.0085, 0.06, 0.014))
    h += 0.026 * _g(Q, (0.0, Y, 1.113), (0.0115, 0.06, 0.0085))
    h += 0.009 * _g(Q, (0.0215, Y, 1.106), (0.0075, 0.06, 0.0075))
    h += -0.007 * _g(Q, (0.0105, Y, 1.093), (0.0045, 0.06, 0.0035))   # fosa nasal
    h += -0.004 * _g(Q, (0.0, Y, 1.093), (0.007, 0.06, 0.004))      # columela
    # boca
    h += 0.010 * _g(Q, (0.0, Y, 1.079), (0.020, 0.06, 0.0045))      # labio superior
    h += 0.0045 * _g(Q, (0.0, Y, 1.092), (0.007, 0.06, 0.007))      # filtro
    h += 0.010 * _g(Q, (0.0, Y, 1.057), (0.021, 0.06, 0.005))       # labio inferior
    h += -0.0065 * _g(Q, (0.0, Y, 1.0675), (0.030, 0.06, 0.0020)) * (1 - 0.5 * np.clip(Q[:, 0] / 0.03, 0, 1))  # linea de la boca
    h += -0.004 * _g(Q, (0.0, Y, 1.043), (0.020, 0.06, 0.0045))     # surco bajo el labio
    h += 0.022 * _g(Q, (0.0, Y, 1.021), (0.022, 0.06, 0.012))       # menton
    # surco nasolabial y comisura
    for t in np.linspace(0, 1, 9):
        c = (0.028 + 0.012 * t, Y, 1.100 - 0.034 * t)
        h += -0.0016 * _g(Q, c, (0.0045, 0.06, 0.005))
    h += -0.003 * _g(Q, (0.034, Y, 1.0675), (0.0045, 0.06, 0.0045))
    # mejillas, pomulo y mandibula
    h += 0.0045 * _g(Q, (0.062, Y, 1.105), (0.030, 0.06, 0.024))
    h += 0.0045 * _g(Q, (0.082, Y, 1.160), (0.020, 0.06, 0.016))
    h += -0.006 * _g(Q, (0.070, Y, 1.085), (0.012, 0.06, 0.012))   # hueco bajo el pomulo
    h += 0.008 * _g(Q, (0.082, 0.085, 1.070), (0.016, 0.03, 0.018))  # angulo de la mandibula
    bk = np.clip((0.16 - P[:, 1]) / 0.10, 0, 1)
    lz = np.clip((1.125 - P[:, 2]) / 0.07, 0, 1)
    return h * np.maximum(fr, 0.0) - 0.05 * bk * lz


def _oreja(s):
    p = []
    p.append(elipsoide("o_base", V(0.098 * s, 0.108, 1.162), (0.006, 0.022, 0.032), giro=(0.0, 0.0, 0.0), sub=4))
    p.append(elipsoide("o_lobulo", V(0.100 * s, 0.112, 1.128), (0.0055, 0.011, 0.012), sub=3))
    helix = anillo_toro("o_helix", V(0, 0, 0), (s, 0, 0), 0.0245, 0.0040, seg=36, lados=8, achatar=1.0)
    helix.scale = (1.0, 0.78, 1.18)
    bpy.context.view_layer.objects.active = helix
    helix.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    helix.location = V(0.104 * s, 0.108, 1.166)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    p.append(helix)
    o = fundir("OREJA", p, voxel=0.0026, suavizar=14)
    return o


def cabeza():
    import numpy as np
    C0 = np.array([0.0, 0.12, 1.19])
    NA, NE = 48, 40
    bm = bmesh.new()
    verts = [bm.verts.new((0, 0.12, 1.19 - 0.185))]
    anillos = []
    for j in range(1, NE):
        e = -math.pi / 2 + math.pi * j / NE
        row = []
        for i in range(NA):
            t = -1 + 2 * i / NA
            a = t * math.pi * (0.35 + 0.65 * t * t)
            ce = math.cos(e)
            lo = max(0.0, min(1.0, (-e - 0.1) / 1.05))
            lo = lo * lo * (3 - 2 * lo)
            rx = 0.106 * (1 - 0.30 * lo)
            ry = 0.155 * (1 - 0.06 * lo)
            x = rx * math.sin(a) * ce
            y = ry * math.cos(a) * ce
            z = 0.185 * math.sin(e)
            row.append(bm.verts.new((x, 0.12 + y, 1.19 + z)))
        anillos.append(row)
    top = bm.verts.new((0, 0.12, 1.19 + 0.185))
    for i in range(NA):
        bm.faces.new((verts[0], anillos[0][(i + 1) % NA], anillos[0][i]))
        bm.faces.new((top, anillos[-1][i], anillos[-1][(i + 1) % NA]))
    for j in range(len(anillos) - 1):
        for i in range(NA):
            bm.faces.new((anillos[j][i], anillos[j][(i + 1) % NA], anillos[j + 1][(i + 1) % NA], anillos[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    c = desde_bm("CABEZA", bm)
    ms = c.modifiers.new("sub", "SUBSURF")
    ms.levels = 2
    ms.render_levels = 2
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.modifier_apply(modifier="sub")
    n = len(c.data.vertices)
    P = np.empty(n * 3, dtype=np.float32)
    c.data.vertices.foreach_get("co", P)
    P = P.reshape(n, 3).astype(np.float64)
    d = P - C0
    d /= np.linalg.norm(d, axis=1)[:, None]
    P = P + d * _campo(P)[:, None]
    c.data.vertices.foreach_set("co", P.astype(np.float32).ravel())
    c.data.update()
    # trasera y coronilla (bajo el casco) con menos poligonos
    vg = c.vertex_groups.new(name="cara")
    for v in c.data.vertices:
        vg.add([v.index], 1.0 if (v.co.y > 0.14 and v.co.z < 1.30) or v.co.z < 1.10 else 0.0, "REPLACE")
    dm = c.modifiers.new("dec", "DECIMATE")
    dm.ratio = 0.4
    dm.vertex_group = "cara"
    dm.invert_vertex_group = True
    bpy.ops.object.modifier_apply(modifier="dec")
    c.vertex_groups.clear()
    suavizar_malla(c, 1, 0.25)
    objs = [c, _oreja(1), _oreja(-1)]
    o = unir_simple("CABEZA", objs)
    return marca(o, "Skin", "Head")


def cuello():
    c = barrido("cuello_chaqueta", [(0, 0.078, 0.99), (0, 0.088, 1.07)], [0.088, 0.084], [0.080, 0.076], expo=2.4, lados=44, seg=10, hint=(1, 0, 0), cap=0.5)
    return marca(c, "Pants", "Chest")


# ------------------------------------------------------------------ casco

HC_CASCO = V(0, 0.11, 1.255)
HR_CASCO = (0.205, 0.235, 0.183)


def _borde_casco(a):
    """Elevación mínima del borde del casco según el azimut (0 = frente)."""
    c = math.cos(a)
    if c >= 0:
        return math.radians(-15 + 20 * c * c)
    return math.radians(-15 - 13 * (-c))


def casco():
    """Casco con carcasa, borde, ventilaciones hundidas, orejeras, correa y cresta."""
    c = HC_CASCO
    rx, ry, rz = HR_CASCO
    nu, nv = 120, 44
    bm = bmesh.new()
    filas = []
    for j in range(nv + 1):
        fila = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            e0 = _borde_casco(a)
            e = e0 + (math.pi / 2 - e0) * (j / nv) ** 0.85
            x = math.sin(a) * math.cos(e)
            y = math.cos(a) * math.cos(e)
            z = math.sin(e)
            if z > 0:
                z *= 1.0 - 0.10 * x ** 4
            fila.append(bm.verts.new(c + V(x * rx, y * ry, z * rz)))
        filas.append(fila)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((filas[j][i], filas[j][(i + 1) % nu], filas[j + 1][(i + 1) % nu], filas[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = desde_bm("HELMET", bm)
    sol = ob.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.016
    sol.offset = -1.0
    sol.use_rim = True
    sol.use_even_offset = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="sol")
    bb = ob.modifiers.new("bis", "BEVEL")
    bb.width = 0.0035
    bb.segments = 2
    bb.limit_method = "ANGLE"
    bb.angle_limit = math.radians(50)
    bpy.ops.object.modifier_apply(modifier="bis")
    ob = marca(ob, "Helmet", "Head")
    out = [ob]
    for x0 in (-0.105, -0.05, 0.05, 0.105):
        pv = []
        for y0 in (-0.03, 0.01, 0.05, 0.09, 0.125):
            z_ = rz * math.sqrt(max(1 - (x0 / rx) ** 2 - (y0 / ry) ** 2, 0.01)) * (1.0 - 0.10 * (x0 / rx) ** 4)
            pv.append(c + V(x0, y0, z_ + 0.0035))
        vt = barrido("H_vent", pv, 0.0105, 0.0030, expo=2.6, lados=10, seg=14, hint=(1, 0, 0), cap=0.6)
        out.append(marca(vt, "Poles", "Head"))
    ruta = []
    for t in range(0, 41):
        e = math.radians(20) + (math.radians(190) - math.radians(8)) * t / 40
        ruta.append(c + V(0, math.cos(e) * ry * 1.02, math.sin(e) * rz * 1.02 * (1.0 if e < math.pi / 2 else 0.95)))
    cr = barrido("H_cresta", ruta, 0.016, 0.0045, expo=3.0, lados=12, seg=60, hint=(1, 0, 0), cap=0.3)
    out.append(marca(cr, "Trim", "Head"))
    for s in (-1, 1):
        o = elipsoide("H_oreja", V(0.188 * s, 0.100, 1.205), (0.014, 0.052, 0.057), sub=4)
        out.append(marca(o, "Helmet", "Head"))
        b = anillo_toro("H_ajuste", V(0.203 * s, 0.10, 1.205), (s, 0, 0), 0.022, 0.0045, seg=28, lados=8)
        out.append(marca(b, "Trim", "Head"))
        d = cilindro_biselado("H_dial", V(0.196 * s, 0.10, 1.205), V(0.207 * s, 0.10, 1.205), 0.017, 0.016, lados=24, bisel=0.001)
        out.append(marca(d, "Poles", "Head"))
        pp = [V(0.186 * s, 0.075, 1.18), V(0.172 * s, 0.075, 1.12), V(0.14 * s, 0.14, 1.07), V(0.045 * s, 0.215, 1.045)]
        st = barrido("H_correa", pp, 0.0065, 0.0022, expo=3.0, lados=10, seg=20, hint=(0, 0, 1), cap=0.3)
        out.append(marca(st, "Poles", "Head"))
    hb = caja_biselada("H_hebilla", V(0, 0.222, 1.043), (0.028, 0.012, 0.016), bisel=0.002)
    out.append(marca(hb, "Poles", "Head"))
    return out


# ------------------------------------------------------------------ gafas

def lazo_tubo(nombre, P, N, ancho, grosor, lados=10, expo=2.4):
    """Tubo cerrado a lo largo de un lazo de puntos P con normales N (seccion ancho x grosor)."""
    m = len(P)
    bm = bmesh.new()
    filas = []
    for i in range(m):
        T = (P[(i + 1) % m] - P[i - 1]).normalized()
        n = V(N[i]).normalized()
        sd = n.cross(T).normalized()
        fila = []
        for s in range(lados):
            a = 2 * math.pi * s / lados
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** (2 / expo), ca) * ancho
            w = math.copysign(abs(sa) ** (2 / expo), sa) * grosor
            fila.append(bm.verts.new(P[i] + sd * u + n * w))
        filas.append(fila)
    for i in range(m):
        for s in range(lados):
            bm.faces.new((filas[i][s], filas[i][(s + 1) % lados], filas[(i + 1) % m][(s + 1) % lados], filas[(i + 1) % m][s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return desde_bm(nombre, bm)


GC = V(0.0, 0.130, 1.183)    # eje del cilindro de la gafa
GR = (0.133, 0.172)          # semiejes x, y
GA = math.radians(57)        # semi-angulo de la lente
GH = 0.050                   # semi-alto


def _punto_gafa(u, v, fuera=0.0):
    """u, v en [-1, 1] sobre la lente. Devuelve (punto, normal radial)."""
    if v < 0:
        v = v * (1 - 0.30 * math.exp(-(u / 0.17) ** 2))
    a = u * GA
    bomb = 1 + 0.05 * (1 - v * v)
    rx, ry = (GR[0] + fuera) * bomb, (GR[1] + fuera) * bomb
    z = GC.z + v * GH * (1 - 0.12 * u ** 4) + 0.010 * u * u * (1 if v < 0 else 0.4)
    p = V(GC.x + math.sin(a) * rx, GC.y + math.cos(a) * ry, z)
    n = V(math.sin(a) / GR[0], math.cos(a) / GR[1], 0).normalized()
    return p, n


def _superel(th, e=3.2):
    c, s = math.cos(th), math.sin(th)
    return math.copysign(abs(c) ** (2 / e), c), math.copysign(abs(s) ** (2 / e), s)


def gafas(casco_ob):
    out = []
    nr, nt = 14, 96
    bm = bmesh.new()
    for lado_ in (0, 1):
        pass
    centro = bm.verts.new(_punto_gafa(0, 0)[0])
    anillos = []
    for r in range(1, nr + 1):
        f = r / nr
        fila = []
        for t in range(nt):
            th = 2 * math.pi * t / nt
            u, v = _superel(th)
            p, n = _punto_gafa(u * f, v * f, 0.0)
            fila.append(bm.verts.new(p))
        anillos.append(fila)
    for t in range(nt):
        bm.faces.new((centro, anillos[0][(t + 1) % nt], anillos[0][t]))
    for r in range(nr - 1):
        for t in range(nt):
            bm.faces.new((anillos[r][t], anillos[r][(t + 1) % nt], anillos[r + 1][(t + 1) % nt], anillos[r + 1][t]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lente = desde_bm("G_lente", bm)
    # grosor de la lente
    sol = lente.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.004
    sol.offset = -1.0
    bpy.context.view_layer.objects.active = lente
    bpy.ops.object.modifier_apply(modifier="sol")
    out.append(marca(lente, "GoggleLens", "Head"))
    # montura (tubo redondeado) y espuma interior
    P, N, P2, N2 = [], [], [], []
    for t in range(140):
        th = 2 * math.pi * t / 140
        u, v = _superel(th)
        p, n = _punto_gafa(u * 1.02, v * 1.06, 0.001)
        P.append(p)
        N.append(n)
        q, n2 = _punto_gafa(u * 1.00, v * 1.03, -0.012)
        P2.append(q)
        N2.append(n2)
    fr = lazo_tubo("G_montura", P, N, 0.0085, 0.0070, lados=12)
    out.append(marca(fr, "GoggleFrame", "Head"))
    esp = lazo_tubo("G_espuma", P2, N2, 0.0075, 0.0080, lados=10)
    out.append(marca(esp, "Poles", "Head"))
    # puente de la nariz: placa sobre el hueco del centro inferior (marco)
    # cinta elastica por encima del casco
    c = HC_CASCO
    pts = []
    for i in range(0, 31):
        a = math.radians(72) + (2 * math.pi - 2 * math.radians(72)) * i / 30
        # trayectoria sobre el casco a media altura de la gafa, mas alta por detras
        pts.append(V(math.sin(a) * (HR_CASCO[0] + 0.010), c.y + math.cos(a) * (HR_CASCO[1] + 0.010), 1.232 + 0.012 * (1 - math.cos(a)) * 0.5))
    ex0, _ = _punto_gafa(-1.0, 0.0, 0.0)
    ex1, _ = _punto_gafa(1.0, 0.0, 0.0)
    pts = [ex1 + V(0, -0.004, 0.0), ex1.lerp(pts[0], 0.5) + V(0.0, 0.002, 0.02)] + pts + [ex0.lerp(pts[-1], 0.5) + V(0.0, 0.002, 0.02), ex0 + V(0, -0.004, 0.0)]
    # la cinta nace en el extremo derecho de la gafa y rodea la cabeza
    cinta_g = barrido("G_cinta", pts, 0.021, 0.0035, expo=3.0, lados=12, seg=120, hint=(0, 0, 1), cap=0.3, tapas=(True, True))
    out.append(marca(cinta_g, "GoggleFrame", "Head"))
    return out


# ------------------------------------------------------------------ guantes y bastones

POLE_L = 0.76     # largo de bastón mostrado


def eje_baston(S):
    """Empuñadura (arriba) y punta (abajo) del bastón, a partir de la muñeca."""
    mu = hj("Hand" + S)
    sg = 1 if S == "L" else -1
    arriba = V(mu.x - 0.004 * sg, mu.y + 0.012, mu.z + 0.03)
    punta = V(0.381 * sg, 0.117, 0.077)
    d = (punta - arriba)
    # la empuñadura va por la misma recta; se acorta a la longitud del bastón existente
    return arriba, punta, d.normalized()


def guante(S):
    sg = 1 if S == "L" else -1
    mu = hj("Hand" + S)
    a0, tip, d = eje_baston(S)
    g0 = a0 - d * 0.045   # centro del puño sobre el bastón
    # base del puño: ejes d (arriba-abajo del puño), f (adelante), l (lateral)
    up = -d
    f = V(0, 1, 0)
    f = (f - up * f.dot(up)).normalized()
    l = f.cross(up).normalized()
    out = []
    piezas = []
    # palma / dorso
    palma = barrido("g_palma", [g0 - up * 0.02 - f * 0.012, g0 + up * 0.03 - f * 0.008], [0.050, 0.047], [0.026, 0.026],
                    expo=2.6, lados=36, seg=8, hint=tuple(l), cap=0.9)
    piezas.append(palma)
    # puño: cuatro dedos que rodean la empuñadura por delante
    for i in range(4):
        t = (i - 1.5) / 1.5
        base = g0 + up * (0.022 - 0.0155 * i) + f * 0.020
        # el dedo sale del nudillo, rodea la empuñadura y vuelve a la palma
        z0 = base + f * 0.0 - l * (0.0 * t)
        c_ = g0 + up * (0.034 - 0.0165 * i)
        pts = [c_ - f * 0.005 + l * 0.040 * sg, c_ + f * 0.034 + l * 0.034 * sg, c_ + f * 0.040 - l * 0.005 * sg,
               c_ + f * 0.008 - l * 0.040 * sg]
        r = 0.0092 - 0.0006 * abs(t)
        dedo = barrido("g_dedo", pts, [r * 1.05, r * 1.1, r, r * 0.9], [r, r * 1.05, r * 0.95, r * 0.85], expo=2.2,
                       lados=18, seg=22, hint=tuple(up), cap=0.8)
        piezas.append(dedo)
    # pulgar sobre la empuñadura
    pg = [g0 + up * 0.035 + l * 0.040 * sg + f * 0.005, g0 + up * 0.055 + l * 0.028 * sg + f * 0.030,
          g0 + up * 0.050 - l * 0.005 * sg + f * 0.045]
    piezas.append(barrido("g_pulgar", pg, [0.0115, 0.0105, 0.0090], [0.0105, 0.0100, 0.0090], lados=18, seg=16, hint=tuple(l), cap=0.8))
    cuerpo = fundir("GL_" + S, piezas, voxel=0.0032, suavizar=4)
    # acolchado en el dorso (almohadilla de nudillos) y puño largo
    out.append(marca(cuerpo, "Gloves", "Hand" + S))
    sup = Superficie(cuerpo)
    # puño: muñequera de tela sobre la manga
    cu = barrido("g_puno", [mu - d * 0.0 - V(0, 0.03, 0.0) * 0.5 + V(0, -0.005, 0.0), g0 + up * 0.012 - f * 0.01],
                 [0.054, 0.053], [0.048, 0.050], expo=2.3, lados=32, seg=10, hint=tuple(l), tapas=(False, False))
    out.append(marca(cu, "Gloves", "Hand" + S))
    # costuras de los dedos y nudillos (cintas)
    for i in range(4):
        pass
    return out


def baston(S):
    sg = 1 if S == "L" else -1
    a0, tip, d = eje_baston(S)
    out = []
    # eje con ligera conicidad
    top = a0 - d * 0.02
    sh = barrido("b_eje", [top, tip + d * 0.0], [0.0075, 0.0058], [0.0075, 0.0058], lados=20, seg=30, hint=(1, 0, 0), cap=0.6,
                 tapas=(True, True))
    out.append(marca(sh, "Poles", "Hand" + S))
    # empuñadura moldeada
    g0, g1 = a0 - d * 0.075, a0 + d * 0.06
    gr = barrido("b_grip", [g0 - d * 0.0, g0 + (g1 - g0) * 0.3, g0 + (g1 - g0) * 0.7, g1],
                 [0.0205, 0.0180, 0.0170, 0.0145], [0.0205, 0.0180, 0.0170, 0.0145], expo=2.2, lados=28, seg=24, hint=(1, 0, 0), cap=0.5)
    out.append(marca(gr, "Poles", "Hand" + S))
    # dragonera: lazo de cinta
    lz = barrido("b_dragonera", [a0 - d * 0.01 + V(0, 0, 0.03), a0 + V(-0.03 * sg, -0.05, 0.05), a0 + V(-0.045 * sg, -0.07, -0.02),
                                 a0 + V(0.03 * sg, -0.04, -0.06), a0 + V(0.02 * sg, 0.0, -0.01)], [0.0075] * 5, [0.0016] * 5,
                 expo=3.0, lados=10, seg=30, hint=(0, 0, 1), cap=0.3)
    out.append(marca(lz, "Gloves", "Hand" + S))
    # rosetón: disco plano con cono y aros
    b0 = tip - d * 0.060
    cn = cilindro_biselado("b_roseta", b0, b0 + d * 0.015, 0.046, 0.012, lados=40, bisel=0.001)
    out.append(marca(cn, "Poles", "Hand" + S))
    ar = anillo_toro("b_aro", b0 + d * 0.008, tuple(d), 0.046, 0.0045, seg=48, lados=8)
    out.append(marca(ar, "Poles", "Hand" + S))
    # cuatro radios del rosetón
    for q in range(4):
        a = math.pi / 2 * q + 0.4
        q_ = d.to_track_quat("Z", "Y").to_matrix()
        dirr = q_ @ V(math.cos(a), math.sin(a), 0)
        r = cilindro_biselado("b_radio", b0 + d * 0.006, b0 + d * 0.006 + dirr * 0.044, 0.0022, 0.0018, lados=8, bisel=0)
        out.append(marca(r, "Poles", "Hand" + S))
    punta = cilindro_biselado("b_punta", tip + d * 0.03, tip - d * 0.012, 0.0062, 0.0013, lados=16, bisel=0)
    out.append(marca(punta, "Poles", "Hand" + S))
    return out


# ------------------------------------------------------------------ botas

def bota(S):
    sg = 1 if S == "L" else -1
    an = hj("Foot" + S)
    x = 0.125 * sg
    out = []
    z0 = 0.056
    pies = barrido("bo_pie", [V(x, -0.052, z0 + 0.04), V(x, 0.02, z0 + 0.048), V(x, 0.11, z0 + 0.040), V(x, 0.2, z0 + 0.026),
                              V(x, 0.232, z0 + 0.020)],
                   [0.050, 0.058, 0.060, 0.054, 0.040], [0.040, 0.046, 0.044, 0.030, 0.020], expo=2.7, lados=44, seg=40,
                   hint=(1, 0, 0), cap=0.9)
    caña = barrido("bo_cana", [V(x, 0.0, z0 + 0.06), V(x, 0.028, z0 + 0.12), V(x, 0.055, z0 + 0.2), V(x, 0.065, z0 + 0.235)],
                   [0.054, 0.056, 0.058, 0.060], [0.056, 0.058, 0.060, 0.062], expo=2.4, lados=44, seg=30, hint=(1, 0, 0),
                   tapas=(False, True), cap=0.2)
    lengua = barrido("bo_lengua", [V(x, 0.095, z0 + 0.052), V(x, 0.098, z0 + 0.12), V(x, 0.11, z0 + 0.19)], [0.028, 0.036, 0.040],
                     [0.016, 0.018, 0.016], expo=2.5, lados=24, seg=14, hint=(1, 0, 0), cap=0.5)
    cuerpo = fundir("BO_" + S, [pies, caña], voxel=0.0044, suavizar=5)

    def f(co, nrm, i):
        h = 0.0
        # nervio de la carcasa y arruga de flexión en el empeine
        if 0.14 < co.z - 0.0 < 0.2 and abs(co.x - x) < 0.065:
            h += 0.0014 * math.sin(co.z * 220)
        h += 0.0007 * ruido(co, 40, 4.0, 2)
        return h
    desplazar(cuerpo, f)
    sup = Superficie(cuerpo)
    # la caña sigue a la espinilla: se parte la carcasa a la altura del tobillo con un solape de 2 cm
    def _mitad(nom, zmin, zmax):
        bm = bmesh.new()
        bm.from_mesh(cuerpo.data)
        malo = [f for f in bm.faces if not (zmin <= f.calc_center_median().z <= zmax)]
        bmesh.ops.delete(bm, geom=malo, context="FACES")
        bm.verts.ensure_lookup_table()
        sob = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=sob, context="VERTS")
        me = bpy.data.meshes.new(nom)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(nom, me)
        bpy.context.collection.objects.link(ob)
        return ob
    bajo = _mitad("BO_bajo_" + S, -1.0, 0.16)
    alto = _mitad("BO_alto_" + S, 0.14, 2.0)
    out.append(marca(bajo, "Boots", "Foot" + S))
    out.append(marca(alto, "Boots", "Shin" + S))
    # suela con tacos
    suela = barrido("bo_suela", [V(x, -0.062, 0.043), V(x, 0.07, 0.044), V(x, 0.236, 0.047)], [0.057, 0.064, 0.048],
                    [0.010, 0.011, 0.009], expo=3.0, lados=34, seg=30, hint=(1, 0, 0), cap=0.3)
    out.append(marca(suela, "Poles", "Foot" + S))
    # solapa del empeine que se superpone, lengueta y puntera de goma con aristas marcadas
    for nm_, c_, dn_, up_, an_, al_, mt_, gr_ in (
            ("bo_puntera", V(x, 0.222, 0.085), V(0, 0.8, 0.5), V(0, 0, 1), 0.078, 0.040, "Poles", 0.0045),):
        pq = parche(sup, c_, dn_, up_, an_, al_, grosor=gr_, borde=0.004, borde_alto=0.0035, expo=4.0, nombre=nm_, n=20)
        if pq is not None:
            out.append(marca(pq, mt_, "Foot" + S))
    # tacos de la suela
    for yy, ll in ((-0.056, 0.040), (0.222, 0.040)):
        out.append(marca(caja_biselada("bo_taco", V(x, yy, 0.036), (0.066, ll, 0.016), bisel=0.004), "Poles", "Foot" + S))
    # hebillas rigidas: base atornillada, palanca con bisel (Trim) y escalera dentada en el lado opuesto
    defs = [("emp", 0.058), ("emp", 0.120), ("can", 0.150), ("can", 0.205)]
    for kd, v in defs:
        HB = "Shin" + S if kd == "can" else "Foot" + S
        pp = []
        for q in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0):
            if kd == "emp":
                loc, nr = sup.rayo(V(x + q * 0.056, v, 0.5), V(0, 0, -1), 0.8)
            else:
                loc, nr = sup.rayo(V(x + q * 0.056, 0.40, v), V(0, -1, 0), 0.8)
            if loc is not None:
                pp.append(loc)
        if len(pp) < 4:
            continue
        pl, pe = (pp[-1], pp[0]) if sg > 0 else (pp[0], pp[-1])     # palanca en el lado de fuera, escalera dentro
        dire = (pe - pl).normalized()
        nl = sup.cercano(pl)[1]
        ne = sup.cercano(pe)[1]
        # base de la palanca + palanca + dos tornillos
        out.append(marca(caja_biselada("bo_base", pl + nl * 0.003, (0.030, 0.026, 0.008) if kd == "emp" else (0.026, 0.030, 0.008), bisel=0.003), "Poles", HB))
        pal = caja_biselada("bo_palanca", pl + nl * 0.010 + dire * 0.014, (0.046, 0.020, 0.008) if kd == "emp" else (0.020, 0.046, 0.008), bisel=0.0035)
        out.append(marca(pal, "Trim", HB))
        for dd_ in (-0.009, 0.009):
            out.append(marca(cilindro_biselado("bo_tornillo", pl + nl * 0.007 + V(0, dd_, 0) * (1 if kd == "emp" else 0) + V(0, 0, dd_) * (0 if kd == "emp" else 1), pl + nl * 0.0105 + V(0, dd_, 0) * (1 if kd == "emp" else 0) + V(0, 0, dd_) * (0 if kd == "emp" else 1), 0.0035, lados=10, bisel=0.0006), "Poles", HB))
        # escalera: base + 5 dientes
        out.append(marca(caja_biselada("bo_base_esc", pe + ne * 0.003, (0.030, 0.034, 0.008) if kd == "emp" else (0.034, 0.030, 0.008), bisel=0.003), "Poles", HB))
        for i in range(5):
            cdi = pe + ne * 0.0095 + dire * (-0.012 + 0.0065 * i) * (-1)
            tam = (0.024, 0.0035, 0.005) if kd == "emp" else (0.0035, 0.024, 0.005)
            out.append(marca(caja_biselada("bo_diente", cdi, tam, bisel=0.001, seg=1), "Poles", HB))
        # arco de union: alambre fino sobre la bota
        arc = cinta(sup, pp, 0.007, 0.004, nombre="bo_alambre", paso=0.004, offset=0.0014, expo=2.0)
        out.append(marca(arc, "Poles", HB))
    # power strap: banda plana con velcro en la parte de arriba
    ps = anillo_toro("bo_power", V(x, 0.066, z0 + 0.232), (0, 0, 1), 0.0635, 0.0036, seg=56, lados=8, achatar=8.5)
    out.append(marca(ps, "Trim", "Shin" + S))
    out.append(marca(caja_biselada("bo_velcro", V(x, 0.066 + 0.0675, z0 + 0.232), (0.050, 0.006, 0.026), bisel=0.002), "Poles", "Shin" + S))
    pn = cinta(sup, [V(x + math.sin(a) * 0.062, 0.066 + math.cos(a) * 0.062, z0 + 0.254) for a in
                     [i * math.pi * 2 / 40 for i in range(41)]], 0.012, 0.004, nombre="bo_borde", paso=0.006, cerrada=True)
    out.append(marca(pn, "Poles", "Shin" + S))
    # fijaciones: tope delantero y talonera sobre la suela
    ft = caja_biselada("bi_punta", V(x, 0.252, 0.044), (0.066, 0.034, 0.026), bisel=0.006)
    out.append(marca(ft, "Poles", "Foot" + S))
    fh = caja_biselada("bi_talon", V(x, -0.085, 0.052), (0.066, 0.036, 0.040), bisel=0.007)
    out.append(marca(fh, "Poles", "Foot" + S))
    bpy.data.objects.remove(cuerpo, do_unlink=True)
    return out


# ------------------------------------------------------------------ esquís

def _esqui_forma(nombre, largo, ancho, grosor, seg, lados):
    ob = k.esqui(nombre, largo=largo, ancho=ancho, grosor=grosor, seg=seg, lados=lados)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        v.co = V(v.co.x, v.co.z, v.co.y)       # largo a lo largo de +Y, curvatura hacia +Z
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def esqui(S):
    sg = 1 if S == "L" else -1
    x = 0.125 * sg
    ob = _esqui_forma("ES_" + S, 1.33, 0.084, 0.020, 150, 28)
    ob.location = (x, -0.516, 0.010)
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.location = (0, 0, 0)
    ob.data.update()
    # nervio y madera del canto: pequeñas ondulaciones
    desplazar(ob, lambda co, n, i: 0.0004 * ruido(co, 18, 5.0, 2))
    out = [marca(ob, "SkiNavy", "Foot" + S)]
    # franja de color (tintable por separado) sobre la cubierta
    sup = Superficie(ob)
    ruta = [V(x, y, 0.5) for y in [-0.36 + i * 0.01 for i in range(0, 92)]]
    fr = cinta(sup, ruta, 0.012, 0.0006, nombre="ES_franja", paso=0.005, offset=0.0, hundir=0.0003)
    out.append(marca(fr, "SkiOrange", "Foot" + S))
    for t_, (y0, y1) in enumerate(((-0.40, -0.25), (0.45, 0.62))):
        pass
    return out


# ------------------------------------------------------------------ montaje de todo el equipo

def todo_el_equipo():
    obs = []
    cab = cabeza()
    obs.append(cab)
    cas = casco()
    obs += cas
    obs += gafas(cas[0])
    for S in "LR":
        obs += guante(S)
        obs += baston(S)
        obs += bota(S)
        obs += esqui(S)
    return obs


# ------------------------------------------------------------------ detalles de la ropa (costuras, cremallera, bolsillos, punos, cuello)

def _ray_pts(sup, orig_dir_list):
    out = []
    for o, d in orig_dir_list:
        loc, nr = sup.rayo(V(o), V(d), 1.5)
        if loc is not None:
            out.append(loc)
    return out


def detalles_ropa(jacket, pants):
    """Piezas que se suman a chaqueta y pantalon: pespuntes, cremallera con dientes y tirador, bolsillos con solapa,
    punos con elastico y cuello enrollado. Van como piezas flexibles (los pesos salen de la malla vieja)."""
    out = []
    sj = Superficie(jacket)
    sp = Superficie(pants)
    # --- cremallera central: cinta + dientes + tirador
    zs = [0.645 + 0.0125 * i for i in range(33)]               # del dobladillo al cuello
    cen = _ray_pts(sj, [((0, 0.6, z), (0, -1, 0)) for z in zs])
    if len(cen) > 10:
        out.append(marca(cinta(sj, cen, 0.014, 0.0028, nombre="z_cinta", paso=0.004, offset=0.0004, expo=3.0), "Poles"))
        for i, p in enumerate(remuestrear_(cen, 0.0085)):
            nr = sj.cercano(p)[1]
            out.append(marca(caja_biselada("z_diente", p + nr * 0.0042, (0.0075 if i % 2 else 0.005, 0.0035, 0.0045), bisel=0.0007, seg=1), "Trim"))
        top = cen[-1]
        nr = sj.cercano(top)[1]
        out.append(marca(caja_biselada("z_tirador", top + nr * 0.008 + V(0, 0, -0.010), (0.011, 0.004, 0.022), bisel=0.0018), "Poles"))
        out.append(marca(caja_biselada("z_tirador2", top + nr * 0.0095 + V(0, 0, -0.026), (0.008, 0.003, 0.016), bisel=0.0015), "Trim"))
    # --- bolsillos con solapa en el pecho (solapa) y la cadera
    for sg in (-1, 1):
        for cz, an, al in ((0.935, 0.074, 0.048), (0.745, 0.105, 0.082)):
            c = V(0.085 * sg if cz > 0.9 else 0.100 * sg, 0.18, cz)
            loc, nr = sj.rayo(c, V(0, -1, 0), 0.6)
            if loc is None:
                continue
            pq = parche(sj, loc, V(0, 1, 0.12), V(0, 0, 1), an, al, grosor=0.0045, borde=0.0035, borde_alto=0.003, expo=3.0,
                        nombre="bolsillo", n=16)
            if pq is not None:
                out.append(marca(pq, "Shirt"))
            # cierre del bolsillo: linea oscura (cremallera de la boca) justo bajo la solapa
            lp = [loc + V(an * 0.5 * t, 0, al * 0.5 + 0.0) for t in (-1, -0.5, 0, 0.5, 1)]
            lp = _ray_pts(sj, [((p.x, 0.6, p.z), (0, -1, 0)) for p in lp])
            if len(lp) >= 4:
                out.append(marca(cinta(sj, lp, 0.004, 0.0022, nombre="bolsillo_zip", paso=0.004, offset=0.0006), "Poles"))
    # --- pespuntes: hombros y costados (chaqueta), costado del pantalon
    for sg in (-1, 1):
        hom = _ray_pts(sj, [((sg * (0.06 + 0.026 * i), 0.07 + 0.001 * i, 1.4), (0, 0, -1)) for i in range(7)])
        if len(hom) > 4:
            out.append(marca(cinta(sj, hom, 0.005, 0.0016, nombre="s_hombro", paso=0.004, offset=0.0003), "Pants"))
        cos = _ray_pts(sj, [((sg * 0.5, 0.012 + 0.065 * (z - 0.62) , 0.64 + 0.0225 * i), (-sg, 0, 0)) for i, z in
                            [(i, 0.64 + 0.0225 * i) for i in range(16)]])
        if len(cos) > 6:
            out.append(marca(cinta(sj, cos, 0.005, 0.0016, nombre="s_costado", paso=0.004, offset=0.0003), "Pants"))
        hip, kn, an_ = [hj(n + ("L" if sg > 0 else "R")) for n in ("Thigh", "Shin", "Foot")]
        pts = []
        for t in [i / 14 for i in range(15)]:
            q = hip.lerp(kn, t) if t < 0.5 else kn.lerp(an_, (t - 0.5) * 2 * 0.62)
            pts.append((V(q.x + sg * 0.4, q.y, q.z + (0.05 if t < 0.1 else 0)), V(-sg, 0, 0)))
        pc = _ray_pts(sp, pts)
        if len(pc) > 6:
            out.append(marca(cinta(sp, pc, 0.005, 0.0016, nombre="s_pantalon", paso=0.004, offset=0.0003), "Trim"))
    # --- punos con elastico
    for S in "LR":
        el, mu = hj("Forearm" + S), hj("Hand" + S)
        ax = (mu - el).normalized()
        for fr, rd in ((0.93, 0.0500), (0.99, 0.0485)):
            out.append(marca(anillo_toro("pu%s" % S, el.lerp(mu, fr) + V(0, 0.004, 0), ax, rd, 0.0052, seg=40, lados=8, achatar=1.8), "Trim" if fr < 0.95 else "Pants"))
    # --- cuello alto con borde enrollado
    out.append(marca(anillo_toro("cuello_borde", V(0, 0.082, 1.106), V(0, 0.10, 1), 0.086, 0.0125, seg=48, lados=10, achatar=1.0), "Pants"))
    return out


def remuestrear_(pts, paso):
    from ev2_lib import remuestrear
    return remuestrear(pts, paso)
