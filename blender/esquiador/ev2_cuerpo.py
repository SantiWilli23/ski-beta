"""Cuerpo del esquiador v2: chaqueta, pantalón, cuello, cabeza y cara.

Cada función devuelve objetos sueltos (ya con las arrugas hechas) listos para recibir costuras y detalles.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from ev2_lib import (V, barrido, elipsoide, fundir, k, mix, nuevo, ruido, smooth, desplazar, dist_segmento,
                     suavizar_malla, remallar)

# articulaciones del reposo agachado (las mismas que el esqueleto del juego; se leen del rig al construir)
J = {}


def leer_esqueleto(rig):
    for b in rig.data.bones:
        J[b.name] = (V(b.head_local), V(b.tail_local))
    return J


def hj(n):
    return J[n][0]


def lado(S, p):
    """Refleja un punto al lado L (+x) o R (-x)."""
    return V((p[0] if S == "L" else -p[0], p[1], p[2]))


# ------------------------------------------------------------------ arrugas por articulación

def arruga_articulacion(co, nrm, Jp, a, b, radio, amp, lam, ancho=0.07, fase=0.0, lado_exterior=0.0):
    """Ondas de tela perpendiculares al miembro, en el interior de la flexión y cerca de la articulación.

    a: dirección del hueso proximal (hacia la articulación); b: del hueso distal (desde la articulación).
    """
    d = co - Jp
    inner = (b - a).normalized()          # hacia el lado cóncavo
    ax = (a + b).normalized()             # eje medio
    s = d.dot(inner) / max(radio, 1e-3)
    w_in = smooth(-0.15, 0.85, s) + lado_exterior * smooth(0.2, -0.8, s)
    v = d.dot(ax)
    prox = math.exp(-(v / ancho) ** 2)
    # las ondas se pliegan sobre la dirección axial, con deriva para que no sean idénticas
    onda = math.sin(v / lam * 2 * math.pi + fase + 2.2 * ruido(co, 9.0, fase, 2))
    return amp * w_in * prox * (0.55 + 0.45 * onda) * (0.6 + 0.4 * (ruido(co, 14.0, fase + 3, 2) + 1))


# ------------------------------------------------------------------ chaqueta

def chaqueta():
    """Chaqueta técnica con volumen: torso, mangas, dobladillo y cuello. Un solo cuerpo con arrugas hechas."""
    piezas = []
    # torso: del dobladillo (z .62) al cuello. y sigue la inclinación del tronco
    tz = [0.620, 0.700, 0.790, 0.880, 0.960, 1.030, 1.085]
    ty = [0.000, 0.012, 0.028, 0.046, 0.062, 0.076, 0.088]
    tx = [0.178, 0.176, 0.168, 0.176, 0.196, 0.192, 0.105]     # semiancho
    td = [0.112, 0.110, 0.104, 0.108, 0.118, 0.106, 0.070]    # semigrosor (delante-detrás)
    pts = [(0, y, z) for y, z in zip(ty, tz)]
    torso = barrido("j_torso", pts, tx, td, expo=2.5, lados=64, seg=70, hint=(1, 0, 0), cap=0.5,
                    tapas=(True, True))
    piezas.append(torso)
    # espalda un poco más cargada y pecho adelantado: pequeño desplazamiento de sección
    for S in "LR":
        sh, el, mu = hj("UpperArm" + S), hj("Forearm" + S), hj("Hand" + S)
        top = sh + V((-0.06 if S == "L" else 0.06, -0.004, 0.035))
        # manga: sale del hombro, pasa por el codo (algo de volumen) y termina en el puño sobre el guante
        pu = [top, sh, sh.lerp(el, 0.5), el, el.lerp(mu, 0.5) + V(0, 0, 0.003), mu.lerp(el, -0.08) + V(0, 0.015, 0)]
        rr = [0.075, 0.072, 0.066, 0.060, 0.054, 0.050]
        rr2 = [0.070, 0.068, 0.062, 0.057, 0.052, 0.050]
        arm = barrido("j_manga" + S, pu, rr, rr2, expo=2.2, lados=40, seg=60, hint=(0, 1, 0), tapas=(True, False),
                      cap=0.8)
        piezas.append(arm)
    bpy.context.view_layer.update()
    cuerpo = fundir("jacket_masa", piezas, voxel=0.0085, suavizar=6)
    # --- arrugas
    ang = {}
    for S in "LR":
        sh, el, mu = [hj(n) for n in ("UpperArm" + S, "Forearm" + S, "Hand" + S)]
        ang[S] = (sh, el, mu)
    cintura = V(0, 0.03, 0.80)

    def f(co, nrm, i):
        h = 0.0
        for S in "LR":
            sh, el, mu = ang[S]
            a = (el - sh).normalized()
            b = (mu - el).normalized()
            if (co - el).length < 0.2 and abs(co.x) > 0.17:
                h += arruga_articulacion(co, nrm, el, a, b, 0.06, 0.0040, 0.034, ancho=0.075, fase=1.0 if S == "L" else 2.3)
                # codo exterior: tela tensa y suave; hombro: caída
        # cintura: compresión por la inclinación del torso, más en el frente
        if abs(co.x) < 0.24 and 0.62 < co.z < 1.0:
            dz = co.z - 0.795
            w = math.exp(-(dz / 0.07) ** 2) * smooth(-0.02, 0.1, co.y - 0.03)
            h += 0.0028 * w * (0.5 + 0.5 * math.sin(dz / 0.028 * 2 * math.pi + 3 * ruido(co, 7, 1.3, 2)))
            # dobladillo: la tela cuelga y se arruga
            if co.z < 0.69:
                zz = smooth(0.69, 0.625, co.z)
                h += 0.0025 * zz * math.sin(co.x / 0.045 * 2 * math.pi + 4 * ruido(co, 5, 2.1, 2))
        # hombro/escápulas: caída de tela desde el trapecio
        if co.z > 0.98 and abs(co.x) > 0.08:
            h += 0.0025 * ruido(co, 18, 5.5, 2)
        # tela suelta general
        h += 0.0010 * ruido(co, 18, 3.0, 2)
        return h

    desplazar(cuerpo, f)
    suavizar_malla(cuerpo, 1, 0.25)
    cuerpo.name = "JACKET"
    return cuerpo


# ------------------------------------------------------------------ pantalón

def pantalon():
    piezas = []
    cad = barrido("p_cadera", [(0, -0.004, 0.640), (0, 0.010, 0.700), (0, 0.016, 0.745)], [0.178, 0.166, 0.148],
                  [0.110, 0.102, 0.090], expo=2.5, lados=56, seg=24, hint=(1, 0, 0), cap=0.5)
    piezas.append(cad)
    for S in "LR":
        hip, kn, an = [hj(n) for n in ("Thigh" + S, "Shin" + S, "Foot" + S)]
        top = hip + V(0.0, -0.01, 0.07)
        dd = (an - kn).normalized()
        fin = kn + dd * ((0.205 - kn.z) / dd.z)
        pu = [top, hip, hip.lerp(kn, 0.5) + V(0.004 * (1 if S == "L" else -1), 0.012, 0.0), kn,
              kn.lerp(fin, 0.4), kn.lerp(fin, 0.8), fin]
        rx = [0.092, 0.098, 0.088, 0.075, 0.070, 0.066, 0.064]
        ry = [0.092, 0.098, 0.086, 0.076, 0.068, 0.064, 0.064]
        p = barrido("p_pierna" + S, pu, rx, ry, expo=2.2, lados=44, seg=88, hint=(1, 0, 0), tapas=(True, False), cap=0.7)
        piezas.append(p)
        rod = elipsoide("p_rodilla" + S, kn + V(0, 0.062, 0.006), (0.057, 0.036, 0.058), sub=4)
        piezas.append(rod)
    bpy.context.view_layer.update()
    cuerpo = fundir("pants_masa", piezas, voxel=0.0085, suavizar=7)
    rod = {S: [hj(n) for n in ("Thigh" + S, "Shin" + S, "Foot" + S)] for S in "LR"}

    def f(co, nrm, i):
        h = 0.0
        S = "L" if co.x >= 0 else "R"
        hip, kn, an = rod[S]
        a = (kn - hip).normalized()
        b = (an - kn).normalized()
        if co.z < 0.62:
            # detrás de la rodilla (interior de la flexión) y delante de la cadera (ingle)
            if (co - kn).length < 0.2:
                h += arruga_articulacion(co, nrm, kn, a, b, 0.07, 0.0050, 0.036, ancho=0.075,
                                         fase=0.5 if S == "L" else 1.7)
            # puño del tobillo: la tela se amontona sobre la bota
            dz = co.z - 0.215
            if dz < 0.09:
                w = smooth(0.09, 0.0, dz) * smooth(0.15, 0.2, co.z)
                h += 0.0022 * w * math.sin(co.z / 0.02 * 2 * math.pi + 4 * ruido(co, 9, 3.1, 2) + (3 if S == "L" else 0))
        # ingle y glúteo: pliegues diagonales al sentarse en cuclillas
        ing = V(0.0, 0.07 if True else 0, 0.70)
        d = (co - Vector((hip.x, hip.y + 0.06, hip.z + 0.02)))
        if d.length < 0.15 and nrm.y > 0.1:
            h += 0.0045 * smooth(0.15, 0.04, d.length) * math.sin((d.x * 0.6 + d.z) / 0.032 * 2 * math.pi + 2 * ruido(co, 7, 1.0, 2))
        # nalgas: ligera caída de tela
        if co.y < 0 and 0.55 < co.z < 0.78:
            h += 0.0030 * ruido(co, 14, 6.0, 2)
        h += 0.0010 * ruido(co, 16, 8.0, 2)
        return h

    desplazar(cuerpo, f)
    suavizar_malla(cuerpo, 1, 0.25)
    cuerpo.name = "PANTS"
    return cuerpo
