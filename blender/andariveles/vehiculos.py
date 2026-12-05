"""Vehículos de andarivel (silla fija 2/3/4, desembragable acolchada, góndola, percha) en los 8 pasos.

blender -b --factory-startup -P vehiculos.py -- <salida> <porcentaje> <muestras> <modo 1..8|pasos|final>
Anclajes del juego: pinza en el origen, asiento a 3,0 m bajo el cable (CHAIR.seat), reposapiés 0,55 m más abajo
(CHAIR.foot), piso de la góndola a 2,8 m (GOND.floor). Mira hacia +z.
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas import Grupo, k  # noqa: E402

SEAT, FOOT = 3.0, 0.55


def _fin(gs, ruido=0.0006, sem=0, col="GEO", prefijo=""):
    out = []
    for i, g in enumerate(gs):
        if g.bm.verts:
            ob = g.objeto(col, ruido=ruido, semilla=sem + i)
            ob.name = f"{prefijo}{g.nombre}"
            out.append(ob)
    return out


# ---------------------------------------------------------------- silla (fija o desembragable)
def silla(plazas=4, desemb=False, detalle=True, pref="s"):
    W = plazas * 0.56 + 0.12
    h = W / 2
    rnd = random.Random(plazas * 7 + desemb)
    me, pa, da, fa = Grupo("metal", "metal"), Grupo("paint", "paint"), Grupo("dark", "dark"), Grupo("fabric", "fabric")
    SY = -SEAT
    # pinza
    if not desemb:
        da.caja((0, -0.045, 0), (0.15, 0.115, 0.34), bis=0.02, seg=3)
        da.caja((0, 0.045, 0), (0.17, 0.04, 0.30), bis=0.012, seg=3)
        me.caja((0, -0.125, 0), (0.11, 0.05, 0.26), bis=0.012, seg=2)
        if detalle:
            for sx in (-1, 1):
                for sz in (-1, 1):
                    me.perno((sx * 0.052, 0.062, sz * 0.105), 0.011, "y", 0.014)
            for sz in (-0.11, 0.11):                                                   # ruedas guia de la pinza
                for sx in (-1, 1):
                    da.cil((sx * 0.09, -0.045, sz), 0.038, 0.04, "x", 18, bis=0.004)
                    me.cil((sx * 0.112, -0.045, sz), 0.014, 0.014, "x", 12)
            da.cil((0, 0.0, 0.205), 0.034, 0.07, "z", 16, bis=0.004)   # entrada del cable
            da.cil((0, 0.0, -0.205), 0.034, 0.07, "z", 16, bis=0.004)
    else:   # desembragable: cuerpo largo con ruedas guía, palanca y muelle
        da.caja((0, -0.03, 0), (0.20, 0.16, 0.58), bis=0.03, seg=3)
        da.caja((0, 0.07, 0), (0.15, 0.05, 0.40), bis=0.015, seg=3)
        me.caja((0, -0.14, 0), (0.12, 0.08, 0.30), bis=0.015, seg=2)
        if detalle:
            for sz in (-0.22, 0.22):
                for sx in (-1, 1):
                    da.cil((sx * 0.115, -0.035, sz), 0.042, 0.05, "x", 20, bis=0.005)     # rodillos de lanzadera
                    me.cil((sx * 0.145, -0.035, sz), 0.016, 0.02, "x", 12)
            me.ruta([(0.0, 0.10, -0.1), (0.02, 0.19, 0.0), (0.0, 0.14, 0.2)], 0.012, 10, curva=0.05)   # palanca de la pinza
            da.cil((0, 0.07, 0.30), 0.03, 0.09, "z", 14, bis=0.004)
            me.cil((0, 0.07, 0.36), 0.036, 0.012, "z", 16)
            me.cil((0, 0.07, -0.30), 0.03, 0.09, "z", 14, bis=0.004)
    # colgador
    ra = 0.046 if not desemb else 0.056
    me.ruta([(0, -0.14, 0), (0, -0.7, 0), (0, -1.16, 0)], ra, 16, curva=0.1, rs=[ra * 1.15, ra, ra * 0.9])
    da.caja((0, -1.25, 0), (0.17, 0.15, 0.15), bis=0.035, seg=3)                       # cabezal del colgador
    me.ruta([(-h - 0.02, -1.30, 0.0), (0, -1.30, 0), (h + 0.02, -1.30, 0.0)], 0.042, 14, curva=0.2)  # travesaño sobre las cabezas
    da.caja((0, -1.25, 0.082), (0.16, 0.09, 0.012), bis=0.004)                          # placa con el número
    # bastidores laterales: respaldo y asiento en una sola barra curvada
    xs = (-h, h)
    for sx in xs:
        j = rnd.uniform(-0.003, 0.003)
        me.ruta([(sx, -1.30, 0.0), (sx, -1.52, -0.30 + j), (sx, -2.82, -0.345), (sx, -3.02, -0.22), (sx, -3.065, 0.28), (sx, -3.02, 0.43)],
                0.031, 14, curva=0.11, rs=[0.038, 0.034, 0.031, 0.030, 0.030, 0.029])
        # apoyabrazos
        me.ruta([(sx * 0.985, -2.68, -0.33), (sx * 0.985, -2.62, 0.05), (sx * 0.985, -2.66, 0.40), (sx * 0.985, -2.84, 0.43)], 0.026, 12, curva=0.09)
        da.cil((sx * 0.985, -2.615, 0.05), 0.034, 0.36, "z", 14, bis=0.006)           # puño de goma
        if detalle:
            for z in (-0.33, 0.40):
                me.perno((sx, -3.05, z + 0.0), 0.011, "y", 0.012)
    # travesaños bajo el asiento
    for z in (-0.28, 0.30):
        me.ruta([(-h, -3.075, z), (h, -3.075, z)], 0.0195, 12, curva=0.05)
    me.ruta([(-h, -2.95, -0.335), (h, -2.95, -0.335)], 0.02, 12, curva=0.05)
    if plazas >= 3:     # apoyo central
        me.ruta([(0, -1.30, 0), (0, -1.60, -0.30), (0, -2.9, -0.34)], 0.024, 12, curva=0.1)
    # asiento y respaldo
    if not desemb:
        for z in (-0.17, 0.0, 0.17):
            pa.caja((0, SY - 0.017 + 0.0 + rnd.uniform(-.001, .001), z + rnd.uniform(-.002, .002)), (W - 0.05, 0.034, 0.13), rot=(-3, 0, 0), bis=0.012, seg=3)
        for y in (-2.47, -2.72):
            pa.caja((0, y, -0.325 + rnd.uniform(-.002, .002)), (W - 0.05, 0.19, 0.038), rot=(-9, 0, 0), bis=0.014, seg=3)
        if detalle:
            for sx in (-1, 1):                                                     # tapones y tornillos de los listones
                for z in (-0.17, 0.0, 0.17):
                    me.perno((sx * (h - 0.06), SY + 0.001, z), 0.009, "y", 0.008)
                for y in (-2.47, -2.72):
                    me.perno((sx * (h - 0.06), y, -0.36 + (y + 2.6) * -0.1), 0.009, "z", 0.008)
    else:
        cw = (W - 0.10) / plazas - 0.025
        for i in range(plazas):    # un cojin continuo por plaza (asiento y respaldo), con canal entre plazas
            xc = -h + 0.05 + (W - 0.10) * (i + 0.5) / plazas
            fa.caja((xc, SY - 0.06, 0.0), (cw, 0.12, 0.50), rot=(-3, 0, 0), bis=0.05, seg=5)
            fa.caja((xc, -2.52, -0.325), (cw, 0.62, 0.11), rot=(-9, 0, 0), bis=0.05, seg=5)
            da.ruta([(xc - cw * 0.40, SY + 0.004, -0.21), (xc + cw * 0.40, SY + 0.004, -0.21), (xc + cw * 0.40, SY + 0.004, 0.21), (xc - cw * 0.40, SY + 0.004, 0.21), (xc - cw * 0.40, SY + 0.004, -0.21)], 0.0035, 6, curva=0.02, tapa=False)   # costura perimetral
            da.ruta([(xc, SY + 0.006, -0.22), (xc, SY + 0.006, 0.22)], 0.0035, 6, curva=0.0)                                                   # pliegue central
            da.ruta([(xc - cw * 0.40, -2.52 + 0.27, -0.372), (xc + cw * 0.40, -2.52 + 0.27, -0.372), (xc + cw * 0.40, -2.52 - 0.27, -0.307), (xc - cw * 0.40, -2.52 - 0.27, -0.307), (xc - cw * 0.40, -2.52 + 0.27, -0.372)], 0.0035, 6, curva=0.02, tapa=False)
            da.ruta([(xc, -2.52 + 0.27, -0.372), (xc, -2.52 - 0.27, -0.307)], 0.0035, 6, curva=0.0)
        pa.caja((0, -2.52, -0.385), (W - 0.04, 0.60, 0.02), rot=(-9, 0, 0), bis=0.01, seg=2)   # carcasa trasera
        for sx in (-1, 1):
            fa.ruta([(sx * h * 0.985, -2.655, -0.30), (sx * h * 0.985, -2.62, 0.1), (sx * h * 0.985, -2.66, 0.30)], 0.045, 14, curva=0.1)
        # burletes (rollos) en el borde del asiento y del respaldo, y cojin lumbar abombado por plaza
        fa.ruta([(-h + 0.05, SY + 0.0, 0.27), (h - 0.05, SY + 0.0, 0.27)], 0.045, 14, curva=0.0)
        fa.ruta([(-h + 0.05, -2.20, -0.375), (h - 0.05, -2.20, -0.375)], 0.04, 14, curva=0.0)
        if detalle:
            for i in range(1, plazas):                                              # costuras entre plazas (surcos oscuros) y ribete
                x = -h + 0.06 + (W - 0.12) * i / plazas
                da.ruta([(x, SY + 0.0, -0.22), (x, SY + 0.002, 0.22)], 0.0045, 6, curva=0.0)
                da.ruta([(x, -2.80, -0.265 + 0.0), (x, -2.28, -0.265 + 0.0 - 0.08)], 0.0045, 6, curva=0.0)
            ex = (W - 0.09) / 2
            fa.ruta([(-ex, SY + 0.005, -0.22), (ex, SY + 0.005, -0.22), (ex, SY + 0.005, 0.22), (-ex, SY + 0.005, 0.22), (-ex, SY + 0.005, -0.22)], 0.011, 8, curva=0.04, tapa=False)
            ey = 0.27
            fa.ruta([(-ex, -2.52 + ey * math.cos(.16) - 0.0, -0.36), (ex, -2.52 + ey, -0.36), (ex, -2.52 - ey, -0.30), (-ex, -2.52 - ey, -0.30), (-ex, -2.52 + ey, -0.36)], 0.011, 8, curva=0.04, tapa=False)
    # barra de seguridad (levantada) con funda de goma
    a = h * 0.93
    me.ruta([(-a, -2.44, -0.30), (-a, -2.64, 0.35), (a, -2.64, 0.35), (a, -2.44, -0.30)], 0.021, 14, curva=0.07)
    da.cil((0, -2.64, 0.35), 0.033, 2 * a - 0.34, "x", 16, bis=0.006)
    for sx in (-1, 1):                                                                  # bisagra: pivote con tapa a cada lado
        da.cil((sx * (a + 0.012), -2.44, -0.30), 0.036, 0.03, "x", 18, bis=0.005)
        me.cil((sx * (a + 0.032), -2.44, -0.30), 0.018, 0.012, "x", 12)
        da.cil((sx * (a - 0.045), -2.44, -0.30), 0.032, 0.05, "x", 18, bis=0.004)
    # reposapiés
    b = h * 0.85
    me.ruta([(-b, -3.04, 0.33), (-b, -3.52, 0.46), (b, -3.52, 0.46), (b, -3.04, 0.33)], 0.0235, 12, curva=0.06)
    for sx in (-1, 1):
        da.cil((sx * b * 0.55, -3.52, 0.46), 0.034, 0.34, "x", 14, bis=0.006)
    if detalle:
        for sx in (-1, 1):
            da.esfera((sx * (h + 0.02), -1.30, 0), 0.036, sub=2)
    return _fin([me, pa, da] + ([fa] if desemb else []), 0.0005, plazas + 3 * desemb, prefijo=pref + "__")


# ---------------------------------------------------------------- góndola
def gondola(detalle=True, pref="g"):
    me, pa, da, gl, fa = Grupo("metal", "metal"), Grupo("paint", "paint"), Grupo("dark", "dark"), Grupo("glass", "glass"), Grupo("fabric", "fabric")
    HX, HZ = 1.10, 1.30
    # casco inferior, bajo las ventanas
    pa.lofteo([(-2.88, 0.62, 0.95, 0, 0), (-2.85, 0.95, 1.12, 0, 0), (-2.76, 1.06, 1.24, 0, 0), (-2.58, 1.105, 1.295, 0, 0), (-2.32, HX, HZ, 0, 0), (-2.16, HX, HZ, 0, 0)], 56, expo=3.3)
    da.lofteo([(-2.21, HX + 0.02, HZ + 0.02, 0, 0), (-2.11, HX + 0.02, HZ + 0.02, 0, 0)], 56, expo=3.3)   # junta oscura bajo las ventanas
    # techo
    pa.lofteo([(-1.30, HX, HZ, 0, 0), (-1.22, HX - 0.01, HZ - 0.01, 0, 0), (-1.12, HX - 0.07, HZ - 0.08, 0, 0), (-1.03, HX - 0.28, HZ - 0.30, 0, 0), (-0.975, 0.62, 0.78, 0, 0), (-0.95, 0.30, 0.42, 0, 0)], 56, expo=3.0)
    da.lofteo([(-1.35, HX + 0.02, HZ + 0.02, 0, 0), (-1.25, HX + 0.02, HZ + 0.02, 0, 0)], 56, expo=3.3)
    # ventanas: vidrio ligeramente curvo con montantes
    gl.lofteo([(-2.15, HX - 0.015, HZ - 0.015, 0, 0), (-1.72, HX - 0.002, HZ - 0.002, 0, 0), (-1.32, HX - 0.015, HZ - 0.015, 0, 0)], 56, expo=3.3, tapas=False)
    for sx in (-1, 1):
        for z in (-0.46, 0.46):                                                                                        # montantes de puerta
            pa.caja((sx * (HX + 0.003), -1.735, z), (0.06, 0.88, 0.045), bis=0.012, seg=2)
        pa.caja((sx * (HX + 0.005), -1.30 - 0.02, 0), (0.05, 0.05, 1.0), bis=0.015)                                      # carril superior de la puerta
        pa.caja((sx * (HX + 0.005), -2.19, 0), (0.05, 0.05, 1.0), bis=0.015)
        me.cil((sx * (HX + 0.045), -1.74, 0.42), 0.016, 0.42, "y", 12, bis=0.003)                                       # asa vertical
        da.caja((sx * (HX + 0.02), -2.03, 0.0), (0.04, 0.05, 0.9), bis=0.012)                                           # zócalo oscuro de la puerta
    for sx in (-1, 1):
        for sz in (-1, 1):                                                                                             # pilares de esquina
            pa.ruta([(sx * 0.885, -2.19, sz * 1.045), (sx * 0.885, -1.30, sz * 1.045)], 0.036, 12, curva=0.0)
        for z in (-0.64, 0.64):                                                                                        # junta de goma de la puerta
            da.caja((sx * (HX + 0.012), -1.735, z), (0.03, 0.9, 0.028), bis=0.008, seg=2)
        da.caja((sx * (HX + 0.012), -1.735, 0.0), (0.02, 0.9, 0.018), bis=0.006)                                       # rendija central (puerta de 2 hojas)
        me.ruta([(sx * (HX + 0.05), -1.78, -0.12), (sx * (HX + 0.05), -1.78, 0.12)], 0.016, 8, curva=0.0)             # tirador horizontal
        me.caja((sx * (HX + 0.06), -2.52, 0.0), (0.02, 0.24, 0.56), bis=0.01)                                           # placa con el numero
        for dz, pol in ((-0.12, [(-0.04, -0.09), (0.04, -0.09), (0.04, 0.09), (-0.04, 0.09)]), (0.12, [(-0.07, 0.09), (0.07, 0.09), (0.07, 0.05), (-0.01, -0.09), (-0.07, -0.09), (0.0, 0.03), (-0.07, 0.03)])):   # numero 17 en relieve
            da.extruir([(p[0] * sx * -1 if False else p[0], p[1]) for p in pol], 0.012, c=(sx * (HX + 0.075), -2.52, dz), rot=(0, 90 * sx, 0), bis=0.002, seg=1)
    for sg in (-1, 1):                                                                                                 # defensas de goma en testeros
        da.caja((0, -2.62, sg * (HZ + 0.02)), (1.5, 0.1, 0.05), bis=0.02, seg=2)
    # piso y bancos
    da.caja((0, -2.81, 0), (2.02, 0.05, 2.38), bis=0.016, seg=2)
    for sx in (-1, 1):
        fa.caja((sx * 0.80, -2.30, 0.0), (0.46, 0.12, 2.0), bis=0.045, seg=4)
        fa.caja((sx * 1.0, -1.93, 0.0), (0.12, 0.62, 2.0), rot=(0, 0, -sx * 7), bis=0.045, seg=4)
        da.caja((sx * 0.80, -2.60, 0.0), (0.42, 0.55, 1.92), bis=0.02, seg=2)                                            # pedestal del banco
        for z in (-0.62, 0.62):
            me.ruta([(sx * 1.02, -1.5, z), (sx * 1.02, -1.35, z)], 0.015, 8, curva=0.0)
    # colgador y pinza grande
    da.caja((0, -0.03, 0), (0.24, 0.20, 0.64), bis=0.04, seg=3)
    da.caja((0, 0.09, 0), (0.18, 0.06, 0.46), bis=0.02, seg=3)
    me.caja((0, -0.17, 0), (0.15, 0.10, 0.34), bis=0.02, seg=2)
    me.ruta([(0, -0.18, 0), (0, -0.5, 0), (0, -0.78, 0)], 0.062, 18, curva=0.1, rs=[0.07, 0.062, 0.058])
    da.caja((0, -0.80, 0), (0.22, 0.16, 0.22), bis=0.04, seg=3)
    for sz in (-1, 1):
        me.ruta([(0, -0.82, sz * 0.02), (0, -0.90, sz * 0.42), (0, -0.95, sz * 0.58)], 0.035, 14, curva=0.15)           # brazos en Y al techo
    pa.caja((0, -0.945, 0), (0.46, 0.04, 1.16), bis=0.015, seg=2)
    if detalle:
        for sz in (-0.22, 0.22):
            for sx in (-1, 1):
                da.cil((sx * 0.13, -0.035, sz), 0.046, 0.05, "x", 20, bis=0.005)
                me.cil((sx * 0.165, -0.035, sz), 0.017, 0.02, "x", 12)
        for sx in (-1, 1):
            for sz in (-0.5, 0.5):
                me.perno((sx * 0.07, -0.93, sz), 0.012, "y", 0.012)
        # portaesquís exteriores: dos soportes con listones de goma a cada lado
        for sx in (-1, 1):
            for z in (-0.62, 0.62):
                me.ruta([(sx * (HX + 0.02), -2.45, z), (sx * (HX + 0.22), -2.42, z), (sx * (HX + 0.32), -2.50, z)], 0.017, 10, curva=0.05)
                da.caja((sx * (HX + 0.30), -2.52, z), (0.30, 0.06, 0.14), bis=0.015, seg=2)
                da.caja((sx * (HX + 0.30), -2.40, z), (0.30, 0.05, 0.14), bis=0.015, seg=2)
            me.ruta([(sx * (HX + 0.30), -2.46, -0.78), (sx * (HX + 0.30), -2.46, 0.78)], 0.011, 8, curva=0.0)
        for sx in (-1, 1):   # esquis en el portaesquis (dos pares)
            for dx in (0.22, 0.38):
                da.caja((sx * (HX + dx), -2.462, 0.0), (0.075, 0.03, 1.9), bis=0.01, seg=2)
                me.caja((sx * (HX + dx), -2.462, 0.18), (0.07, 0.034, 0.12), bis=0.01)
        # luz del techo y aletas
        da.caja((0, -1.31, 0), (0.30, 0.02, 0.5), bis=0.006)
    return _fin([me, pa, da, gl, fa], 0.0006, 11, prefijo=pref + "__")


# ---------------------------------------------------------------- percha (J-bar)
def percha(detalle=True, pref="p"):
    off = -0.3
    me, pa, da = Grupo("fix_metal", "metal"), Grupo("fix_paint", "paint"), Grupo("fix_dark", "dark")
    bar, plm, pld = Grupo("bar_metal", "metal"), Grupo("plat_paint", "paint"), Grupo("plat_dark", "dark")
    da.caja((0, -0.01, 0), (0.12, 0.10, 0.26), bis=0.02, seg=3)           # mordaza sobre el cable
    da.caja((0, 0.045, 0), (0.14, 0.035, 0.22), bis=0.01, seg=2)
    me.caja((0, -0.09, 0), (0.09, 0.09, 0.2), bis=0.015)
    if detalle:
        for sz in (-1, 1):
            me.perno((0.0, 0.07, sz * 0.08), 0.01, "y", 0.012)
    me.ruta([(0, -0.1, 0), (-0.05, -0.2, 0), (off * 0.7, -0.24, 0), (off, -0.27, 0)], 0.019, 12, curva=0.1)    # brazo
    pa.cil((off, -0.405, 0), 0.062, 0.14, "y", 24, r2=0.060, bis=0.012, seg=2)                           # caja del resorte (mitad superior)
    pa.cil((off, -0.66, 0), 0.056, 0.10, "y", 24, r2=0.05, bis=0.01, seg=2)                              # mitad inferior; entre ambas se ve el muelle
    n = 56
    me.ruta([(off + 0.044 * math.cos(6.28318 * 6.5 * i / n), -0.48 - 0.12 * i / n, 0.044 * math.sin(6.28318 * 6.5 * i / n)) for i in range(n + 1)], 0.0075, 6, curva=0.0)   # muelle helicoidal
    da.cil((off, -0.34, 0), 0.04, 0.05, "y", 16, bis=0.006)
    da.cil((off, -0.70, 0), 0.05, 0.05, "y", 20, r2=0.034, bis=0.006)                                         # boca de salida de la barra
    me.ruta([(off, -0.25, 0), (off, -0.36, 0)], 0.016, 8, curva=0.0)
    if detalle:
        me.cil((off, -0.52 + 0.0, 0.0), 0.0645, 0.012, "y", 24)
        me.cil((off, -0.41, 0.0), 0.0615, 0.012, "y", 24)
        me.perno((off + 0.056, -0.52, 0), 0.008, "x", 0.01)
    # barra de longitud 1 (se estira en Y en el juego): cuelga de y=0 a y=-1
    bar.ruta([(off, 0.0, 0), (off, -1.0, 0)], 0.0185, 12, curva=0.0, tapa=False)
    # platillo: disco con borde de goma, plato central y abrazadera
    plm.revol([(0.0, 0.0), (0.060, 0.0), (0.075, 0.012), (0.18, 0.014), (0.205, 0.022), (0.205, 0.036), (0.18, 0.04), (0.06, 0.036), (0.0, 0.04)], c=(off, -0.02, 0), lados=44)
    pld.revol([(0.19, 0.006), (0.215, 0.012), (0.218, 0.034), (0.2, 0.046), (0.19, 0.04)], c=(off, -0.02, 0), lados=44)    # aro de goma
    plm.cil((off, 0.035, 0), 0.034, 0.05, "y", 20, bis=0.006)
    plm.cil((off, -0.01, 0), 0.026, 0.06, "y", 14, bis=0.004)
    return _fin([me, pa, da, bar, plm, pld], 0.0004, 21, prefijo=pref + "__")


def todo(detalle=True):
    """Construye los vehículos en fila (en el juego cada uno vive en el origen). Devuelve {nombre: [objetos]}."""
    m = {}
    m["fija2"] = silla(2, False, detalle, "fija2")
    m["fija3"] = silla(3, False, detalle, "fija3")
    m["fija4"] = silla(4, False, detalle, "fija4")
    m["desemb2"] = silla(2, True, detalle, "desemb2")
    m["desemb3"] = silla(3, True, detalle, "desemb3")
    m["desemb4"] = silla(4, True, detalle, "desemb4")
    m["gondola"] = gondola(detalle, "gondola")
    m["percha"] = percha(detalle, "percha")
    return m


PALETA = dict(paint="#8a95a3", metal="#9aa3ad", dark="#262b33", glass="#3d556e", fabric="#26354f")


def colocar(modelos, orden, sep=5.2, y0=0.0):
    """Para los renders de control: coloca cada modelo en X (el origen real queda intacto en el juego)."""
    x = -sep * (len(orden) - 1) / 2
    for n in orden:
        for ob in modelos[n]:
            ob.location.x += x
        x += sep


def pipeline(modelos, orden, sep):
    """Pasos 2 a 8 sobre los vehículos en fila + cable + nieve."""
    import bpy
    todos = [o for n in orden for o in modelos[n]]
    tint = {"fija4": "#6f7c8c", "fija3": "#6f7c8c", "fija2": "#6f7c8c", "desemb4": "#1f3a6b", "desemb3": "#1f3a6b", "desemb2": "#1f3a6b", "gondola": "#c9ced6", "percha": "#7b746c"}
    return todos, tint
