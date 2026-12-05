"""Estaciones de andarivel v2, segunda ronda: terminales propias (góndola y desembragable), motrices, retornos y percha.

Mismo marco que estaciones.py (espacio del JUEGO, metros, rueda en x=0, z=0). A diferencia de los módulos de la primera
ronda, los terminales van ANCLADOS AL SUELO (y=0 es el andén) y llevan la rueda a su altura H (3,75 desembragable, 3,15 góndola),
porque cada tipo de estación usa siempre la misma H. La nieve de todos los techos se apila con k.nevar (nevar_grupo).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estaciones as E  # noqa: E402
from estaciones import GE, M, fin, grupos, nevar_grupo, _ruido  # noqa: E402


def _hacer_techo(tc, w, a, yb, zi, zf, hueco=0.0):
    """Dos faldones de chapa (a dos aguas, cumbrera en z) de ancho total w, ángulo a (rad), arranque yb, de zi a zf."""
    sl = (w / 2) / math.cos(a) + 0.35
    L = zf - zi
    for s in (-1, 1):
        cx = s * (w / 4 + 0.02)
        cy = yb + (w / 4) * math.tan(a) + 0.04
        tc.caja((cx, cy, (zi + zf) / 2), (sl, 0.08, L), rot=(0, 0, -s * math.degrees(a)), bis=0.012)
    return sl


# ------------------------------------------------------------------ TERMINAL DESEMBRAGABLE
def termd(det=True, nombre="termd", H=3.75, R=1.95):
    """Carcasa cerrada de la rueda con techo nevado + salón de embarque con pórticos de acero y cerchas de madera, ventanales y puertas."""
    G = grupos(det)
    cn, st, gr, wd, gl, sn, lit, ac, wh, yl, rb = (G[q] for q in ("cn", "st", "gr", "wd", "gl", "sn", "lit", "ac", "wh", "yl", "rb"))
    yb, yt = H - 0.62, H + 1.45
    hh = yt - yb
    ym = (yb + yt) / 2
    ZR, ZF, XW = -3.1, 3.1, 3.05
    sx0, sx1 = 1.5, 2.4                 # ranura del cable: x = 1,5..2,4 (cable en 1,95)
    # --- carcasa de la rueda (cuerpo cerrado)
    wh.caja((0, ym, (ZR + 2.1) / 2), (2 * XW, hh, 2.1 - ZR), bis=0.3, seg=3)
    wh.caja((0, ym - 0.004, 2.6), (2 * sx0, hh - 0.01, 1.0), bis=0.07, seg=2)
    for s in (-1, 1):
        wh.caja((s * (sx1 + XW) / 2, ym - 0.006, 2.6), (XW - sx1, hh - 0.012, 1.0), bis=0.07, seg=2)
    wh.caja((0, H + 1.0, 2.6), (2 * XW, 0.9, 1.0), bis=0.08, seg=2)
    for s in (-1, 1):                   # marco y sellos de goma de la ranura
        for x in (sx0, sx1):
            gr.caja((s * x, H - 0.05, 3.08), (0.07, 1.2, 0.1), bis=0.012)
            rb.caja((s * (x + (-0.05 if x == sx1 else 0.05)) , H - 0.05, 3.15), (0.03, 1.1, 0.05), bis=0.005)
        gr.caja((s * 1.95, H + 0.57, 3.08), (0.95, 0.07, 0.1), bis=0.012)
    gr.caja((0, yb + 0.16, (ZR + ZF) / 2 + 0.0), (2 * XW + 0.05, 0.32, ZF - ZR + 0.05), bis=0.1, seg=2)   # zócalo grafito de la carcasa
    ac.caja((0, H + 0.98, 3.12), (2 * XW - 0.2, 0.12, 0.03), bis=0.006)                  # franja de acento
    yl.caja((0, yb + 0.07, 3.12), (2 * XW - 0.4, 0.05, 0.02), bis=0.004)
    # costuras, pernos de brida y paneles
    for y in (yb + 0.1, yt - 0.1):
        gr.caja((0, y, 0), (2 * XW + 0.02, 0.03, 6.25), bis=0.005)
    if det:
        for s in (-1, 1):
            for z in [ZR + 0.5 + i * 0.5 for i in range(int((2.1 - ZR - 0.5) / 0.5) + 1)]:
                for y in (yb + 0.1, yt - 0.1):
                    st.cil((s * (XW + 0.012), y, z), 0.016, 0.02, "x", 6, bis=0.0)
        for x in [-2.7 + i * 0.45 for i in range(13)]:
            for y in (yb + 0.1, yt - 0.1):
                st.cil((x, y, ZR - 0.012), 0.016, 0.02, "z", 6, bis=0.0)
    for s in (-1, 1):                   # paneles laterales y rejilla de ventilación
        gr.caja((s * (XW + 0.006), ym, -1.0), (0.012, hh - 0.35, 0.02), bis=0.003)
        gr.caja((s * (XW + 0.006), ym, 0.7), (0.012, hh - 0.35, 0.02), bis=0.003)
        for i in range(7):
            gr.caja((s * (XW + 0.02), H + 0.3 + i * 0.1 - 0.35, -2.1), (0.03, 0.045, 0.9), rot=(0, 0, 0), bis=0.006)
    # puerta de servicio (lado +x) y trampilla trasera
    wh.caja((XW + 0.03, H - 0.05, 1.4), (0.05, 1.3, 0.8), bis=0.01)
    gr.caja((XW + 0.012, H - 0.05, 1.4), (0.03, 1.4, 0.9), bis=0.01)
    st.cil((XW + 0.075, H - 0.1, 1.72), 0.025, 0.08, "x", 10, bis=0.004)
    for yy in (H - 0.55, H + 0.45):
        st.cil((XW + 0.06, yy, 1.02), 0.02, 0.1, "y", 8, bis=0.0)
    wh.caja((0.6, H + 0.2, ZR - 0.03), (1.5, 1.1, 0.05), bis=0.01)
    gr.caja((0.6, H + 0.2, ZR - 0.012), (1.6, 1.2, 0.03), bis=0.01)
    st.caja((1.15, H + 0.2, ZR - 0.07), (0.05, 0.22, 0.04), bis=0.008)
    for q in (-0.85, 0.85):
        st.cil((0.6 + q, H + 0.2, ZR - 0.06), 0.03, 0.05, "z", 8, bis=0.0)
    for x in (-0.9, 0.9):               # luces bajo el faldón
        gr.caja((x, yb - 0.04, 2.95), (0.34, 0.08, 0.18), bis=0.02)
        lit.caja((x, yb - 0.085, 2.95), (0.28, 0.012, 0.12), bis=0.0)
    # techo de la carcasa: chapa a dos aguas bajo la nieve (k.nevar)
    tc = GE("gr")
    _hacer_techo(tc, 2 * XW + 0.5, math.radians(9), yt + 0.02, ZR - 0.25, ZF + 0.4)
    gr.caja((0, yt + 0.33, (ZR + ZF) / 2 + 0.07), (0.12, 0.1, ZF - ZR + 0.7), bis=0.02)
    # --- salón de embarque (z 3,1..12,9): pórticos, cerchas, techo, ventanales
    Xp, ye = 3.5, H + 0.78
    zp = [4.6, 7.0, 9.4, 11.8]
    zs, ze = 3.1, 12.9
    for z in zp:
        for s in (-1, 1):
            gr.caja((s * Xp, ye / 2, z), (0.26, ye, 0.26), bis=0.02, seg=2)               # pilar de tubo
            st.caja((s * Xp, 0.025, z), (0.52, 0.05, 0.52), bis=0.01)                      # placa base
            if det:
                for qx in (-1, 1):
                    for qz in (-1, 1):
                        st.cil((s * Xp + qx * 0.19, 0.06, z + qz * 0.19), 0.017, 0.045, "y", 6, bis=0.0)
            cn.caja((s * Xp, 0.05, z), (0.7, 0.1, 0.7), bis=0.02)                          # dado de hormigón
            st.caja((s * Xp, ye - 0.04, z), (0.4, 0.06, 0.4), bis=0.01)                     # cabeza del pilar
        # cercha de madera: cuerdas inclinadas, pendolón y tornapuntas, tirante de acero
        a = math.atan2(0.9, Xp)
        for s in (-1, 1):
            ln = math.hypot(Xp, 0.9)
            wd.caja((s * Xp / 2, ye + 0.45 + 0.1, z), (ln, 0.2, 0.14), rot=(0, 0, -s * math.degrees(a)), bis=0.012)
            wd.caja((s * 1.1, ye + 0.38, z), (0.9, 0.09, 0.1), rot=(0, 0, s * 42), bis=0.01)
        wd.caja((0, ye + 0.42, z), (0.14, 0.9, 0.14), bis=0.012)
        st.cil((0, ye + 0.03, z), 0.014, 2 * Xp, "x", 8, bis=0.0)
        st.caja((0, ye + 0.9, z), (0.22, 0.05, 0.22), bis=0.008)
    for s in (-1, 1):                   # viga de borde longitudinal y correas
        wd.caja((s * Xp, ye + 0.1, (zs + ze) / 2), (0.24, 0.3, ze - zs), bis=0.02)
        for f in (0.35, 0.65):
            wd.caja((s * Xp * (1 - f), ye + 0.18 + 0.9 * f * 0.5 + 0.12 * f, (zs + ze) / 2), (0.1, 0.1, ze - zs), bis=0.01)
    wd.caja((0, ye + 0.93, (zs + ze) / 2), (0.16, 0.14, ze - zs), bis=0.015)                # viga cumbrera
    # ventanales continuos entre pilares
    for s in (-1, 1):
        for z0, z1 in zip(zp[:-1], zp[1:]):
            zc = (z0 + z1) / 2
            gl.caja((s * Xp, H + 0.08, zc), (0.025, 1.3, z1 - z0 - 0.3), bis=0.0)
            for yy in (H - 0.6, H + 0.74):
                gr.caja((s * Xp, yy, zc), (0.08, 0.08, z1 - z0 - 0.2), bis=0.012)
            for zz in (z0 + 0.12, z1 - 0.12, zc):
                gr.caja((s * Xp, H + 0.08, zz), (0.07, 1.4, 0.07), bis=0.012)
        gr.caja((s * Xp, H - 0.6, (zs + zp[0]) / 2 - 0.3), (0.08, 0.08, zp[0] - zs), bis=0.012)
    # techo del salón (k.nevar) con faldón y cumbrera
    _hacer_techo(tc, 2 * Xp + 1.1, math.atan2(0.9, Xp), ye + 0.42, zs - 0.05, ze + 0.5)
    # frontón y vigas de cierre (los vehículos entran por abajo, el salón queda abierto)
    wh.caja((0, ye + 0.15, ze + 0.27), (2 * Xp + 0.9, 0.2, 0.2), bis=0.03)
    ac.caja((0, ye + 0.15, ze + 0.38), (2 * Xp + 0.7, 0.1, 0.03), bis=0.006)
    for s in (-1, 1):
        gr.caja((s * (Xp + 0.52) * 0.5, ye + 0.62, ze + 0.38), (Xp + 0.52, 0.05, 0.04), rot=(0, 0, -s * math.degrees(math.atan2(0.9, Xp))), bis=0.006)
    for z in [zs + 0.8 + i * 1.6 for i in range(6)]:     # luces de cumbrera
        lit.caja((0, ye + 0.84, z), (0.2, 0.012, 0.5), bis=0.0)
    # nieve sobre los techos: k.nevar
    nevar_grupo(tc, sn, grosor=0.2, res=0.4 if det else 0.9, sem=7, caida=0.6, cornisa=0.5, ruido=0.5)
    gr.raw(tc.bm)
    # carámbanos en el faldón
    if det:
        for s in (-1, 1):
            for i in range(24):
                z = zs + 0.2 + i * (ze - zs) / 23
                ln = 0.1 + 0.32 * abs(_ruido(i, 3 + s, 1.7))
                sn.cil((s * (Xp + 0.55), ye + 0.18 - ln / 2 - 0.02, z), 0.022, ln, "y", 5, r2=0.003, bis=0.0)
    return fin(G, nombre)


# ------------------------------------------------------------------ TERMINAL DE GÓNDOLA (edificio)
def termg(det=True, nombre="termg", H=3.15, R=2.4):
    """Edificio de la estación de góndola: zócalo de piedra, paredes de tabla, ventanales y puertas, cerchas de madera y techo nevado."""
    G = grupos(det)
    cn, st, gr, wd, gl, sn, lit, ac, wh, yl, sto = (G[q] for q in ("cn", "st", "gr", "wd", "gl", "sn", "lit", "ac", "wh", "yl", "sto"))
    Wb, z0, z1, Eh, Rh = 5.5, -6.5, 8.5, 5.0, 7.4
    L = z1 - z0
    zc = (z0 + z1) / 2
    ZB = 1.2                              # altura del zócalo de piedra
    # zócalo de piedra: hiladas con piedras de distinto largo
    import random
    rnd = random.Random(11)

    def hiladas(x0, x1, z, eje="x", espesor=0.62, lado=1):
        y = 0.0
        fila = 0
        while y < ZB - 0.05:
            h = 0.4
            t = x0 + (0.25 if fila % 2 else 0.0)
            while t < x1 - 0.05:
                ln = min(0.6 + rnd.random() * 0.8, x1 - t)
                c = ((t + ln / 2), y + h / 2, z) if eje == "x" else (z, y + h / 2, t + ln / 2)
                s = (ln - 0.025, h - 0.03, espesor) if eje == "x" else (espesor, h - 0.03, ln - 0.025)
                sto.caja(c, s, bis=0.0)
                t += ln
            y += h
            fila += 1

    sto.caja((0, 0.3, zc), (2 * Wb + 0.5, 0.6, L + 0.5), bis=0.03)                       # zapata
    for sx in (-1, 1):
        sto.caja((sx * Wb, 0.9, zc), (0.5, 0.6, L), bis=0.02)
    if det:
        for sx in (-1, 1):
            hiladas(z0, z1, sx * Wb, "z", 0.62)
        hiladas(-Wb, Wb, z0, "x", 0.62)
        for sgn in (-1, 1):
            hiladas(-Wb, -2.4 - 1.5, z1 + 0.0, "x", 0.62) if sgn < 0 else hiladas(2.4 + 1.5, Wb, z1, "x", 0.62)
        hiladas(-0.9, 0.9, z1, "x", 0.62)
    else:
        for sx in (-1, 1):
            sto.caja((sx * Wb, ZB / 2, zc), (0.62, ZB, L), bis=0.03)
        sto.caja((0, ZB / 2, z0), (2 * Wb, ZB, 0.62), bis=0.03)
    # remate del zócalo (alféizar de hormigón)
    for sx in (-1, 1):
        cn.caja((sx * Wb, ZB + 0.03, zc), (0.7, 0.07, L + 0.1), bis=0.02)
    cn.caja((0, ZB + 0.03, z0), (2 * Wb + 0.1, 0.07, 0.7), bis=0.02)
    # paredes de tabla con ventanales (lados) y portón (trasera)
    hl = Eh - ZB
    for sx in (-1, 1):
        wd.caja((sx * Wb, ZB + hl / 2, zc), (0.36, hl, L - 0.1), bis=0.02)
    # ventanales: se arma cada lado con montantes y marcos; los huecos reciben vidrio
    for sx in (-1, 1):
        for z in [z0 + 2.4 + i * 3.4 for i in range(4)]:
            gl.caja((sx * (Wb + 0.2), ZB + 1.55, z), (0.03, 1.9, 2.5), bis=0.0)
            lit.caja((sx * (Wb - 0.02), ZB + 1.55, z), (0.01, 1.84, 2.44), bis=0.0)
            for yy in (ZB + 0.55, ZB + 2.55):
                gr.caja((sx * (Wb + 0.21), yy, z), (0.1, 0.12, 2.7), bis=0.015)
            for zz in (z - 1.25, z, z + 1.25):
                gr.caja((sx * (Wb + 0.21), ZB + 1.55, zz), (0.1, 2.0, 0.09), bis=0.015)
            wd.caja((sx * (Wb + 0.26), ZB + 0.5, z), (0.2, 0.06, 2.9), bis=0.012)     # alféizar
    # tablas verticales sobre la pared (lectura de madera)
    if det:
        for sx in (-1, 1):
            for z in [z0 + 0.4 + i * 0.5 for i in range(int(L / 0.5))]:
                if any(abs(z - (z0 + 2.4 + i * 3.4)) < 1.55 for i in range(4)):
                    continue
                wd.caja((sx * (Wb + 0.2), ZB + hl / 2, z), (0.06, hl - 0.05, 0.43), bis=0.008)
    # fachada trasera (z0): portón doble, ventana alta y tablas
    wd.caja((0, ZB + hl / 2, z0), (2 * Wb - 0.2, hl, 0.34), bis=0.02)
    for sx in (-1, 1):
        wd.caja((sx * 0.98, 1.6 + 0.0, z0 - 0.2), (1.9, 2.8, 0.08), bis=0.02)               # hoja del portón
        for yy in (0.7, 2.2):
            wd.caja((sx * 0.98, yy, z0 - 0.26), (1.7, 0.12, 0.04), bis=0.01)
        wd.caja((sx * 0.98, 1.6, z0 - 0.26), (0.12, 2.6, 0.04), bis=0.01)
    gr.caja((0, 3.1, z0 - 0.2), (4.1, 0.14, 0.18), bis=0.02)                                    # dintel
    for sx in (-1, 1):
        gr.caja((sx * 2.0, 1.6, z0 - 0.2), (0.14, 3.0, 0.18), bis=0.02)
    lit.caja((0, 3.55, z0 - 0.3), (1.6, 0.1, 0.1), bis=0.0)
    gl.caja((0, ZB + 2.55, z0 - 0.2), (3.2, 0.9, 0.03), bis=0.0)
    for zz in (-1.6, 0, 1.6):
        gr.caja((zz, ZB + 2.55, z0 - 0.22), (0.07, 1.0, 0.07), bis=0.012)
    gr.caja((0, ZB + 2.05, z0 - 0.22), (3.4, 0.08, 0.08), bis=0.012)
    gr.caja((0, ZB + 3.05, z0 - 0.22), (3.4, 0.08, 0.08), bis=0.012)
    # puerta de personal en el costado +x
    wd.caja((Wb + 0.3, 1.2, z1 - 2.5 - 0.0), (0.07, 2.3, 1.1), bis=0.01)
    gr.caja((Wb + 0.28, 1.2, z1 - 2.5), (0.12, 2.45, 1.25), bis=0.01)
    st.cil((Wb + 0.37, 1.1, z1 - 2.1), 0.025, 0.1, "x", 10, bis=0.004)
    # frente (z1): dos accesos para las cabinas (x = 2,4 ± 1,45) y frontón de madera con vidrio
    ex = 1.45
    ay = Eh - 0.55
    for s in (-1, 1):
        cx = s * 2.4
        for xx in (cx - ex - 0.14, cx + ex + 0.14):
            gr.caja((xx, ay / 2 + 0.2, z1 + 0.1), (0.28, ay + 0.4, 0.4), bis=0.02)
        gr.caja((cx, ay + 0.15, z1 + 0.1), (2 * ex + 0.56, 0.34, 0.4), bis=0.02)
        wh.caja((cx, ay + 0.45, z1 + 0.1), (2 * ex + 0.2, 0.22, 0.3), bis=0.02)
        yl.caja((cx, ay + 0.26, z1 + 0.3), (2 * ex, 0.05, 0.015), bis=0.004)               # franja de aviso
    gr.caja((0, ay / 2 + 0.2, z1 + 0.1), (0.9, ay + 0.4, 0.4), bis=0.02)                    # machón central
    wd.caja((0, ay + 0.2, z1 + 0.1), (2 * Wb - 0.4, 0.34, 0.4), bis=0.02)
    # frontón (triángulo) de tablas y vidrio
    for q in range(8):
        wq = 2 * Wb * (1 - q * 0.12) - 0.1
        yq = Eh + 0.06 + q * (Rh - Eh) / 8.5
        wd.caja((0, yq, z1 + 0.09), (wq, (Rh - Eh) / 8.5 + 0.02, 0.2), bis=0.01)
    gl.caja((0, Eh + 0.75, z1 + 0.22), (3.2, 1.0, 0.03), bis=0.0)
    for zz in (-1.0, 0, 1.0):
        gr.caja((zz, Eh + 0.75, z1 + 0.24), (0.06, 1.08, 0.05), bis=0.01)
    # cerchas de madera visibles, tirantes de acero y correas
    a = math.atan2(Rh - Eh, Wb)
    sl = math.hypot(Wb + 0.9, Rh - Eh + 0.4)
    for z in [z0 + 0.3, -3.5, 0.0, 3.5, 7.0, z1 - 0.3]:
        for s in (-1, 1):
            wd.caja((s * (Wb / 2), Eh + (Rh - Eh) / 2 + 0.1, z), (math.hypot(Wb, Rh - Eh) + 0.1, 0.26, 0.2), rot=(0, 0, -s * math.degrees(a)), bis=0.015)
            wd.caja((s * 1.9, Eh + (Rh - Eh) * 0.15 + 0.5, z), (1.9, 0.12, 0.1), rot=(0, 0, s * 50), bis=0.012)
        wd.caja((0, Eh + (Rh - Eh) * 0.75, z), (2.4, 0.18, 0.18), bis=0.012)               # collarín sobre la rueda
        wd.caja((0, Eh + (Rh - Eh) * 0.4, z), (0.16, (Rh - Eh) * 0.9, 0.16), bis=0.012)
    wd.caja((0, Rh + 0.1, zc), (0.22, 0.22, L + 1.2), bis=0.02)                                # cumbrera
    for f in (0.3, 0.62):
        for s in (-1, 1):
            wd.caja((s * Wb * f, Eh + (Rh - Eh) * (1 - f) + 0.22 - 0.0, zc), (0.14, 0.14, L + 1.2), bis=0.012)
    for z in [z0 + 0.3, -3.5, 0.0, 3.5, 7.0, z1 - 0.3]:
        for s in (-1, 1):
            wd.caja((s * (Wb + 0.35), Eh + 0.08, z), (0.3, 0.34, 0.3), bis=0.02)                # cabeza de pilar
    for s in (-1, 1):
        wd.caja((s * Wb, Eh + 0.1, zc), (0.38, 0.28, L + 0.1), bis=0.02)                     # solera
    # techo: chapa + k.nevar, con hastiales volados y canalones
    tc = GE("gr")
    _hacer_techo(tc, 2 * Wb + 1.6, a, Eh - 0.05, z0 - 0.75, z1 + 0.9)
    for s in (-1, 1):
        st.caja((s * (Wb + 0.78), Eh - 0.1, zc), (0.12, 0.12, L + 1.4), bis=0.02)                # canalón
        wd.caja((s * (Wb + 0.62), Eh - 0.05, zc), (0.06, 0.2, L + 1.5), bis=0.01)               # tabica
    if det:
        for s in (-1, 1):
            for z in [z0 - 0.6 + i * 0.7 for i in range(22)]:
                st.caja((s * (Wb / 2 + 0.4), Eh + (Rh - Eh) * 0.55 + 0.1, z), (math.hypot(Wb, Rh - Eh) * 0.98, 0.025, 0.03), rot=(0, 0, -s * math.degrees(a)), bis=0.003)
    nevar_grupo(tc, sn, grosor=0.34, res=0.5 if det else 0.9, sem=3, caida=0.8, cornisa=0.7)
    gr.raw(tc.bm)
    if det:
        for s in (-1, 1):
            for i in range(30):
                z = z0 - 0.5 + i * (L + 1.4) / 29
                ln = 0.12 + 0.5 * abs(_ruido(i, 8 + s, 1.5))
                sn.cil((s * (Wb + 0.82), Eh - 0.2 - ln / 2, z), 0.03, ln, "y", 5, r2=0.004, bis=0.0)
    for x in (-2.4, 2.4):                # luces sobre los accesos
        gr.caja((x, ay + 0.65, z1 + 0.34), (0.5, 0.1, 0.22), bis=0.02)
        lit.caja((x, ay + 0.595, z1 + 0.34), (0.42, 0.012, 0.15), bis=0.0)
    # chimenea de ventilación
    st.cil((-Wb * 0.6, Rh - 0.1, z0 + 2.5), 0.2, 1.4, "y", 14, bis=0.01)
    st.cil((-Wb * 0.6, Rh + 0.62, z0 + 2.5), 0.28, 0.07, "y", 14, bis=0.01)
    return fin(G, nombre)


# ------------------------------------------------------------------ MOTRICES Y RETORNOS
def motriz(variante="f", det=True, nombre="motf", H=3.75):
    """Motor con reductor. 'f' (fija): sobre pedestal bajo la rueda. 'd' (desembragable) y 'g' (góndola): caseta de máquinas al fondo."""
    G = grupos(det)
    cn, st, gr, ac, yl, lit = (G[q] for q in ("cn", "st", "gr", "ac", "yl", "lit"))
    if variante == "f":
        gr.cil((0, H - 0.65, 0), 0.26, 0.55, "y", 20, bis=0.012)                                  # reductor bajo el cubo
        st.cil((0, H - 0.65, -0.9), 0.12, 1.2, "z", 14, bis=0.008)                                # árbol
        cn.caja((0, (H - 1.8) / 2, -2.4), (1.5, H - 1.8, 1.9), bis=0.05)                          # pedestal
        gr.caja((0, H - 1.2, -2.4), (1.6, 1.15, 2.0), bis=0.09, seg=2)                            # motor
        for i in range(6):
            for s in (-1, 1):
                st.caja((s * 0.82, H - 1.55 + i * 0.13, -2.4), (0.04, 0.05, 1.3), bis=0.006)
        ac.caja((0, H - 0.78, -2.4), (1.64, 0.14, 2.04), bis=0.03)
        for s in (-1, 1):
            st.cil((s * 0.55, H - 0.55, -3.1), 0.07, 0.1, "y", 10, bis=0.004)                    # cáncamos
        if det:
            for s in (-1, 1):
                for z in (-2.9, -1.9):
                    st.cil((s * 0.78, H - 1.65, z), 0.025, 0.05, "x", 8, bis=0.0)
    elif variante == "d":
        cn.caja((0, 0.7, -6.2), (2.2, 1.4, 2.6), bis=0.06)
        gr.caja((0, 1.9, -6.2), (2.0, 1.1, 2.4), bis=0.1, seg=2)
        for i in range(5):
            for s in (-1, 1):
                st.caja((s * 1.02, 1.55 + i * 0.13, -6.2), (0.04, 0.05, 1.5), bis=0.006)
        ac.caja((0, 2.3, -6.2), (2.04, 0.14, 2.44), bis=0.03)
        for s in (-1, 1):
            lit.caja((s * 0.6, 1.6, -4.98), (0.3, 0.1, 0.02), bis=0.0)
    else:   # góndola
        cn.caja((0, 0.3, -4.2), (2.0, 0.6, 2.4), bis=0.05)
        gr.caja((0, 0.7 + 0.5, -4.2), (1.8, 1.2, 2.2), bis=0.1, seg=2)
        ac.caja((0, 1.15 + 0.3, -4.2), (1.84, 0.14, 2.24), bis=0.03)
        for i in range(5):
            for s in (-1, 1):
                st.caja((s * 0.92, 0.9 + i * 0.13, -4.2), (0.04, 0.05, 1.3), bis=0.006)
    return fin(G, nombre)


def retorno(variante="f", det=True, nombre="retf"):
    """Retorno con carro tensor sobre vigas y contrapeso de hormigón (estación baja)."""
    G = grupos(det)
    cn, st, gr, rb = (G[q] for q in ("cn", "st", "gr", "rb"))
    zi, zf = (-8.0, -1.5) if variante == "f" else (-10.2, -1.5)
    for s in (-1, 1):
        st.caja((s * 0.6, 0.55, -4.3), (0.2, 0.25, 7.6 if variante == "f" else 6.0), bis=0.03)
    for z in ([-1.5, -4.5, -7.5] if variante == "f" else [-2.0, -4.5, -7.0]):
        for s in (-1, 1):
            cn.caja((s * 0.6, 0.25, z), (0.38, 0.5, 0.38), bis=0.04)
    gr.caja((0, 0.75, -1.5 if variante == "f" else -4.5), (1.6, 0.22, 1.5), bis=0.04)             # carro tensor
    if variante == "f":
        st.caja((0, 1.0, -8.0), (0.1, 2.1, 0.1), bis=0.015)
        rb.cil((0, 2.2, -4.0), 0.03, 8, "z", 6, bis=0.0)                                           # cable
        cn.caja((0, 0.8, -8.0), (1.1, 1.5, 1.1), bis=0.06)                                         # contrapeso
    else:
        cn.caja((0, 0.8, -10.2), (1.1, 1.5, 1.1), bis=0.06)
        st.caja((0, 1.0, -10.2), (0.1, 2.0, 0.1), bis=0.015)
        rb.cil((0, 1.6, -7.4), 0.03, 5.6, "z", 6, bis=0.0)
    return fin(G, nombre)


# ------------------------------------------------------------------ PERCHA: torre de polea, andén, pórtico
def ptorre(det=True, nombre="ptorre", hh=5.5):
    """Torre esbelta de celosía con polea inclinada, motor en la cima y cimentación."""
    G = grupos(det)
    cn, st, gr, ac, rb, sn = (G[q] for q in ("cn", "st", "gr", "ac", "rb", "sn"))
    zt = -1.5
    for s in (-1, 1):
        st.cil((s * 0.5, hh / 2, zt), 0.1, hh, "y", 12, r2=0.075, bis=0.006, rot=(0, 0, -s * 2.6))
    y = 0.7
    while y < hh - 0.8:
        w = 1.0 - 0.05 * y / hh
        for sgn in (-1, 1):
            gr.caja((0, y + 0.55, zt), (w * 1.0, 0.04, 0.04), rot=(0, 0, sgn * 35), bis=0.003)
        st.caja((0, y + 1.1, zt), (w, 0.05, 0.05), bis=0.005)
        y += 1.1
    cn.caja((0, 0.1, zt), (1.7, 0.4, 1.1), bis=0.05)
    for s in (-1, 1):
        st.caja((s * 0.5, 0.33, zt), (0.34, 0.06, 0.34), bis=0.008)
    gr.caja((0, hh - 0.3 + 0.07, -0.9), (1.5, 0.12, 1.6), bis=0.03)
    ac.caja((0, hh - 0.12 + 0.07, zt - 0.05), (1.4, 0.1, 0.1), bis=0.02)
    st.caja((0, hh - 0.3 + 0.07, -0.75), (0.16, 0.16, 1.5), bis=0.02)
    gr.caja((0, hh + 0.26, zt), (0.9, 0.5, 0.7), bis=0.07, seg=2)                                # motor en la cima
    sn.esfera((0, hh + 0.55, zt), 0.5, (1.0, 0.2, 0.7), sub=2)
    return fin(G, nombre)


def anden_percha(w2=2.6, z0=-2.5, z1=10, det=True, nombre="andenp"):
    """Andén corto de hormigón con rampa y marcas de espera, para la percha."""
    return E.anden(w2, z0, z1, det, nombre)


def todos(lo=False):
    out = {}
    out["termd"] = termd(True, "termd"); out["termd_lo"] = termd(False, "termd_lo")
    out["termg"] = termg(True, "termg"); out["termg_lo"] = termg(False, "termg_lo")
    out["motf"] = motriz("f", True, "motf"); out["motd"] = motriz("d", True, "motd"); out["motg"] = motriz("g", True, "motg")
    out["retf"] = retorno("f", True, "retf"); out["retd"] = retorno("d", True, "retd")
    out["ptorre"] = ptorre(True, "ptorre")
    out["andenp"] = anden_percha(2.6, -2.5, 10, True, "andenp")
    out["porticop"] = E.portico(5.6, True, "porticop")
    return out
