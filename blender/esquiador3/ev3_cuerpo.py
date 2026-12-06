"""Chaqueta, pantalón y cuello del esquiador v3.

Parte de la figura original (mismas proporciones), la remalla, separa chaqueta y pantalón con cortes
limpios y les añade pliegues dibujados, gajos, paneles, costuras, cremalleras, bolsillos y puños.
Versiones: a = original refinado, b = chaqueta técnica por capas, c = chaqueta de plumón.
"""
import math
import random

import bpy
import numpy as np

import ev3_base as B
import ev3_util as U
from ev3_base import IH, L, V

PI = math.pi
BRAZOS = [IH[n] for n in ("UpperArmL", "ForearmL", "HandL", "UpperArmR", "ForearmR", "HandR")]
LOGO_F = ((.016, .165, 1.056), (.078, .235, 1.104))
LOGO_B = ((-.070, -.11, 1.054), (.053, -.045, 1.092))


def hombro(s):
    return V(s * .166, .063, 1.141), V(s * .252, .019, .971), V(s * .204, .223, .86)


def pierna(s):
    return V(s * .090, 0, .796), V(s * .114, .184, .503), V(s * .119, .029, .14)


def en_miembro(tres, s, sup, t, ang, lejos=0.12, radio=0.055):
    """Punto sobre la tela de un miembro: t en [0,2] a lo largo (codo/rodilla = 1), ang 0 = delante, 90 = fuera."""
    a, b, c = tres
    pos = a.lerp(b, t) if t <= 1 else b.lerp(c, t - 1)
    m = L.smooth(.8, 1.2, t)
    eje = ((b - a).normalized() * (1 - m) + (c - b).normalized() * m).normalized()
    f = V(0, 1, 0)
    f = (f - eje * eje.dot(f)).normalized()
    o = eje.cross(f).normalized()
    if o.x * s < 0:
        o = -o
    r = math.radians(ang)
    d = f * math.cos(r) + o * math.sin(r)
    loc, n = sup.rayo(pos + d * lejos, -d, lejos)
    if loc is None:
        loc, n = sup.cercano(pos + d * radio)
    return loc


def arco(fn, t, a0, a1, caida=0.0, n=7, onda=0.012):
    """Polilínea que rodea un miembro: de a0 a a1 grados, subiendo/bajando `caida` en t."""
    pts = []
    for i in range(n):
        u = i / (n - 1)
        pts.append(fn(t + caida * (u - .5) + onda * math.sin(u * 9 + t * 40), a0 + (a1 - a0) * u))
    return pts


class Fijo:
    """Fuente de pesos rígida a un hueso (misma interfaz que ev3_base.Fuente)."""

    def __init__(self, hueso):
        self.w = np.zeros(U.NH, dtype=np.float32)
        self.w[IH[hueso]] = 1

    def en(self, co):
        return self.w


class Cuerpo:
    def __init__(self, D, rig, M, version, voxel=0.0046):
        self.D, self.rig, self.M, self.v = D, rig, M, version
        self.fig = D["Body_Figure"]
        self.F = B.Fuente([self.fig])
        base = self.fig.objeto("fig")
        B.soldar(base, 2e-5)
        L.remallar(base, voxel)
        L.suavizar_malla(base, 5 if version != "c" else 7, .55)
        for s in (1, -1):
            # el pliegue interior del codo del original es un surco enmarañado: se alisa antes de arrugar
            U.alisar_zona(base, hombro(s)[1] + V(-s * .018, .040, .012), .075, 26)
        self.base = base
        self.rnd = random.Random({"a": 3, "b": 11, "c": 23}[version])

    # -------------------------------------------------------------- utilidades
    def mat_orig(self, c):
        i = self.F.bvh.find_nearest(c)[2]
        return self.fig.mats[self.fig.tm[i]]

    def pesos(self, ob, alisar=3):
        W = np.zeros((len(ob.data.vertices), U.NH), dtype=np.float32)
        for v in ob.data.vertices:
            W[v.index] = self.F.en(v.co)
        return B.alisar_pesos(ob, W, alisar)

    def peso_brazo(self, c):
        return float(self.F.en(c)[BRAZOS].sum())

    def torso_punto(self, sup):
        def tp(th, z):
            c = V(0, .015 + (z - .8) * .19, z)
            r = math.radians(th)
            d = V(math.sin(r), math.cos(r), 0)
            loc, n = sup.rayo(c + d * .34, -d, .34)
            if loc is None:
                loc, n = sup.cercano(c + d * .12)
            return loc
        return tp

    def frente(self, x, z, atras=False):
        d = V(0, 1 if atras else -1, 0)
        loc, n = self.sup_t.rayo(V(x, .5 if not atras else -.5, z), d, 1.0)
        if loc is None:
            loc, n = self.sup_t.cercano(V(x, .1, z))
        return loc

    # -------------------------------------------------------------- chaqueta
    def chaqueta(self):
        J = U.copiar(self.base, "chaqueta")
        U.cortar(J, (0, 0, .775), (0, 0, -1))

        def cuello(c):
            if c.z > 1.236:
                return True
            if c.z > 1.188 and math.hypot(c.x, c.y - (.048 + (c.z - 1.076) * .299)) < .071:
                return True
            return c.z > 1.15 and self.mat_orig(c) == "Skin"

        U.borrar_caras(J, cuello)
        for s in (1, -1):
            _, E, Wp = hombro(s)
            p = E.lerp(Wp, .80)
            U.cortar(J, p, Wp - E, lambda c, s=s, E=E, Wp=Wp: c.x * s > .15 and c.y > .08 and c.z < .96
                     and L.dist_segmento(c, E.lerp(Wp, .45), E.lerp(Wp, 1.7))[0] < .07)
        U.islas_grandes(J, 600)
        U.recortar_boca(J, lambda c: c.z > 1.14 and abs(c.x) < .14, lambda z: .048 + (z - 1.076) * .299)

        P = B.coords(J)
        N = B.normales(J)
        W0 = self.pesos(J, 2)
        wb = W0[:, BRAZOS].sum(axis=1)
        aw = np.clip((wb - .25) / .5, 0, 1)
        sup = U.sup_de(J)
        sup_t = U.sup_de(J, wb < .45)
        sup_b = {s: U.sup_de(J, (wb > .3) & (P[:, 0] * s > 0)) for s in (1, -1)}
        tp = self.torso_punto(sup_t)
        br = {s: (lambda t, a, s=s: en_miembro(hombro(s), s, sup_b[s], t, a)) for s in (1, -1)}

        H = np.zeros(len(P))
        if self.v == "c":
            H += self.gajos(P, aw)
        else:
            H += U.pliegues(P, N, sup, self.pliegues_chaqueta(tp, br, .9 if self.v == "b" else 1.12))
            H = np.clip(H, -.0052, .0068)
            # en el fondo del codo las arrugas se aplanan para que la tela no se cruce
            for s in (1, -1):
                d = np.linalg.norm(P - np.array(hombro(s)[1] + V(-s * .018, .040, .012)), axis=1)
                H *= .35 + .65 * np.clip((d - .022) / .040, 0, 1)
            H += U.ruido_np(P, 30, 1.0) * .0010 + U.ruido_np(P, 24, 5.0, 2, (1, 1, 2.8)) * .0008
        # nada sobresale bajo los logos (planos originales)
        for caja in (LOGO_F, LOGO_B):
            m = U.caja_suave(P, caja[0], caja[1], .016)
            H = H * (1 - m) + np.minimum(H, 0) * m * .3
        # el bajo sale un poco para montar sobre el pantalón
        H += .0042 * (1 - np.clip((P[:, 2] - .775) / .05, 0, 1))
        B.poner_coords(J, P + N * H[:, None])
        U.decimar(J, .70)

        U.partir(J, (0, 0, 1.126), (0, 0, 1))
        if self.v == "b":
            for s in (1, -1):
                U.partir(J, (s * .112, 0, 0), (1, 0, 0),
                         lambda c, s=s: c.x * s > .06 and c.z < 1.126 and self.peso_brazo(c) < .6)
                _, E, Wp = hombro(s)
                U.partir(J, E.lerp(Wp, .22), Wp - E,
                         lambda c, s=s: c.x * s > .12 and c.z < 1.07 and self.peso_brazo(c) > .5)
        self.boca = U.recortar_boca(J, lambda c: c.z > 1.14 and abs(c.x) < .14,
                                    lambda z: .048 + (z - 1.076) * .299, hasta=.08, veces=4)
        U.doblar_borde(J, lambda c: c.z < .80, .007, (0, 0, 1))
        U.doblar_borde(J, lambda c: c.y > .1 and c.z < .96 and abs(c.x) > .14, .006)
        W = self.pesos(J, 3)
        nr = B.normales(J)
        self.sup_j = U.sup_de(J)
        P = B.coords(J)
        aw2 = W[:, BRAZOS].sum(axis=1)
        self.sup_t = U.sup_de(J, aw2 < .45)
        self.sup_b = {s: U.sup_de(J, (aw2 > .3) & (P[:, 0] * s > 0)) for s in (1, -1)}

        plano_codo = {s: (hombro(s)[1].lerp(hombro(s)[2], .22), (hombro(s)[2] - hombro(s)[1]).normalized()) for s in (1, -1)}

        def clasif(c):
            if c.z > 1.126:
                return "JacketSeam"
            if self.v == "b":
                w = self.peso_brazo(c)
                s = 1 if c.x > 0 else -1
                if .112 < abs(c.x) < .2 and w < .45:
                    return "Collar"
                p, n = plano_codo[s]
                if w > .5 and c.z < 1.07 and (c - p).dot(n) > 0:
                    return "JacketSeam"
            return "Shirt"

        yoke = U.lineas_en_plano(J, (0, 0, 1.126), (0, 0, 1))
        partes = U.separar(J, clasif, "chaqueta")
        for mat, (ob, idx) in partes.items():
            self.M.add(ob, mat, W=W[idx], liso=nr[idx])
        bpy.data.objects.remove(J)
        self.detalles_chaqueta(yoke)

    def pliegues_chaqueta(self, tp, br, fuerza):
        r = self.rnd
        out = []

        def add(pts, amp, w):
            out.append((pts, amp * fuerza * r.uniform(.85, 1.2), w * r.uniform(.9, 1.1)))

        for s in (1, -1):
            dz = r.uniform(-.006, .006)

            def t(*q):
                return [tp(s * a, z + dz) for a, z in q]

            add(t((14, .822), (52, .836), (96, .824)), .0042, .0078)
            add(t((44, .866), (84, .850), (128, .862)), .0048, .0088)
            add(t((26, .902), (58, .878), (82, .866)), .0034, .0075)
            add(t((68, .922), (104, .893), (142, .876)), .0032, .0088)
            add(t((6, .846), (26, .857), (46, .840)), .0024, .0065)
            add(t((120, .928), (150, .906), (176, .914)), .0040, .0098)
            add(t((112, .842), (146, .838), (179, .850)), .0040, .0088)
            add(t((133, .962), (158, .948), (179, .957)), .0026, .0088)
            add(t((74, 1.094), (54, 1.043), (24, 1.020)), .0040, .0078)
            add(t((78, 1.058), (55, .993), (34, .972)), .0032, .0086)
            add(t((104, 1.098), (128, 1.040), (160, 1.014)), .0040, .0098)
            add(t((100, 1.052), (120, .996), (150, .972)), .0028, .0098)
            add(t((60, 1.140), (40, 1.112), (16, 1.118)), .0020, .0070)
            add(t((78, .990), (92, .956), (115, .950)), .0030, .0080)
            add(t((20, .975), (38, .945), (60, .940)), .0018, .0065)
            f = br[s]
            for t0, amp, w in ((.82, .0034, .0070), (.91, .0050, .0072), (1.00, .0056, .0070),
                               (1.09, .0048, .0066), (1.19, .0030, .0064)):
                add(arco(f, t0 + r.uniform(-.015, .015), -95 + r.uniform(-20, 20), 95 + r.uniform(-20, 20),
                         r.uniform(-.12, .12)), amp, w)
            add(arco(f, .93, 112, 248, .10), .0030, .0105)
            add(arco(f, 1.11, 105, 235, -.12), .0027, .0100)
            add(arco(f, 1.27, -150, 20, .16), .0030, .0066)
            add(arco(f, 1.36, 10, 200, -.12), .0036, .0062)
            add(arco(f, 1.44, -80, 130, .10), .0040, .0060)
            add(arco(f, 1.50, 100, 290, -.08), .0030, .0055)
            add(arco(f, .30, -45, 115, .26), .0030, .0080)
            add(arco(f, .55, -130, 35, -.22), .0028, .0078)
            add(arco(f, .70, 35, 210, .16), .0024, .0070)
            add(arco(f, .16, -165, -35, .05), .0034, .0075)
            add(arco(f, .22, 70, 200, -.18), .0022, .0080)
        return out

    # -------------------------------------------------------------- gajos (plumón)
    NIVELES = (.760, .830, .887, .945, 1.002, 1.052, 1.108, 1.166, 1.250)

    def niveles_manga(self):
        return (-.02, .045, .100, .150, .196, .244, .296, .350, .44)

    def gajos(self, P, aw):
        def perfil(s, niveles):
            niv = np.array(niveles)
            i = np.clip(np.searchsorted(niv, s) - 1, 0, len(niv) - 2)
            a, b = niv[i], niv[i + 1]
            u = np.clip((s - a) / (b - a), 0, 1)
            d = np.minimum(np.abs(s - a), np.abs(b - s))
            inflado = np.power(np.clip(np.sin(PI * u), 0, 1), .42)
            return inflado * (1.12 - .26 * u), d

        x, z = P[:, 0], P[:, 2]
        th = np.arctan2(P[:, 0], P[:, 1] - (.015 + (z - .8) * .19))
        zt = z + .010 * np.clip(np.abs(x) / .17, 0, 1) ** 2 + .003 * np.sin(th * 3 + 1.3)
        inf, d = perfil(zt, self.NIVELES)
        Ht = .0112 * inf - .0050 * np.exp(-(d / .0036) ** 2) - .0012
        Ht += .0017 * np.sin(th * 62 + 9 * U.ruido_np(P, 21, 3.0, 2)) * np.exp(-((d - .0065) / .0062) ** 2)
        Ht = np.where(z > 1.20, Ht * .5, Ht)
        Hb = np.zeros(len(P))
        for s in (1, -1):
            S, E, Wp = [np.array(v) for v in hombro(s)]
            mejor = np.full(len(P), 9.0)
            largo = np.zeros(len(P))
            ang = np.zeros(len(P))
            acum = 0.0
            for a, b in ((S, E), (E, Wp)):
                ab = b - a
                Ls = np.linalg.norm(ab)
                t = np.clip((P - a) @ ab / (Ls * Ls), 0, 1)
                q = a + t[:, None] * ab
                dd = np.linalg.norm(P - q, axis=1)
                m = dd < mejor
                mejor = np.where(m, dd, mejor)
                largo = np.where(m, acum + t * Ls, largo)
                e1 = np.cross(ab / Ls, (1, 0, 0))
                e1 /= np.linalg.norm(e1)
                e2 = np.cross(ab / Ls, e1)
                ang = np.where(m, np.arctan2((P - q) @ e2, (P - q) @ e1), ang)
                acum += Ls
            inf, d = perfil(largo + .003 * np.sin(ang * 2 + s), self.niveles_manga())
            h = .0098 * inf - .0048 * np.exp(-(d / .0034) ** 2) - .0014
            h += .0016 * np.sin(ang * 21 + 7 * U.ruido_np(P, 25, 8.0, 2)) * np.exp(-((d - .006) / .0058) ** 2)
            h *= np.clip((.37 - largo) / .03, 0, 1)
            Hb = np.where(P[:, 0] * s > 0, h, Hb)
        H = Ht * (1 - aw) + Hb * aw
        H *= np.clip((z - .778) / .022, 0, 1) * .85 + .15
        H += U.ruido_np(P, 17, 2.0, 2) * .0018 + U.ruido_np(P, 52, 4.0, 2) * .0006
        return H

    # -------------------------------------------------------------- detalles de la chaqueta
    def detalles_chaqueta(self, yoke):
        M, F, v = self.M, self.F, self.v
        sup, sup_t = self.sup_j, self.sup_t
        tp = self.torso_punto(sup_t)
        br = {s: (lambda t, a, s=s: en_miembro(hombro(s), s, self.sup_b[s], t, a)) for s in (1, -1)}
        for cad in yoke:
            U.pespunte(M, sup, cad[::2] if len(cad) > 8 else cad, "JacketSeam", fuente=F, sep=.0052, g=.0012, w=.0024)

        # cremallera central
        eje = [self.frente(0.0001, z) for z in np.linspace(.790, 1.192, 26)]
        if v == "b":
            U.cremallera(M, sup_t, eje, F, ancho=.012, dientes=False, tirador=False)
            tapa = [self.frente(.006, z) for z in np.linspace(.792, 1.150, 22)]
            ob = U.cinta(sup_t, tapa, .026, .0042, expo=5, paso=.003, nombre="tapeta")
            M.add(ob, "Shirt", fuente=F)
            for x in (-.0055, .0175):
                U.pespunte(M, sup_t, [self.frente(x, z) for z in np.linspace(.795, 1.147, 20)], "JacketSeam",
                           fuente=F, sep=.0026, g=.0007, w=.0012, offset=.0032 if x > -.004 else .002)
            for z in (.83, .93, 1.03, 1.135):
                p = self.frente(.008, z)
                U.disco(M, p + V(0, .0042, 0), (0, 1, 0), .0062, .0022, "Metal", fuente=F, alisar=0)
            U.tirador_en(M, self.frente(.001, 1.170) + V(0, .005, 0), (0, 1, 0), (0, 0, -1), F, 1.15)
        else:
            U.cremallera(M, sup_t, eje, F, ancho=.015, offset=.0004 if v == "a" else .0015)
            for s in (-1, 1):
                U.pespunte(M, sup_t, [self.frente(s * .0125, z) for z in np.linspace(.795, 1.185, 22)], "JacketSeam",
                           fuente=F, sep=.003, g=.0008, w=.0014, offset=.0003)

        if v in "ab":
            for s in (1, -1):
                U.pespunte(M, sup_t, [tp(s * 92, z) for z in np.linspace(.802, 1.045, 14)], "JacketSeam", fuente=F)
                U.pespunte(M, sup_t, [tp(s * 143, z) for z in np.linspace(.802, 1.122, 16)], "JacketSeam", fuente=F)
                U.pespunte(M, self.sup_b[s], [br[s](t, -96) for t in np.linspace(.34, 1.55, 18)], "JacketSeam", fuente=F)
                U.pespunte(M, sup, [br[s](.17 + .05 * math.sin(math.radians(a)), a) for a in range(-15, 206, 13)],
                           "JacketSeam", fuente=F)
            U.pespunte(M, sup_t, [tp(a, 1.003 + .012 * math.cos(math.radians(a - 180) * 3)) for a in range(112, 249, 8)],
                       "JacketSeam", fuente=F)
        else:
            for z in self.NIVELES[1:-2]:
                for s in (1, -1):
                    pts = []
                    for a in range(5, 181, 7):
                        th = math.radians(s * a)
                        sx = min(abs(math.sin(th)) * 1.1, 1)
                        pts.append(tp(s * a, z - .010 * sx ** 2 - .003 * math.sin(th * 3 + 1.3)))
                    ob = U.cinta(sup_t, pts, .0024, .0009, offset=.0001, paso=.004, lados=5, nombre="gajo")
                    M.add(ob, "JacketSeam", fuente=F)
            for s in (1, -1):
                S, E, Wp = hombro(s)
                L1 = (E - S).length
                for d in self.niveles_manga()[1:-2]:
                    t = d / L1 if d <= L1 else 1 + (d - L1) / (Wp - E).length
                    pts = [br[s](t, a) for a in range(-180, 181, 12)]
                    ob = U.cinta(self.sup_b[s], pts, .0022, .0008, paso=.004, lados=5, nombre="gajo_manga")
                    M.add(ob, "JacketSeam", fuente=F)

        self.bajo(tp)
        self.punos(br)
        self.bolsillos(tp, br)
        if v == "b":
            self.extras_b(tp, br)

    def bajo(self, tp):
        """Bajo elástico de tela: banda plana con fruncido (sin aros de goma)."""
        pts = [tp(a, .7875) for a in range(-180, 181, 5)]
        ancho = {"a": .021, "b": .018, "c": .024}[self.v]
        ob = U.cinta(self.sup_t, pts, ancho, .0036, offset=.0002, paso=.0021, expo=5, cerrada=True, lados=10,
                     nombre="bajo", perfil=lambda t: 1 + .24 * math.sin(t * 2 * PI * 96) + .12 * math.sin(t * 2 * PI * 17 + 2))
        self.M.add(ob, "Collar", fuente=self.F)
        U.pespunte(self.M, self.sup_t, [tp(a, .7875 + ancho * .56) for a in range(-180, 181, 6)], "JacketSeam",
                   fuente=self.F, sep=.0034, g=.0009, w=.0016, cerrada=True)

    def punos(self, br):
        M, F = self.M, self.F
        for s in (1, -1):
            sb = self.sup_b[s]
            pts = [br[s](1.575, a) for a in range(-180, 181, 12)]
            ob = U.cinta(sb, pts, .025, .0044, offset=.0004, paso=.0019, expo=5, cerrada=True, lados=10, nombre="puno",
                         perfil=lambda t: 1 + .26 * math.sin(t * 2 * PI * 44) + .1 * math.sin(t * 2 * PI * 7))
            M.add(ob, "Collar", fuente=F)
            U.pespunte(M, sb, [br[s](1.49, a) for a in range(-180, 181, 12)], "JacketSeam", fuente=F, sep=.0036,
                       g=.0009, w=.0017, cerrada=True)
            # lengüeta de velcro
            c = br[s](1.56, 62)
            loc, n = sb.cercano(c)
            _, E, Wp = hombro(s)
            eje = (Wp - E).normalized()
            alto = .021 if self.v != "b" else .027
            ob = L.parche(sb, loc + n * .004, n, eje.cross(n), .048 if self.v != "b" else .058, alto, grosor=.0034,
                          borde=.0022, expo=6, offset=.0036, borde_alto=.0012, n=10, nombre="velcro")
            M.add(ob, "Strap", fuente=F)

    def solapa(self, sup, centro, eje, ancho, alto, mat="Shirt", boton=True, grosor=.0042, offset=-.0003):
        loc, n = sup.cercano(centro)
        eje = V(eje).normalized()
        up = n.cross(eje).normalized()
        if up.z < 0:
            up = -up
        ob = L.parche(sup, loc, n, up, ancho, alto, grosor=grosor, borde=.0028, expo=6.5, offset=offset,
                      borde_alto=.0017, n=14, nombre="solapa",
                      deforma=lambda u, w, r: .0016 * max(0, -w) - .0006 * math.cos(u * 3.1) * (1 - r))
        if ob is None:
            return
        self.M.add(ob, mat, fuente=self.F)
        lado = up.cross(n).normalized()
        pts = []
        for i in range(25):
            a = 2 * PI * i / 24
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** (2 / 6.5), ca) * .84
            w = math.copysign(abs(sa) ** (2 / 6.5), sa) * .74
            pts.append(loc + lado * u * ancho * .5 + up * w * alto * .5 + n * .006)
        tmp = U.sup_de(ob)
        U.pespunte(self.M, tmp, pts, "JacketSeam" if mat == "Shirt" else "PantSeam", fuente=self.F, sep=.0001, g=.0006,
                   w=.0011, cerrada=True)
        if boton:
            p, nn = tmp.cercano(loc - up * alto * .16 + n * .008)
            U.disco(self.M, p, nn, .0044, .0018, "Metal", fuente=self.F, alisar=0)

    def bolsillos(self, tp, br):
        M, F, v = self.M, self.F, self.v
        st = self.sup_t
        mas = .0016 if v == "c" else 0
        for s in (1, -1):
            # bolsillo de manos: vivo con cremallera en diagonal
            if v == "b":
                a, b = self.frente(s * .078, .925), self.frente(s * .064, .843)
            else:
                a, b = self.frente(s * .126, .940), self.frente(s * .090, .852)
            pts = [a.lerp(b, i / 6) for i in range(7)]
            U.cremallera(M, st, pts, F, ancho=.011, offset=.0003 + mas)
            lado = (b - a).cross(V(0, 1, 0)).normalized()
            for d in (-.0095, .0095):
                U.pespunte(M, st, [p + lado * d + V(0, .004, 0) for p in pts], "JacketSeam", fuente=F, sep=.0026,
                           g=.0009, w=.0016, offset=mas)
            if v == "a":
                top = self.frente(s * .116, .958)
                self.solapa(st, top, (.93, 0, .37 * s), .062, .024)
        # bolsillo de pecho (derecho; el izquierdo lleva el logo)
        if v in "ac":
            c = self.frente(-.078, 1.083)
            self.solapa(st, c, (1, 0, .05), .064, .026, offset=-.0003 + mas)
            U.cremallera(M, st, [self.frente(-.110 + .064 * i / 5, 1.060) for i in range(6)], F, ancho=.0095,
                         offset=.0003 + mas)
        # bolsillo de manga con parche
        sb = self.sup_b[1]
        loc, n = sb.cercano(br[1](.50, 92))
        S, E, _ = hombro(1)
        eje = (S - E).normalized()
        ob = L.parche(sb, loc, n, eje, .048, .058, grosor=.0036, borde=.003, expo=5, offset=-.0002 + mas,
                      borde_alto=.0012, n=12, nombre="bolsillo_manga")
        M.add(ob, "JacketSeam", fuente=F)
        lado = eje.cross(n).normalized()
        U.cremallera(M, sb, [loc + eje * .036 + lado * (-.026 + .052 * i / 4) + n * .008 for i in range(5)], F,
                     ancho=.0085, offset=mas)

    def extras_b(self, tp, br):
        M, F, st = self.M, self.F, self.sup_t
        for s in (1, -1):
            sb = self.sup_b[s]
            # ventilación bajo la axila
            pts = [tp(s * (72 + 22 * i / 5), 1.078 - .125 * i / 5) for i in range(6)]
            U.cremallera(M, st, pts, F, ancho=.013, offset=.0012)
            for d in (-9, 9):
                U.pespunte(M, st, [tp(s * (72 + d + 22 * i / 5), 1.080 - .128 * i / 5) for i in range(6)], "JacketSeam",
                           fuente=F, sep=.0028, g=.0009)
            S, E, Wp = hombro(s)
            # refuerzo del codo
            loc, n = sb.cercano(br[s](1.02, 165))
            eje = ((E - Wp).normalized() + (S - E).normalized()).normalized()
            ob = L.parche(sb, loc, n, eje, .064, .122, grosor=.0038, borde=.003, expo=3.2, offset=.0002,
                          borde_alto=.0014, n=18, nombre="codera",
                          deforma=lambda u, w, r: .0011 * math.sin(w * 13) ** 8 * (1 - r ** 6))
            M.add(ob, "Collar", fuente=F)
            # refuerzo del hombro
            loc, n = self.sup_j.cercano(br[s](.17, 72))
            ob = L.parche(self.sup_j, loc, n, (S - E).normalized(), .080, .096, grosor=.0038, borde=.003, expo=3.6,
                          offset=.0003, borde_alto=.0014, n=18, nombre="hombrera")
            M.add(ob, "Collar", fuente=F)
            U.pespunte(M, st, [tp(s * 47, z) for z in np.linspace(.802, 1.12, 14)], "JacketSeam", fuente=F)
            U.pespunte(M, sb, [br[s](1.22, a) for a in range(-180, 181, 15)], "JacketSeam", fuente=F, cerrada=True)
        # cremalleras verticales de pecho
        for x, z0, z1 in ((-.084, .980, 1.090), (.098, .968, 1.044)):
            pts = [self.frente(x - .004 * i / 5, z0 + (z1 - z0) * i / 5) for i in range(6)]
            U.cremallera(M, st, pts, F, ancho=.0105, offset=.0006)
            U.pespunte(M, st, [p + V(.013, .004, 0) for p in pts], "JacketSeam", fuente=F)
        self.capucha()

    def capucha(self):
        """Capucha recogida sobre la espalda: bolsa de tela con pliegues, ribete y forro visible arriba."""
        def lomo(x, z):
            loc, n = self.sup_j.rayo(V(x, -.5, min(z, 1.175)), V(0, 1, 0), 1.0)
            y = loc.y if loc is not None else -.02
            if z > 1.175:
                y += (z - 1.175) * .55
            return y

        nx, nz = 54, 34
        filas = []
        for i in range(nx + 1):
            u = i / nx * 2 - 1
            x = u * .097
            zb = 1.098 + .078 * abs(u) ** 2.2
            zt = 1.222 - .020 * u * u
            fila = []
            for j in range(nz + 1):
                v = j / nz
                z = L.mix(zb, zt, v)
                gr = .034 * math.sin(PI * min(v * .86 + .07, 1)) ** .7 * max(0, 1 - abs(u) ** 3.4)
                gr += .0052 * math.sin(v * 17 + u * u * 6) * (1 - abs(u) ** 2) + .0036 * math.sin(u * 8 + v * 5) * math.sin(PI * v)
                gr += L.ruido(V(x, 0, z), 44, 6.0, 2) * .0024
                fila.append(V(x, lomo(x, z) - max(gr, .0015), z))
            filas.append(fila)
        ob = U.loft("capucha", filas, cerrar_u=False)
        cs = U.sup_de(ob)
        self.M.add(ob, "Shirt", fuente=self.F, alisar=4)
        ribete = L.barrido("ribete", [filas[i][0] + V(0, -.002, 0) for i in range(0, nx + 1, 6)], .0058, .0048,
                           lados=14, seg=70, hint=(0, 1, 0), cap=.6)
        self.M.add(ribete, "JacketSeam", fuente=self.F)
        for dv, rad, mat in ((nz, .0105, "Collar"), (nz - 5, .0062, "Shirt")):
            pts = [filas[i][dv] + V(0, -.004, .002) for i in range(0, nx + 1, 6)]
            o = L.barrido("rollo", pts, [.003] + [rad] * (len(pts) - 2) + [.003], lados=14, seg=60, hint=(0, 1, 0))
            L.desplazar(o, lambda co, n, i: L.ruido(co, 70, 2.0, 2) * .0022)
            self.M.add(o, mat, fuente=self.F)
        U.pespunte(self.M, cs, [filas[i][4] for i in range(2, nx - 1, 4)], "JacketSeam", fuente=self.F)
        U.pespunte(self.M, cs, [filas[nx // 2][j] for j in range(3, nz - 4, 3)], "JacketSeam", fuente=self.F)
        for s in (1, -1):
            p0 = V(s * .052, lomo(.052, 1.168) - .035, 1.165)
            p1 = p0 + V(s * .012, -.004, -.052)
            o = L.barrido("cordon", [p0, p0.lerp(p1, .5) + V(0, -.006, 0), p1], .0017, lados=8, seg=14)
            self.M.add(o, "Strap", fuente=self.F)
            o = L.cilindro_biselado("tope", p1, p1 + V(s * .002, 0, -.013), .0042, lados=14, bisel=.0014)
            self.M.add(o, "Metal", fuente=self.F, alisar=0)

    # -------------------------------------------------------------- pantalón
    def pantalon(self):
        Q = U.copiar(self.base, "pantalon")
        U.cortar(Q, (0, 0, .84), (0, 0, 1))
        U.borrar_caras(Q, lambda c: self.peso_brazo(c) > .4 or (abs(c.x) > .17 and c.y > .1 and c.z > .8))
        for s in (1, -1):
            _, K, A = pierna(s)
            p = K.lerp(A, (.503 - .300) / .363)
            U.cortar(Q, p, A - K, lambda c, s=s: c.x * s > 0 and c.z < .44)
        U.islas_grandes(Q, 900)
        for s in (1, -1):
            U.alisar_zona(Q, (s * .068, -.078, .722), .082, 16)
        P, N = B.coords(Q), B.normales(Q)
        sup = U.sup_de(Q)
        sup_p = {s: U.sup_de(Q, P[:, 0] * s > .0015) for s in (1, -1)}
        pn = {s: (lambda t, a, s=s: en_miembro(pierna(s), s, sup_p[s], t, a, .13, .06)) for s in (1, -1)}
        fuerza = {"a": 1.15, "b": 1.0, "c": .95}[self.v]
        r = self.rnd
        lista = []

        def add(pts, amp, w):
            lista.append((pts, amp * fuerza * r.uniform(.85, 1.2), w * r.uniform(.9, 1.1)))

        for s in (1, -1):
            f = pn[s]
            add([f(.03, -80), f(.10, -35), f(.12, 28)], .0042, .0080)
            add([f(.13, -88), f(.23, -38), f(.27, 12)], .0036, .0078)
            add([f(.02, -25), f(.07, 30), f(.05, 82)], .0028, .0070)
            add([f(.25, -95), f(.33, -62), f(.36, -20)], .0022, .0070)
            add(arco(f, .18, 118, 245, .06), .0044, .0100)
            add(arco(f, .28, 135, 225, -.08), .0030, .0090)
            add(arco(f, .66, -85, 45, .14), .0028, .0090)
            add(arco(f, .50, 60, 190, -.20), .0022, .0085)
            for t0, amp, w in ((.83, .0036, .0074), (.915, .0054, .0072), (1.00, .0058, .0070), (1.085, .0052, .0068),
                               (1.175, .0034, .0066)):
                add(arco(f, t0 + r.uniform(-.014, .014), 112 + r.uniform(-18, 18), 248 + r.uniform(-18, 18),
                         r.uniform(-.1, .1)), amp, w)
            add(arco(f, 1.19, -80, 78, .05), .0032, .0075)
            add(arco(f, 1.275, -45, 100, -.10), .0026, .0072)
            add(arco(f, .90, 55, 130, .18), .0028, .0070)
            add(arco(f, 1.10, -130, -55, -.16), .0026, .0070)
            add(arco(f, 1.315, -140, 70, .13), .0034, .0066)
            add(arco(f, 1.375, 20, 235, -.11), .0040, .0063)
            add(arco(f, 1.43, -125, 105, .10), .0042, .0060)
            add(arco(f, 1.475, 85, 300, -.07), .0036, .0056)
        H = U.pliegues(P, N, sup, lista)
        H += U.ruido_np(P, 31, 9.0) * .0010 + U.ruido_np(P, 22, 12.0, 2, (1, 1, 2.6)) * .0008
        z = P[:, 2]
        t = np.where(z < .503, 1 + (.503 - z) / .363, 0)
        H += .0030 * np.clip((t - 1.40) / .12, 0, 1)
        if self.v == "b":
            H += .0050 * np.clip((t - 1.350) / .035, 0, 1)
        for s in (1, -1):
            H -= .0085 * np.exp(-(np.linalg.norm(P - np.array((s * .068, -.115, .720)), axis=1) / .056) ** 2)
        # bajo la chaqueta el pantalón queda metido
        H -= .0052 * np.clip((z - .752) / .024, 0, 1)
        B.poner_coords(Q, P + N * H[:, None])
        U.decimar(Q, .68)
        U.doblar_borde(Q, lambda c: c.z < .42, .007, (0, 0, 1))
        W = self.pesos(Q, 3)
        nr = B.normales(Q)
        P = B.coords(Q)
        self.sup_q = U.sup_de(Q)
        self.sup_p = {s: U.sup_de(Q, P[:, 0] * s > .0015) for s in (1, -1)}
        self.M.add(Q, "Pants", W=W, liso=nr)
        self.detalles_pantalon()

    def detalles_pantalon(self):
        M, F, v = self.M, self.F, self.v
        for s in (1, -1):
            sp = self.sup_p[s]

            def f(t, a, s=s, sp=sp):
                return en_miembro(pierna(s), s, sp, t, a, .13, .06)

            T, K, A = pierna(s)
            U.pespunte(M, sp, [f(t, 94) for t in np.linspace(.08, 1.50, 30)], "PantSeam", fuente=F, g=.0012, w=.0023)
            U.pespunte(M, sp, [f(t, -96) for t in np.linspace(.30, 1.50, 24)], "PantSeam", fuente=F)
            for t0 in (.755, 1.245):
                U.pespunte(M, sp, [f(t0 + .045 * math.cos(math.radians(a) * 1.6), a) for a in range(-96, 97, 12)],
                           "PantSeam", fuente=F)
            U.pespunte(M, sp, [f(t, 180) for t in np.linspace(.22, .74, 10)], "PantSeam", fuente=F)
            # bajo elástico sobre la bota
            ob = U.cinta(sp, [f(1.512, a) for a in range(-180, 181, 10)], .021, .0036, offset=.0003, paso=.0021, expo=5,
                         cerrada=True, lados=10, nombre="bajo_pant",
                         perfil=lambda t: 1 + .22 * math.sin(t * 2 * PI * 60) + .1 * math.sin(t * 2 * PI * 11))
            M.add(ob, "PantCuff", fuente=F)
            U.pespunte(M, sp, [f(1.468, a) for a in range(-180, 181, 12)], "PantSeam", fuente=F, sep=.0034, g=.0009,
                       w=.0016, cerrada=True)
            # cremallera de la boca
            U.cremallera(M, sp, [f(t, 118) for t in np.linspace(1.30, 1.495, 7)], F, ancho=.0095, offset=.0004)
            if v == "a":
                loc, n = sp.cercano(f(.43, 64))
                eje = (K - T).normalized()
                lado = eje.cross(n).normalized()
                if lado.x * s < 0:
                    lado = -lado
                self.solapa(sp, loc, lado, .064, .024, mat="Pants")
                U.cremallera(M, sp, [loc + eje * .020 + lado * (-.030 + .060 * i / 4) + n * .005 for i in range(5)], F,
                             ancho=.009)
                for k_ in (1, -1):
                    U.pespunte(M, sp, [loc + eje * d + lado * .033 * k_ + n * .005 for d in (.02, .05, .085, .11)],
                               "PantSeam", fuente=F)
                U.pespunte(M, sp, [loc + eje * .112 + lado * (-.033 + .066 * i / 4) + n * .005 for i in range(5)],
                           "PantSeam", fuente=F)
            else:
                # rodillera / panel de refuerzo
                loc, n = sp.cercano(f(1.0, 4))
                eje = ((T - K).normalized() + (K - A).normalized()).normalized()
                ob = L.parche(sp, loc, n, eje, .088 if v == "b" else .080, .150 if v == "b" else .125, grosor=.0038,
                              borde=.0032, expo=3.4, offset=.0002, borde_alto=.0014, n=22, nombre="rodillera",
                              deforma=(lambda u, w, r: (.0018 * abs(math.sin(w * 9.5)) ** .5 - .0013) * (1 - r ** 8))
                              if v == "b" else None)
                if ob:
                    so = U.sup_de(ob)
                    M.add(ob, "PantPanel", fuente=F)
                    lado = eje.cross(n).normalized()
                    pts = []
                    for i in range(33):
                        a = 2 * PI * i / 32
                        ca, sa = math.cos(a), math.sin(a)
                        pts.append(loc + lado * math.copysign(abs(ca) ** .6, ca) * .035
                                   + eje * math.copysign(abs(sa) ** .6, sa) * .060 + n * .012)
                    U.pespunte(M, so, pts, "PantSeam", fuente=F, sep=.003, g=.0007, w=.0013, cerrada=True)
                # bolsillo lateral de carga
                loc, n = sp.cercano(f(.46, 80))
                eje = (T - K).normalized()
                ob = L.parche(sp, loc, n, eje, .068, .092, grosor=.0105 if v == "c" else .0074, borde=.0065, expo=5,
                              offset=-.0006, borde_alto=.0016, n=18, nombre="carga")
                if ob:
                    so = U.sup_de(ob)
                    M.add(ob, "PantPanel", fuente=F)
                    lado = eje.cross(n).normalized()
                    self.solapa(so, loc + eje * .036 + n * .014, lado, .072, .026, mat="Pants", offset=0)
                    U.pespunte(M, so, [loc + eje * d + n * .016 for d in (-.034, -.012, .008, .018)], "PantSeam",
                               fuente=F, sep=.004, g=.0008)
                U.cremallera(M, sp, [f(t, -62) for t in np.linspace(.30, .70, 8)], F, ancho=.010, offset=.0004)
            if v == "b":
                # polaina: canto superior, tira de velcro y hebilla
                U.pespunte(M, sp, [f(1.362, a) for a in range(-180, 181, 12)], "PantSeam", fuente=F, sep=.0048,
                           g=.0017, w=.0032, cerrada=True)
                ob = U.cinta(sp, [f(1.435, a) for a in range(-180, 181, 10)], .019, .0040, offset=.0004, paso=.003,
                             expo=6, cerrada=True, lados=9, nombre="tira_polaina")
                M.add(ob, "Strap", fuente=F)
                loc, n = sp.cercano(f(1.435, 72))
                ob = L.parche(sp, loc, n, (0, 0, 1), .034, .027, grosor=.004, borde=.003, expo=5, offset=.0038,
                              borde_alto=.001, n=10, nombre="hebilla_polaina")
                M.add(ob, "Collar", fuente=F)
                U.disco(M, loc + n * .0098, n, .0048, .002, "Metal", fuente=F, alisar=0)
        U.pespunte(M, self.sup_q, [self.sup_q.cercano(V(0, .17, z))[0] for z in (.70, .72, .745, .765)], "PantSeam",
                   fuente=F)

    # -------------------------------------------------------------- cuello
    def cuello(self):
        v = self.v
        ang = np.array([b[0] for b in self.boca])
        br_ = np.array([b[1] for b in self.boca])
        bz_ = np.array([b[2] for b in self.boca])
        # borde de la chaqueta promediado cada 6 grados
        th_t = np.linspace(0, 2 * PI, 61)[:-1]
        rt, zt = [], []
        for t in th_t:
            d = np.abs((ang - t + PI) % (2 * PI) - PI)
            m = d < max(.14, d.min() + .02)
            rt.append(br_[m].max())
            zt.append(np.average(bz_[m]))
        rt, zt = np.array(rt), np.array(zt)
        for _ in range(3):
            rt = np.maximum(rt, (np.roll(rt, 1) + rt + np.roll(rt, -1)) / 3)
            zt = (np.roll(zt, 1) + 2 * zt + np.roll(zt, -1)) / 4
        print("boca r %.3f-%.3f z %.3f-%.3f n %d" % (rt.min(), rt.max(), zt.min(), zt.max(), len(ang)))
        alto_f = {"a": 1.213, "b": 1.220, "c": 1.223}[v]
        alto_a = {"a": 1.252, "b": 1.258, "c": 1.268}[v]
        n = 110

        def punto(th, f, dentro=0.0, extra=0.0):
            bk = (1 - math.cos(th)) / 2
            t = th % (2 * PI)
            re = float(np.interp(t, th_t, rt, period=2 * PI))
            ze = float(np.interp(t, th_t, zt, period=2 * PI))
            z0 = ze - .006
            z1 = L.mix(alto_f, alto_a, bk ** .8)
            z1 = max(z1, ze + .028)
            z = L.mix(z0, z1, f)
            r = float(np.interp(f, [0, .16, .34, .62, 1.0], [.081, .0765, .0705, .0665, .0685]))
            r += max(0.0, re + .0045 - .081) * (1 - L.smooth(.12, .6, f))
            if v == "c" and f > .08:
                r += .0085 * abs(math.sin(PI * f * 2.0)) ** .45 - .002
            r += .0016 * math.sin(th * 9 + f * 8) * (.3 + bk) * math.sin(PI * f)
            r += .0014 * math.sin(f * 21 + math.sin(th * 3) * 2) * bk
            r += .002 * L.ruido(V(math.sin(th), math.cos(th), f), 3.0, 1.0, 2) + extra - dentro
            p = V(r * math.sin(th), .048 + (z - 1.076) * .299 + r * 1.07 * math.cos(th) + .001, z)
            return p

        gr = .0125 if v == "c" else .0082
        fuera, dentro = [], []
        for i in range(n):
            th = 2 * PI * i / n
            f_ext = [punto(th, j / 22) for j in range(23)]
            arriba = []
            a, b = punto(th, 1.0), punto(th, 1.0, gr)
            c, rad = (a + b) / 2, (a - b) / 2
            for q in range(1, 6):
                g = PI * q / 6
                arriba.append(c + rad * math.cos(g) + V(0, 0, rad.length * math.sin(g)))
            f_int = [punto(th, j / 12, gr) for j in range(12, 1, -1)]
            fuera.append(f_ext)
            dentro.append([f_ext[-1]] + arriba + f_int)
        o1 = U.loft("cuello_fuera", fuera, cerrar_u=False, cerrar_v=True)
        o2 = U.loft("cuello_dentro", dentro, cerrar_u=False, cerrar_v=True)
        s1 = U.sup_de(o1)
        self.M.add(o1, "Shirt" if v == "c" else "Collar", hueso="Chest")
        self.M.add(o2, "Collar", hueso="Chest")
        F = Fijo("Chest")
        U.cremallera(self.M, s1, [punto(0.0, f, extra=.001) for f in np.linspace(.02, .93, 10)], F, ancho=.0105,
                     tirador=False, offset=.0006 if v != "c" else .0016)
        for f in ((.90,) if v != "c" else (.5, .94)):
            U.pespunte(self.M, s1, [punto(2 * PI * i / 60, f) for i in range(61)],
                       "JacketSeam" if v == "c" else "GloveSeam", fuente=F, sep=.0032 if v != "c" else .0018, g=.0009,
                       w=.0016, cerrada=True)
        if v == "b":
            U.pespunte(self.M, s1, [punto(2 * PI * i / 60, .30) for i in range(61)], "GloveSeam", fuente=F, cerrada=True)
