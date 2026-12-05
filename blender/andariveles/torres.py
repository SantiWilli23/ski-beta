"""Torres de andarivel modulares (silla fija, desembragable, góndola y percha) para Ski Beta.

Espacio del juego: x a lo ancho, y arriba, z a lo largo del cable. Módulos (cada uno con su origen):
  base     zapata de hormigón, placa, pernos de anclaje, nieve        origen: nivel del terreno
  mast     mástil troncocónico de altura 1 (el juego lo estira en Y)    origen: pie (y=0), radio 0,30 -> 0,215
  flange   brida atornillada (se escala uniforme, nunca se estira)      origen: plano de unión
  pad      funda acolchada de protección (2,4 m)                         origen: pie
  ladder   módulo de escalera con jaula, 3 m                             origen: pie, z=0,42
  head_fix / head_det / head_gon   cabezal: cruceta, balancines con 4/6/8 poleas, pasarela, placa   origen: nivel del cable
  head_p / head_pa  cabezal de percha (con un brazo; pa = torre de ángulo con dos postes)
Cada módulo tiene versión lejana `<nombre>_lo`. Nodo: <módulo>__<tipo> (metal, dark, conc, snow, paint, plate).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas import Grupo as _Grupo, k  # noqa: E402


class Grupo(_Grupo):
    """Como Grupo, pero con el bisel de las cajas pequeñas en un solo segmento (presupuesto de polígonos)."""

    def caja(self, c, s, rot=(0, 0, 0), bis=0.008, seg=2):
        super().caja(c, s, rot, bis, 1 if bis < 0.03 else seg)

    def cil(self, c, r, h, eje="y", lados=16, r2=None, bis=0.004, rot=(0, 0, 0), seg=1):
        super().cil(c, r, h, eje, lados, r2, 0.0 if r < 0.06 else bis, rot, 1)

    def extruir(self, poly, grosor, c=(0, 0, 0), rot=(0, 0, 0), bis=0.006, seg=2):
        super().extruir(poly, grosor, c, rot, 0.0 if grosor < 0.035 else bis, 1)


PLATO = 0.525          # y de la cara superior de la placa base (mástil arranca aquí)
R0, R1 = 0.30, 0.215   # radios del mástil
PERNOS = [True]
YB = -1.2              # plano de la brida superior respecto al cable
ESC = {"fixed": 1.0, "gondola": 1.15, "detach": 1.3, "percha": 0.57}


def fin(gs, pref, ruido=0.0, sem=0):
    out = []
    for i, g in enumerate(gs):
        if g.bm.verts:
            ob = g.objeto("GEO", ruido=ruido, semilla=sem + i)
            ob.name = f"{pref}__{g.nombre}"
            out.append(ob)
    return out


def hexa(g, c, r, h, eje="y", lados=6):
    g.cil(c, r, h, eje, lados, bis=0.0)


def tornillo(g, c, r, arriba=True, det=True):
    """Arandela + cabeza hexagonal (arriba) o tuerca (abajo)."""
    s = 1 if arriba else -1
    if not det:
        hexa(g, (c[0], c[1] + s * r * 0.5, c[2]), r, r, "y")
        return
    g.cil((c[0], c[1] + s * r * 0.15, c[2]), r * 1.6, r * 0.3, "y", 12, bis=0.0)
    hexa(g, (c[0], c[1] + s * r * 0.8, c[2]), r, r * 1.0)


def estadio(zs, r, ear=0.0, n=8):
    """Contorno (z, y) de una placa con ojos redondos de radio r en las z dadas (y=0), más oreja inferior."""
    pts = []
    z0, z1 = min(zs), max(zs)
    for i in range(n + 1):
        a = math.pi / 2 - math.pi * i / n   # lado z1: de arriba a abajo
        pts.append((z1 + r * math.cos(a), r * math.sin(a)))
    if ear:
        zc = (z0 + z1) / 2
        pts += [(zc + 0.07, -r), (zc + 0.05, -r - ear), (zc - 0.05, -r - ear), (zc - 0.07, -r)]
    for i in range(n + 1):
        a = -math.pi / 2 - math.pi * i / n
        pts.append((z0 + r * math.cos(a), r * math.sin(a)))
    return pts


def placa_yz(g, pts, grosor, x, ycen=0.0, bis=0.003):
    """Placa en el plano y-z (espesor en x). pts = [(z, y)]."""
    g.extruir([(-z, y) for z, y in pts], grosor, c=(x, ycen, 0), rot=(0, 90, 0), bis=bis, seg=1)


def rueda(me, da, c, r=0.2, an=0.11, det=True):
    """Polea de cable con garganta de goma, alma de acero, buje y tornillos. Eje X."""
    hw = an / 2
    lados = (20 if PERNOS[0] else 14) if det else 8
    pf = [(r * 0.70, -hw), (r, -hw * 0.7), (r, -hw * 0.4), (r * 0.8, -hw * 0.08), (r * 0.8, hw * 0.08), (r, hw * 0.4), (r, hw * 0.7), (r * 0.70, hw)]
    if not det:
        pf = [(r * 0.7, -hw), (r, -hw * 0.6), (r * 0.8, 0), (r, hw * 0.6), (r * 0.7, hw)]
    da.revol(pf, c=c, eje="x", lados=lados)
    me.revol([(r * 0.2, -hw * 0.55), (r * 0.74, -hw * 0.55), (r * 0.74, hw * 0.55), (r * 0.2, hw * 0.55)], c=c, eje="x", lados=14 if det else 8)
    if det:
        me.cil(c, r * 0.27, an * 1.3, "x", 12, bis=0.002, seg=1)
    if det and PERNOS[0]:
        for s in (-1, 1):
            for i in range(5):
                a = 2 * math.pi * i / 5
                hexa(me, (c[0] + s * hw * 0.62, c[1] + r * 0.5 * math.cos(a), c[2] + r * 0.5 * math.sin(a)), 0.009, 0.012, "x")


def bogie(me, da, g, zc, det=True, nrueda=2, paso=0.44, r=0.2, yr=-0.2, an=0.11):
    """Balancín pequeño: dos chapas laterales, ruedas, ejes con tuercas, perno de pivote y guardacable."""
    zs = [zc + paso * (i - (nrueda - 1) / 2) for i in range(nrueda)]
    for sx in (-1, 1):
        placa_yz(me, [(z, y + yr) for z, y in estadio(zs, 0.115, 0.1, 8 if det else 4)], 0.016, g + sx * 0.07, bis=0.002)
    for z in zs:
        rueda(me, da, (g, yr, z), r, an, det)
        me.cil((g, yr, z), 0.019, 0.2, "x", 10 if det else 6, bis=0.001)
        if det:
            for sx in (-1, 1):
                hexa(me, (g + sx * 0.108, yr, z), 0.026, 0.02, "x")
    me.cil((g, yr - 0.215, zc), 0.024, 0.19, "x", 12 if det else 6, bis=0.002)
    # guardacable: U invertida sobre el cable
    me.ruta([(g - 0.1, yr + 0.1, zc), (g - 0.1, yr + 0.3, zc), (g + 0.1, yr + 0.3, zc), (g + 0.1, yr + 0.1, zc)], 0.009, 8 if det else 5, curva=0.05)


def reja(me, x0, x1, z0, z1, y, det=True, paso=0.065, hueco=None):
    """Rejilla de pasarela: pletinas a lo largo de x y travesaños; `hueco` = (xa, xb, za) quita el trozo del hueco de la escalera."""
    z = z0 + paso / 2
    while z < z1:
        if hueco and z > hueco[2]:
            for a, b in ((x0, -hueco[1]), (hueco[1], x1)):
                me.caja(((a + b) / 2, y, z), (b - a, 0.03, 0.022), bis=0.004, seg=1)
        else:
            me.caja(((x0 + x1) / 2, y, z), (x1 - x0, 0.03, 0.022), bis=0.004, seg=1)
        z += paso
    n = max(2, int((x1 - x0) / 0.9) + 1)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        me.caja((x, y - 0.045, (z0 + z1) / 2), (0.04, 0.06, z1 - z0), bis=0.006, seg=1)


# ------------------------------------------------------------------ base
def base(det=True, pref="base"):
    rnd = random.Random(4)
    co, me, sn = Grupo("conc", "conc", det), Grupo("metal", "metal", det), Grupo("snow", "snow", det)
    P = 0.80
    co.caja((0, -0.575, 0), (2 * P, 2.05, 2 * P), bis=0.04, seg=3 if det else 1)
    co.caja((0, 0.462, 0), (2 * P - 0.12, 0.026, 2 * P - 0.12), bis=0.008, seg=1)   # lechada
    if det:
        for y in (0.08, 0.26):           # marcas de encofrado
            for s in (-1, 1):
                co.caja((s * (P + 0.002), y, 0), (0.008, 0.016, 2 * P - 0.12), bis=0.003, seg=1)
                co.caja((0, y, s * (P + 0.002)), (2 * P - 0.12, 0.016, 0.008), bis=0.003, seg=1)
        for sx in (-1, 1):                # agujeros de tensor
            for sz in (-1, 1):
                for y in (0.17,):
                    co.cil((sx * (P + 0.003), y, sz * 0.45), 0.022, 0.012, "x", 10, bis=0.0)
    me.caja((0, 0.50, 0), (1.0, 0.05, 1.0), bis=0.014, seg=2)
    for sx in (-1, 0, 1):
        for sz in (-1, 0, 1):
            if sx == 0 and sz == 0:
                continue
            x, z = sx * 0.40, sz * 0.40
            me.cil((x, 0.60, z), 0.019, 0.25, "y", 10 if det else 6, bis=0.001)
            if det:
                tornillo(me, (x, 0.525, z), 0.026)
                tornillo(me, (x, 0.58, z), 0.026)
    for i in range(8):                    # cartelas
        a = 2 * math.pi * i / 8 + math.pi / 8
        me.extruir([(0.27, 0), (0.50, 0), (0.27, 0.42)], 0.03, c=(0, 0.525, 0), rot=(0, -math.degrees(a), 0), bis=0.004, seg=1)
    me.revol([(0.295, 0.0), (0.350, 0.0), (0.30, 0.05), (0.295, 0.05)], c=(0, 0.525, 0), lados=28 if det else 10)   # cordón de soldadura
    # montículo de nieve junto al pedestal (ligeramente descolgado en el borde para no flotar en pendiente)
    n = 30 if det else 10
    bm = sn.bm
    grid = []
    for i in range(n + 1):
        row = []
        for j in range(n + 1):
            x, z = -1.6 + 3.2 * i / n, -1.6 + 3.2 * j / n
            d = max(abs(x), abs(z))
            if d < P - 0.02:
                row.append(None)
                continue
            t = min(1.0, (d - P) / 0.62)
            h = (0.20 + 0.20 * max(0.0, x / 1.6)) * (1 - t) ** 1.4 - 0.5 * t ** 2
            h += 0.05 * noise.fractal(Vector((x * 1.7, 3.1, z * 1.7)), 1.0, 2.0, 3) * (1 - t)
            row.append(bm.verts.new((x, h, z)))
        grid.append(row)
    for i in range(n):
        for j in range(n):
            q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
            if all(q):
                bm.faces.new(q[::-1])
    for sx in (-1, 1):                    # nieve en las esquinas de la placa
        for sz in (-1, 1):
            sn.esfera((sx * 0.42, 0.535, sz * 0.42), 0.1, s=(1.0, 0.32, 1.0), sub=2)
    return fin([co, me, sn], pref, 0.0)


# ------------------------------------------------------------------ mástil, brida, funda, escalera
def mast(det=True, pref="mast"):
    me = Grupo("metal", "metal", det)
    me.revol([(R0, 0.0), (R1, 1.0)], lados=26 if det else 10)
    if det:
        me.ruta([(0, 0.0, -R0 - 0.002), (0, 1.0, -R1 - 0.002)], 0.008, 6, curva=0.0)   # soldadura longitudinal
    return fin([me], pref)


def flange(det=True, pref="flange"):
    me = Grupo("metal", "metal", det)
    rr, Ro = 0.25, 0.335
    me.cil((0, -0.018, 0), Ro, 0.036, "y", 28 if det else 12, bis=0.005 if det else 0)
    me.cil((0, 0.018, 0), Ro, 0.036, "y", 28 if det else 12, bis=0.005 if det else 0)
    me.revol([(rr, 0.036), (rr + 0.045, 0.036), (rr, 0.07)], lados=24 if det else 10)
    me.revol([(rr, -0.07), (rr + 0.045, -0.036), (rr, -0.036)][::-1], lados=24 if det else 10)
    if det:
        for i in range(12):
            a = 2 * math.pi * i / 12
            x, z = 0.295 * math.cos(a), 0.295 * math.sin(a)
            tornillo(me, (x, 0.036, z), 0.014, True)
            tornillo(me, (x, -0.036, z), 0.014, False)
        for i in range(8):
            a = 2 * math.pi * i / 8 + math.pi / 8
            me.extruir([(0.25, 0.036), (0.31, 0.036), (0.25, 0.20)], 0.02, c=(0, 0, 0), rot=(0, -math.degrees(a), 0), bis=0.003, seg=1)
    return fin([me], pref)


def pad(det=True, pref="pad"):
    pa = Grupo("paint", "paint", det)
    r = 0.37
    pf = [(r - 0.02, 0.0), (r, 0.03), (r + 0.01, 0.12)]
    for i in range(6):                     # cuerpo acolchado con nervios
        y = 0.12 + i * 0.36
        pf += [(r + 0.02, y + 0.14), (r + 0.005, y + 0.26), (r + 0.02, y + 0.36)]
    pf += [(r + 0.01, 2.36), (r - 0.03, 2.40)]
    pa.revol(pf if det else [(r, 0), (r + 0.02, 1.2), (r, 2.4)], lados=26 if det else 10)
    if det:
        for y in (0.06, 1.2, 2.34):        # correas
            pa.cil((0, y, 0), r + 0.032, 0.05, "y", 26, bis=0.005)
        pa.caja((0, 1.2, r + 0.03), (0.07, 2.2, 0.012), bis=0.003, seg=1)   # costura de velcro
    return fin([pa], pref, 0.001)


def escalera(det=True, pref="ladder", altura=3.0, jaula=True):
    me = Grupo("metal", "metal", det)
    zc = 0.42
    for sx in (-1, 1):
        me.caja((sx * 0.2, altura / 2, zc), (0.045, altura, 0.02), bis=0.004, seg=1)
    n = int(altura / 0.3)
    for i in range(n):
        me.cil((0, 0.15 + i * 0.3, zc), 0.013, 0.4, "x", 10 if det else 5, bis=0.0)
    for y in (0.5, altura - 0.5):
        for sx in (-1, 1):
            me.ruta([(sx * 0.2, y, zc), (sx * 0.2, y, 0.17)], 0.011, 8 if det else 4, curva=0.0)
    if jaula:
        R = 0.4
        for y in (0.35, 1.35, 2.35):
            pts = [(R * math.sin(a), y, zc + 0.05 + R * math.cos(a)) for a in [(-1.95 + 3.9 * i / 12) for i in range(13)]]
            me.ruta(pts, 0.011, 8 if det else 4, curva=0.0)
        if det:
            for a in (-1.4, -0.7, 0.0, 0.7, 1.4):
                me.caja((R * math.sin(a), altura / 2, zc + 0.05 + R * math.cos(a)), (0.03, altura, 0.008), rot=(0, math.degrees(a), 0), bis=0.002, seg=1)
    return fin([me], pref)


# ------------------------------------------------------------------ cabezales
def cabezal(g=1.95, nb=2, det=True, pref="head_fix"):
    PERNOS[0] = pref == "head_fix"
    if not det:
        return cabezal_lo(g, nb, pref)
    me, da, pl = Grupo("metal", "metal", det), Grupo("dark", "dark", det), Grupo("plate", "plate", det)
    W = 2 * g + 0.9
    # cuello y cruceta en doble T con rigidizadores
    me.revol([(0.215, -1.165), (0.235, -1.12), (0.30, -1.02), (0.30, -0.98)], lados=26 if det else 10)
    me.caja((0, -0.80, 0), (0.92, 0.58, 0.38), bis=0.05, seg=3 if det else 1)   # silla central
    me.caja((0, -0.83, 0), (W, 0.03, 0.05), bis=0.004, seg=1)                   # alma
    me.caja((0, -0.665, 0), (W - 0.06, 0.03, 0.30), bis=0.01, seg=1)            # ala superior
    me.caja((0, -0.995, 0), (W - 0.06, 0.03, 0.30), bis=0.01, seg=1)            # ala inferior
    if det:
        for i in range(-6, 7):
            x = i * (W / 2 - 0.2) / 6
            if abs(x) > 0.5:
                me.caja((x, -0.83, 0), (0.03, 0.30, 0.28), bis=0.003, seg=1)
        for sz in (-1, 1):
            for sx in (-1, 1):
                for y in (-0.62, -0.74, -0.86, -0.98):
                    tornillo(me, (sx * 0.38, y, sz * 0.19), 0.012, True, False)
            pl.caja((0, -0.78, sz * 0.205), (0.60, 0.40, 0.014), bis=0.012, seg=2)   # placa con el número
            for sx in (-1, 1):
                for sy in (-1, 1):
                    me.cil((sx * 0.27, -0.78 + sy * 0.17, sz * 0.213), 0.012, 0.01, "z", 8, bis=0.0)
    # cabezales de balancín
    for sx in (-1, 1):
        xg = sx * g
        for sz in (-1, 1):
            placa_yz(me, [(0.0, -0.64), (0.0, -0.40), (sz * 0.12, -0.36), (sz * 0.17, -0.5), (sz * 0.17, -0.64)], 0.02, xg + 0.065 * 1, bis=0.003)
            placa_yz(me, [(0.0, -0.64), (0.0, -0.40), (sz * 0.12, -0.36), (sz * 0.17, -0.5), (sz * 0.17, -0.64)], 0.02, xg - 0.065, bis=0.003)
        me.cil((xg, -0.5, 0), 0.03, 0.22, "x", 12 if det else 6, bis=0.002)
        L = (nb - 1) * 0.95
        me.caja((xg, -0.50, 0), (0.1, 0.09, L + 0.12), bis=0.012, seg=2)
        for i in range(nb):
            zc = -L / 2 + i * 0.95
            me.caja((xg, -0.465, zc), (0.1, 0.05, 0.14), bis=0.008, seg=1)
            bogie(me, da, xg, zc, det)
    # pasarela con barandilla (entre cables) y hueco de escalera
    xe = g - 0.45
    for sz in (-1, 1):
        z0, z1 = (0.12, 0.80) if sz > 0 else (-0.80, -0.12)
        reja(me, -xe, xe, z0, z1, -0.87, det, 0.07 if det else 0.14, hueco=(-xe, 0.3, 0.25) if sz > 0 else None)
        me.caja((0, -0.89, sz * 0.82), (2 * xe, 0.05, 0.05), bis=0.005, seg=1)
        me.caja((0, -0.84, sz * 0.78), (2 * xe, 0.10, 0.012), bis=0.002, seg=1)     # rodapié
        npost = max(3, int(2 * xe / 1.1) + 1)
        for i in range(npost):
            x = -xe + 2 * xe * i / (npost - 1)
            if sz > 0 and abs(x) < 0.4:
                continue
            me.cil((x, -0.35, sz * 0.8), 0.016, 1.0, "y", 8 if det else 4, bis=0.0)
        segs = [(-xe, xe)] if sz < 0 else [(-xe, -0.38), (0.38, xe)]
        for a, b in segs:
            for y in (0.13, -0.37):
                me.ruta([(a, y, sz * 0.8), (b, y, sz * 0.8)], 0.016, 8 if det else 4, curva=0.0)
    for sx in (-1, 1):
        for y in (0.13, -0.37):
            me.ruta([(sx * xe, y, -0.8), (sx * xe, y, 0.8)], 0.016, 8 if det else 4, curva=0.0)
        for z in (-0.8, 0.0, 0.8):
            me.cil((sx * xe, -0.35, z), 0.016, 1.0, "y", 8 if det else 4, bis=0.0)
    return fin([me, da, pl], pref, 0.0)


def cabezal_p(ang=False, det=True, pref="head_p"):
    PERNOS[0] = False
    if not det:
        return cabezal_p_lo(ang, pref)
    """Cabezal de teleski: un brazo con un balancín de 2 (3 en ángulo) rodillos por línea. El poste acaba en y=-0.6."""
    me, da, pl = Grupo("metal", "metal", det), Grupo("dark", "dark", det), Grupo("plate", "plate", det)
    g = 1.0
    sx0 = 0.5 if ang else 0.0
    for px in ([-sx0, sx0] if ang else [0.0]):
        me.revol([(0.12, -0.565), (0.14, -0.53), (0.17, -0.47)], c=(px, 0, 0), lados=16 if det else 8)
    me.caja((0, -0.40, 0), (1.5 if ang else 0.40, 0.30, 0.28), bis=0.03, seg=2)
    me.caja((0, -0.40, 0), (2 * g + 1.0, 0.07, 0.10), bis=0.012, seg=2)
    me.cil((0, -0.40, 0), 0.048, 2 * g + 1.04, "x", 14 if det else 6, bis=0.003)
    if det:
        for sx in (-1, 1):
            me.ruta([(sx * 0.2, -0.56, 0), (sx * (g - 0.15), -0.43, 0)], 0.022, 8, curva=0.0)
            for z in (-0.12, 0.12):
                tornillo(me, (sx * 0.12, -0.25, z), 0.013, True)
        pl.caja((0, -0.40, 0.145), (0.32, 0.2, 0.01), bis=0.008, seg=1)
    nr = 3 if ang else 2
    for sx in (-1, 1):
        xg = sx * g
        for dx in (-1, 1):
            placa_yz(me, [(-0.07, -0.43), (-0.07, -0.30), (0.07, -0.30), (0.07, -0.43)], 0.016, xg + dx * 0.05, bis=0.002)
        L = 0.3 * nr
        me.caja((xg, -0.265, 0), (0.07, 0.05, L + 0.1), bis=0.008, seg=1)
        for i in range(nr):
            zc = (i - (nr - 1) / 2) * 0.5 if nr == 3 else (-0.28 if i == 0 else 0.28)
            for dx in (-1, 1):
                placa_yz(me, [(z, y - 0.06) for z, y in estadio([zc], 0.1, 0.0, 6 if det else 4)], 0.012, xg + dx * 0.055, bis=0.0015)
            rueda(me, da, (xg, -0.1, zc), 0.1, 0.075, det)
            me.cil((xg, -0.1, zc), 0.012, 0.15, "x", 8, bis=0.0)
        me.ruta([(xg - 0.07, -0.02, 0), (xg - 0.07, 0.09, 0), (xg + 0.07, 0.09, 0), (xg + 0.07, -0.02, 0)], 0.007, 6 if det else 4, curva=0.03)
    return fin([me, da, pl], pref, 0.0)


def cabezal_lo(g, nb, pref):
    """Cabezal lejano: cruceta, balancines y pasarela como cajas."""
    me, da = Grupo("metal", "metal", False), Grupo("dark", "dark", False)
    W = 2 * g + 0.9
    me.cil((0, -1.08, 0), 0.26, 0.2, "y", 8, bis=0.0)
    me.caja((0, -0.80, 0), (W, 0.34, 0.34), bis=0.0, seg=1)
    L = (nb - 1) * 0.95 + 0.84
    for sx in (-1, 1):
        me.caja((sx * g, -0.40, 0), (0.12, 0.10, L), bis=0.0, seg=1)
        da.caja((sx * g, -0.2, 0), (0.11, 0.38, L - 0.1), bis=0.0, seg=1)
    for sz in (-1, 1):
        me.caja((0, -0.87, sz * 0.5), (2 * g - 0.9, 0.04, 0.7), bis=0.0, seg=1)
        me.caja((0, -0.37, sz * 0.8), (2 * g - 0.9, 1.0, 0.03), bis=0.0, seg=1)
    return fin([me, da], pref)


def cabezal_p_lo(ang, pref):
    me, da = Grupo("metal", "metal", False), Grupo("dark", "dark", False)
    me.caja((0, -0.40, 0), (3.0, 0.12, 0.15), bis=0.0, seg=1)
    for sx in (-1, 1):
        me.caja((sx, -0.27, 0), (0.1, 0.07, 1.2 if ang else 0.8), bis=0.0, seg=1)
        da.caja((sx, -0.1, 0), (0.08, 0.2, 1.1 if ang else 0.7), bis=0.0, seg=1)
    return fin([me, da], pref)


def arriostre(det=True, pref="brace"):
    me = Grupo("metal", "metal", det)
    for x0, x1 in ((-0.5, 0.5),):
        me.ruta([(x0, 0, 0), (x1, 0, 0)], 0.025, 8 if det else 4, curva=0.0)
        me.ruta([(x0, 0, 0), (x1, 0.55, 0)], 0.018, 8 if det else 4, curva=0.0)
        me.ruta([(x1, 0, 0), (x0, 0.55, 0)], 0.018, 8 if det else 4, curva=0.0)
        me.ruta([(x0, 0.55, 0), (x1, 0.55, 0)], 0.025, 8 if det else 4, curva=0.0)
    return fin([me], pref)


def todo(det=True):
    """Todos los módulos de alta y baja definición. Devuelve {nombre: [objetos]}."""
    m = {}
    for lo in (False, True):
        d = det and not lo
        s = "_lo" if lo else ""
        m["base" + s] = base(d, "base" + s)
        m["mast" + s] = mast(d, "mast" + s)
        m["flange" + s] = flange(d, "flange" + s)
        m["pad" + s] = pad(d, "pad" + s)
        m["ladder" + s] = escalera(d, "ladder" + s)
        m["pegs" + s] = escalera(d, "pegs" + s, jaula=False)
        m["head_fix" + s] = cabezal(1.95, 2, d, "head_fix" + s)
        m["head_det" + s] = cabezal(1.95, 3, d, "head_det" + s)
        m["head_gon" + s] = cabezal(2.4, 4, d, "head_gon" + s)
        m["head_p" + s] = cabezal_p(False, d, "head_p" + s)
        m["head_pa" + s] = cabezal_p(True, d, "head_pa" + s)
        m["brace" + s] = arriostre(d, "brace" + s)
    return m


def ensamblar(tipo="fixed", Hc=9.5, det=True, x0=0.0):
    """Monta una torre completa (para los renders de control; el juego hace lo mismo con instancias)."""
    import math as _m
    s = ESC[tipo]
    cab = {"fixed": "head_fix", "detach": "head_det", "gondola": "head_gon", "percha": "head_p"}[tipo]
    mods = todo(det)
    out = []

    def usa(nombre, y=0.0, sc=(1, 1, 1), x=0.0, z=0.0):
        for o in mods[nombre]:
            ob = o.copy()
            ob.data = o.data
            ob["kind"] = o["kind"]
            k._enlazar(ob, "GEO")
            ob.location = (x0 + x, -z, y)    # Blender: (x, -z, y)
            ob.scale = (sc[0], sc[2], sc[1])
            out.append(ob)
    usa("base", 0.0, (s, s, s))
    ym0 = PLATO * s
    hm = Hc + YB - ym0
    if tipo != "percha":
        usa("mast", ym0, (s, hm, s))
        usa("pad", ym0, (s, s, s))
        yy = Hc + YB
        while yy > ym0 + 2.6:
            usa("flange", yy, (s, s, s))
            yy -= 4.0
        usa("flange", Hc + YB, (s, s, s)) if False else None
        n = max(1, int((Hc + 0.19 - 2.2) // 3))
        for i in range(n):
            usa("ladder", Hc + 0.19 - 3.0 * (i + 1))
    else:
        usa("mast", ym0, (s, Hc - 0.6 - ym0, s))
    usa(cab, Hc)
    for ob in [o for v in mods.values() for o in v]:
        bpy.data.objects.remove(ob, do_unlink=True)
    return out
