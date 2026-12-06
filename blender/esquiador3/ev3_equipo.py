"""Equipo del esquiador v3: botas de carcasa con hebillas, guantes y piezas metálicas de las fijaciones."""
import math

import numpy as np
from mathutils import Matrix, Vector

import ev3_base as B
import ev3_util as U
from ev3_base import IH, L, V, k

PI = math.pi
NH = len(B.HUESOS)
# recorrido de la caña (y, z, x) de abajo arriba
CANA = [(.030, .115, .119), (.048, .160, .119), (.062, .210, .119), (.082, .260, .118), (.098, .310, .117),
        (.108, .345, .116)]


def lado_nombre(s):
    return "L" if s > 0 else "R"


def pesos_bota(s):
    d = lado_nombre(s)

    def fn(P):
        W = np.zeros((len(P), NH), dtype=np.float32)
        t = np.clip((P[:, 2] - .15) / .06, 0, 1)
        t = t * t * (3 - 2 * t)
        W[:, IH["Shin" + d]] = t
        W[:, IH["Foot" + d]] = 1 - t
        return W
    return fn


def eje_cana(s, z):
    zs = [c[1] for c in CANA]
    return V(s * float(np.interp(z, zs, [c[2] for c in CANA])), float(np.interp(z, zs, [c[0] for c in CANA])), z)


def punto_cana(sup, s, z, a):
    """Punto de la caña a la altura z y ángulo a (0 delante, 90 fuera)."""
    c = eje_cana(s, z)
    r = math.radians(a)
    d = V(s * math.sin(r), math.cos(r), 0)
    loc, n = sup.rayo(c + d * .2, -d, .25)
    if loc is None:
        loc, n = sup.cercano(c + d * .07)
    return loc, n


def punto_pie(sup, s, y, a):
    """Punto del empeine en el corte y; a = 0 arriba, 90 fuera."""
    c = V(s * .119, y, .074)
    r = math.radians(a)
    d = V(s * math.sin(r), 0, math.cos(r))
    loc, n = sup.rayo(c + d * .2, -d, .25)
    if loc is None:
        loc, n = sup.cercano(c + d * .06)
    return loc, n


def bloque(M, nombre, p, tang, n, tam, mat, bis=None, seg=2, alto=0.0, **kw):
    """Caja biselada apoyada en la superficie: tam = (a lo largo, a lo ancho, grueso)."""
    n = V(n).normalized()
    t = (V(tang) - n * V(tang).dot(n)).normalized()
    sd = n.cross(t).normalized()
    o = L.caja_biselada(nombre, (0, 0, 0), tam, bisel=bis or min(tam) * .28, seg=seg)
    m = Matrix((t, sd, n)).transposed().to_4x4()
    m.translation = V(p) + n * alto
    o.data.transform(m)
    M.add(o, mat, **kw)
    return o


def varilla(M, p0, p1, r, mat, **kw):
    o = L.cilindro_biselado("varilla", V(p0), V(p1), r, r, lados=8, bisel=r * .4)
    M.add(o, mat, **kw)


def hebilla(M, sup, pf, s, fn, a_cincha=(-62, 62)):
    """Hebilla de bota: cincha, cremallera dentada, puente de alambre, palanca con bisagra y remaches.

    pf(a) -> (punto, normal); a positivo hacia fuera.
    """
    a0, a1 = a_cincha
    pts = [pf(a)[0] for a in np.linspace(a0, a1, 15)]
    M.add(U.cinta(sup, pts, .0165, .0036, offset=.0004, paso=.004, expo=5, lados=7), "BootStrap", fn=fn)
    M.add(U.cinta(sup, pts, .0045, .0012, offset=.0036, paso=.005, expo=3, lados=5), "Strap", fn=fn)

    def marco(a, h=0.0):
        p, n = pf(a)
        q, _ = pf(a + 4)
        o, _ = pf(a - 4)
        return p + n * h, (q - o).normalized(), n

    # cremallera: placa y dientes
    base = [pf(a)[0] for a in np.linspace(-48, -14, 6)]
    M.add(U.cinta(sup, base, .0125, .0016, offset=.0038, paso=.003, expo=6, lados=7), "Metal", fn=fn)
    for a in np.linspace(-45, -18, 6):
        p, t, n = marco(a, .0060)
        bloque(M, "diente_h", p, t, n, (.0022, .0128, .0030), "Metal", bis=.0007, seg=1, fn=fn)
    # puente de alambre
    for lado in (-1, 1):
        ruta = []
        for a in np.linspace(-27, 34, 8):
            p, t, n = marco(a)
            ruta.append(p + n.cross(t).normalized() * lado * .0054)
        M.add(U.cinta(sup, ruta, .0025, .0024, offset=.0074, paso=.0065, expo=2, lados=5, hundir=-.0001),
              "Metal", fn=fn)
    p, t, n = marco(-27, .0086)
    sd = n.cross(t).normalized()
    varilla(M, p - sd * .0066, p + sd * .0066, .0016, "Metal", fn=fn)
    # palanca: cuerpo, nervio, uña y bisagra
    p, t, n = marco(46, .0096)
    bloque(M, "palanca", p, t, n, (.030, .0165, .0058), "Metal", bis=.0022, fn=fn)
    bloque(M, "nervio", p + n * .0033, t, n, (.021, .0052, .0022), "BootStrap", bis=.0009, fn=fn)
    bloque(M, "una", p + t * .0168 + n * .0022, t + n * .5, n, (.0070, .0140, .0030), "Metal", bis=.0012, fn=fn)
    p, t, n = marco(62, .0066)
    sd = n.cross(t).normalized()
    varilla(M, p - sd * .0098, p + sd * .0098, .0031, "Metal", fn=fn)
    bloque(M, "base_palanca", p - n * .0028, t, n, (.0140, .0180, .0030), "BootStrap", fn=fn)
    for a in (a0 + 4, a1 - 3):
        p, n = pf(a)
        U.disco(M, p + n * .0040, n, .0036, .0024, "Metal", fn=fn)


def bota(M, s, version):
    fn = pesos_bota(s)
    x = s * .119
    # carcasa inferior
    ruta = [(x, y, z) for y, z in ((-.046, .092), (-.012, .097), (.040, .101), (.090, .093), (.140, .081), (.188, .071),
                                   (.206, .066))]
    base = L.barrido("carcasa", ruta, [.049, .061, .063, .064, .062, .052, .043], [.040, .054, .061, .052, .040, .030, .025],
                     expo=2.7, lados=44, seg=52, hint=(1, 0, 0), cap=.30)

    def surcos(co, n, i):
        h = 0.0
        # línea de molde lateral, refuerzo de puntera y de talón
        h -= .0015 * math.exp(-((co.z - (.066 - .03 * (co.y - .03))) / .0019) ** 2) * abs(n.x)
        h += .0016 * math.exp(-((co.z - .054) / .006) ** 2) * abs(n.x)
        h -= .0013 * math.exp(-((co.y - (.172 + .35 * (co.z - .07))) / .0018) ** 2)
        h -= .0012 * math.exp(-((co.y - (-.020 - .45 * (co.z - .09))) / .0018) ** 2)
        h += .0016 * L.smooth(.176, .188, co.y) + .0014 * L.smooth(-.028, -.042, co.y)
        h += .00035 * L.ruido(co, 70, 3.0 + s, 2)
        return h

    L.desplazar(base, surcos)
    sup_c = U.sup_de(base)
    M.add(base, "Boots", fn=fn)
    # caña
    cana = L.barrido("cana", [(s * cx, y, z) for y, z, cx in CANA], [.0575, .0615, .0625, .0640, .0645, .0620],
                     [.0690, .0715, .0700, .0695, .0695, .0655], expo=2.35, lados=48, seg=52, hint=(1, 0, 0),
                     tapas=(False, True), cap=.35)

    def molde(co, n, i):
        c = eje_cana(s, co.z)
        a = math.degrees(math.atan2((co.x - c.x) * s, co.y - c.y))
        h = 0.0
        # solape delantero de las dos aletas de la caña
        h += .0024 * L.smooth(-15.5, -12.0, a) * (1 - L.smooth(14, 40, a))
        # nervios traseros
        h += .0022 * math.exp(-((abs(a) - 148) / 7.0) ** 2) * L.smooth(.14, .19, co.z)
        h -= .0012 * math.exp(-((abs(a) - 112 + 160 * (co.z - .22)) / 2.4) ** 2)
        h += .00035 * L.ruido(co, 70, 9.0 + s, 2)
        return h

    L.desplazar(cana, molde)
    sup_k = U.sup_de(cana)
    M.add(cana, "Boots", fn=fn)

    def anillo(z_de_a, ancho, grosor, mat, offset, a0=-180, a1=180, n=48, cerrada=True, expo=5):
        pts = [punto_cana(sup_k, s, z_de_a(a), a)[0] for a in np.linspace(a0, a1, n, endpoint=not cerrada)]
        M.add(U.cinta(sup_k, pts, ancho, grosor, offset=offset, paso=.004, expo=expo, cerrada=cerrada, lados=7), mat, fn=fn)

    # labio inferior de la caña (monta sobre la carcasa)
    anillo(lambda a: .139 + .018 * math.cos(math.radians(a)), .0085, .0038, "Boots", -.0006)
    # correa superior de velcro con su hebilla
    anillo(lambda a: .283 + .004 * math.cos(math.radians(a)), .027, .0044, "BootStrap", .0006)
    anillo(lambda a: .283 + .004 * math.cos(math.radians(a)), .019, .0010, "Strap", .0046, -70, 44, 20, False)
    p, n = punto_cana(sup_k, s, .286, 50)
    q, _ = punto_cana(sup_k, s, .286, 62)
    bloque(M, "hebilla_velcro", p + n * .0070, q - p, n, (.017, .034, .0050), "Metal", bis=.0016, fn=fn)
    bloque(M, "hueco_velcro", p + n * .0094, q - p, n, (.008, .024, .0016), "Strap", fn=fn)
    # hebillas: dos en la caña y dos en el empeine
    for z in (.192, .238):
        hebilla(M, sup_k, lambda a, z=z: punto_cana(sup_k, s, z, a), s, fn, (-64, 70))
    for y in (.070, .128):
        hebilla(M, sup_c, lambda a, y=y: punto_pie(sup_c, s, y, a), s, fn, (-66, 70))
    # remaches de giro de la caña (los dos lados)
    for a in (92, -92):
        p, n = punto_cana(sup_k, s, .132, a)
        U.disco(M, p + n * .0012, n, .0105, .0036, "Metal", fn=fn)
        U.disco(M, p + n * .0042, n, .0046, .0024, "BootStrap", fn=fn)
    # franja de color y rejilla de dos tornillos
    pts = [sup_c.rayo(V(x + s * .2, y, z), (-s, 0, 0), .25)[0] for y, z in ((-.030, .080), (.010, .083), (.050, .082),
                                                                            (.100, .076), (.150, .070))]
    M.add(U.cinta(sup_c, pts, .0085, .0012, offset=.0010, paso=.004, expo=6, lados=7), "SkiOrange", fn=fn)
    for y, z in ((-.022, .105), (.168, .066)):
        loc, n = sup_c.rayo(V(x + s * .2, y, z), (-s, 0, 0), .25)
        U.disco(M, loc + n * .0006, n, .0040, .0018, "Metal", fn=fn)
    # suela: bloque con puntera y talón de enganche, y tacos
    pl = [(x, y, .0405) for y in (-.052, -.030, .004, .050, .090, .130, .170, .200, .212)]
    suela = L.barrido("suela", pl, [.037, .054, .060, .062, .061, .056, .046, .035, .026], .0095, expo=7, lados=30,
                      seg=40, hint=(1, 0, 0), cap=.25)
    L.desplazar(suela, lambda co, n, i: -.0014 * math.exp(-((co.z - .0405) / .0014) ** 2) * (abs(n.x) + abs(n.y) > .5))
    M.add(suela, "BootSole", fn=fn)
    for nombre, c, tam in (("labio_punta", (x, .214, .0385), (.044, .018, .0125)),
                           ("labio_talon", (x, -.056, .0385), (.052, .016, .0135))):
        M.add(L.caja_biselada(nombre, c, tam, bisel=.0022, seg=2), "BootSole", fn=fn)
    for y in np.linspace(-.036, .186, 10):
        if .045 < y < .075:
            continue
        for lx in (-1, 1):
            w = float(np.interp(y, [-.036, .05, .12, .186], [.048, .058, .054, .034]))
            M.add(L.caja_biselada("taco", (x + lx * (w - .006), y, .0335), (.019, .0125, .0090), bisel=.0017, seg=1,
                                  giro=(0, 0, lx * s * .22)), "BootSole", fn=fn)
    M.add(L.caja_biselada("placa_talon", (x, -.0605, .052), (.030, .008, .015), bisel=.0016, seg=1), "Metal", fn=fn)


def guante(M, D, s, version):
    d = lado_nombre(s)
    hueso = "Hand" + d
    E = V(s * .252, .019, .971)
    H = V(s * .204, .223, .86)
    eje = H - E

    def t_de(c):
        return (c - E).dot(eje) / eje.length_squared

    ob = D["Body_Gloves"].objeto("mano" + d, col="GEO",
                                 filtro=lambda c, s=s: (c[:, 2] < 1.1) & (c[:, 0] * s > 0))
    L.remallar(ob, .0023)
    L.suavizar_malla(ob, 3, .5)
    U.cortar(ob, E + eje * .80, -eje)
    U.islas_grandes(ob, 300)
    U.decimar(ob, .55)
    L.desplazar(ob, lambda co, n, i: .0006 * L.ruido(co, 95, 2.0 + s, 3) + .00045 * L.ruido(co, 230, 7.0, 2))
    sup = U.sup_de(ob)
    M.add(ob, "Gloves", hueso=hueso)
    F = _fijo(hueso)
    # protectores de nudillo, uno por dedo
    for i in range(4):
        p, n = sup.cercano(V(s * .204, .300, .8415 + .0203 * i))
        o = L.elipsoide("nudillo", (0, 0, 0), (.0100, .0072, .0028), sub=2)
        n = V(n).normalized()
        t = (V(s, -.25, 0) - n * V(s, -.25, 0).dot(n)).normalized()
        m = Matrix((t, n.cross(t).normalized(), n)).transposed().to_4x4()
        m.translation = p - n * .0004
        o.data.transform(m)
        M.add(o, "Strap", hueso=hueso)
        # costura a lo largo del dedo
        ruta = [sup.cercano(V(s * x, y, .8415 + .0203 * i + .0052))[0]
                for x, y in ((.168, .245), (.178, .268), (.192, .285), (.214, .285), (.236, .272), (.246, .252))]
        M.add(U.cinta(sup, ruta, .0013, .0008, paso=.004, lados=4, hundir=.0004), "GloveSeam", fuente=F, alisar=0)
    # protector del dorso con tres nervios
    pz = L.parche(sup, (s * .236, .214, .884), (s, .12, 0), (0, .45, 1), .042, .068, grosor=.0062, borde=.0065, expo=3.2,
                  borde_alto=.0007, n=18, nombre="dorso",
                  deforma=lambda u, w, r: .0017 * max(0.0, math.cos(w * 3.2 * PI)) * max(0.0, 1 - r ** 4))
    M.add(pz, "Strap", hueso=hueso)
    ring = [sup.cercano(V(s * (.236 + .0), .214 + .027 * math.cos(a), .884 + .040 * math.sin(a)))[0]
            for a in np.linspace(0, 2 * PI, 22)]
    U.pespunte(M, sup, ring, "GloveSeam", fuente=F, sep=.0028, g=.0008, w=.0014)
    # manga larga del guante (encima del puño de la chaqueta)
    ts = (.655, .715, .775, .845, .915)
    man = L.barrido("manopla" + d, [E + eje * t for t in ts], [.0560, .0548, .0512, .0462, .0385],
                    [.0555, .0540, .0500, .0440, .0360], expo=2.1, lados=44, seg=38, hint=(0, 0, 1), tapas=(False, False))
    q1 = V(s * .5, .2, 1).normalized()

    def arrugas(co, n, i):
        t = t_de(co)
        r = co - (E + eje * t)
        a = math.atan2(r.dot(eje.normalized().cross(q1)), r.dot(q1))
        h = .0017 * math.sin((t - .83) * 150 + 1.3 * math.sin(a * 2 + s)) * math.exp(-((t - .845) / .032) ** 2)
        h += .0010 * math.sin((t - .73) * 120 + 2.0 * math.sin(a * 3)) * math.exp(-((t - .735) / .028) ** 2)
        h += .0011 * L.ruido(co, 42, 4.0 + s, 3)
        return h

    L.desplazar(man, arrugas)
    sm = U.sup_de(man)
    U.doblar_borde(man, lambda c: t_de(c) < .70, .0042)
    M.add(man, "Gloves", hueso=hueso)
    e1 = (q1 - eje.normalized() * q1.dot(eje.normalized())).normalized()
    e2 = eje.normalized().cross(e1) * s

    def aro(t, a):
        r = math.radians(a)
        dr = e1 * math.cos(r) + e2 * math.sin(r)
        c = E + eje * t
        loc, n = sm.rayo(c + dr * .15, -dr, .2)
        if loc is None:
            loc, n = sm.cercano(c + dr * .05)
        return loc, n

    def banda(t, ancho, grosor, mat, offset=0.0, a0=0, a1=360, cerrada=True, onda=0.0):
        pts = [aro(t + onda * math.sin(math.radians(a)), a)[0] for a in np.linspace(a0, a1, 44, endpoint=not cerrada)]
        M.add(U.cinta(sm, pts, ancho, grosor, offset=offset, paso=.0036, expo=5, cerrada=cerrada, lados=7), mat, hueso=hueso)

    # ribete elástico de la boca, costuras y correa de muñeca
    banda(.678, .0105, .0021, "GloveSeam")
    U.pespunte(M, sm, [aro(.712, a)[0] for a in np.linspace(0, 360, 40)], "GloveSeam", fuente=F, sep=.0026, g=.0008,
               w=.0014)
    banda(.802, .0175, .0040, "Strap", .0004)
    banda(.802, .0120, .0013, "GloveSeam", .0044, -95, 55, False)
    p, n = aro(.802, 68)
    q, _ = aro(.802, 82)
    bloque(M, "pasador", p + n * .0062, q - p, n, (.0125, .0235, .0048), "Metal", bis=.0015, hueso=hueso)
    bloque(M, "hueco", p + n * .0086, q - p, n, (.0052, .0155, .0016), "Strap", hueso=hueso)
    p, n = aro(.802, 100)
    q, _ = aro(.802, 112)
    bloque(M, "cola", p + n * .0058, q - p, n, (.022, .0130, .0022), "Strap", hueso=hueso)
    for a in (32, -38, 168):
        U.pespunte(M, sm, [aro(t, a + 14 * (t - .75))[0] for t in np.linspace(.70, .90, 9)], "GloveSeam", fuente=F,
                   sep=.0024, g=.0008, w=.0013)
    # cordón de ajuste con tope
    p0, n0 = aro(.668, 118)
    p1 = p0 + n0 * .012 + V(0, .004, -.020)
    p2 = p1 + V(s * .001, .005, -.016)
    for a, b in ((p0, p1), (p1, p2)):
        varilla(M, a, b, .0015, "Strap", hueso=hueso)
    M.add(L.cilindro_biselado("tope", p1 + V(0, 0, .004), p1 - V(0, -.001, .008), .0046, .0040, lados=14, bisel=.0013),
          "BootStrap", hueso=hueso)


class _Fuente:
    def __init__(self, hueso):
        self.w = np.zeros(NH, dtype=np.float32)
        self.w[IH[hueso]] = 1

    def en(self, co):
        return self.w


def _fijo(hueso):
    return _Fuente(hueso)


def fijaciones(M, D):
    """Piezas metálicas bajas de las fijaciones originales (el juego oculta Body_Metal entero)."""
    p = D["Body_Metal"]

    def filtro(c):
        return (c[:, 2] < .125) & ~((np.abs(c[:, 0]) > .172) & (c[:, 2] > .075))

    for s in (1, -1):
        ob = p.objeto("fij" + lado_nombre(s), col="GEO", filtro=lambda c, s=s: filtro(c) & (c[:, 0] * s > 0))
        B.soldar(ob)
        M.add(ob, "Metal", hueso="Foot" + lado_nombre(s))


def construir(D, rig, M, version):
    for s in (1, -1):
        bota(M, s, version)
        guante(M, D, s, version)
    fijaciones(M, D)
