"""Cara del esquiador v3 a partir de la cabeza realista de Blender Studio (Human Base Meshes, CC0).

La malla base (cabeza de animacion, ojos con esclerotica e iris) se lee del paquete descargado aparte
(EV3_BASEMESH o ~/Documents/ski-beta-assets/...); al repositorio solo llega la cabeza ya integrada en el modelo.
Se encaja bajo casco y antiparras: escala y posicion por los ojos, nariz por debajo del puente de la mascara,
craneo dentro del casco, cuello dentro del buff. El color de la piel se pinta aqui por vertice (tinte): rubor de
frio, labios discretos, sombra de barba, cejas y pelo de nuca y patillas; el poro lo pone el mapa 'piel'.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ev3_base as B
import ev3_util as U
from ev3_base import IH, L, V

NH = len(B.HUESOS)
BASE = "GEO-head_animation_realistic"
RUTA = os.environ.get("EV3_BASEMESH") or os.path.expanduser(
    "~/Documents/ski-beta-assets/human-base-meshes/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend")
OJOS = V(0, .200, 1.340)     # punto medio entre los ojos, detras de la lente
ESCALA = 1.00                 # sobre el tamaño del paquete (la figura del juego es algo cabezona)
CABECEO = 4.0                 # grados, positivo baja la nariz
ALARGA = .006               # se alarga el tercio medio (nariz) para que asome bajo el puente de la mascara
ESTRECHA = .12               # se estrecha la mandibula (la base es ancha para un rostro idealizado)


def _g(d, s):
    return np.exp(-(d / s) ** 2)


def _sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ malla base

def cargar():
    nombres = [BASE] + ["%s.%s.%s" % (BASE, p, s) for p in ("sclera", "iris") for s in "LR"]
    with bpy.data.libraries.load(RUTA, link=False) as (src, dst):
        dst.objects = [n for n in nombres if n in src.objects]
    sc = bpy.context.scene
    for o in dst.objects:
        sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in dst.objects:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))   # con el nivel de multires aplicado
        me.transform(o.matrix_world)
        out[o.name[len(BASE):].strip(".") or "piel"] = (me, o.matrix_world.translation.copy())
    for o in list(dst.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return out


def matriz(centro_ojos):
    giro = Matrix.Rotation(math.pi, 4, "Z")
    cab = Matrix.Rotation(-math.radians(CABECEO), 4, "X")
    return Matrix.Translation(OJOS) @ cab @ Matrix.Diagonal((ESCALA,) * 3 + (1,)) @ giro @ Matrix.Translation(-centro_ojos)


def objeto(nombre, me):
    me.name = nombre
    ob = bpy.data.objects.new(nombre, me)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return B.k._enlazar(ob, "GEO")


# ------------------------------------------------------------------ encaje

MUESCA = .018                 # el hueco de la nariz de la mascara sube 18 mm en el centro


def muesca(P):
    """Hueco de la nariz mas alto en lente, montura y espuma (P en metros, se devuelve copia)."""
    P = np.array(P, dtype=np.float64)
    if P.size:
        P[:, 2] += MUESCA * _g(P[:, 0], .026) * _sm(1.350, 1.295, P[:, 2]) * (P[:, 1] > .12)
    return P


def malla_antiparras(D):
    vs, ts, off = [], [], 0
    for n, f in (("Body_GoggleLens", None), ("Body_GoggleFrame", lambda c: c[:, 1] > .12),
                 ("Body_Collar", lambda c: (c[:, 2] > 1.27) & (c[:, 1] > .12))):
        p = D[n]
        T = p.t
        if f is not None:
            T = T[f(p.v[T].mean(axis=1))]
        vs.append(muesca(p.v))
        ts.append(T + off)
        off += len(p.v)
    return BVHTree.FromPolygons([tuple(map(float, q)) for q in np.concatenate(vs)],
                                [tuple(map(int, t)) for t in np.concatenate(ts)])


def encajar(ob, D):
    """Craneo dentro del casco, cara detras de la mascara y cuello dentro del buff (desplazamientos suavizados)."""
    import ev3_cabeza as H
    P = B.coords(ob)
    Dz = np.zeros_like(P)
    # 1) detras de lente, montura y espuma: rayo hacia delante desde atras de cada punto
    bvh = malla_antiparras(D)
    for i, p in enumerate(P):
        if p[2] < 1.27 or p[2] > 1.42 or p[1] < OJOS.y - .05:
            continue
        hit = bvh.ray_cast(Vector((p[0], p[1] - .06, p[2])), Vector((0, 1, 0)), .2)
        if hit[0] is not None and hit[0].y - .0012 < p[1]:
            Dz[i, 1] = hit[0].y - .0012 - p[1]
    # 2) dentro del casco por encima del borde (cara interna ~1.3 cm bajo la carcasa)
    C = H.C
    for i, p in enumerate(P):
        q = Vector(p) - C
        az = math.degrees(math.atan2(q.x, q.y))
        if p[2] < H.borde_z(az) - .012:
            continue
        el = math.degrees(math.asin(max(-1, min(1, q.z / max(q.length, 1e-6)))))
        lim = H.radio(az, el) - .013
        w = float(_sm(H.borde_z(az) - .012, H.borde_z(az) + .004, p[2]))
        r = (Vector(p) + Vector(Dz[i]) - C).length
        if r > lim:
            nuevo = C + (Vector(p) + Vector(Dz[i]) - C) * (lim / r)
            Dz[i] += (np.array(nuevo) - (p + Dz[i])) * w
    # 3) cuello dentro del buff (eje inclinado del cuello del cuerpo)
    cy = .048 + (P[:, 2] - 1.076) * .299
    dx, dy = P[:, 0], (P[:, 1] - cy) / 1.07
    r = np.hypot(dx, dy)
    th = np.arctan2(dx, dy)
    tope = 1.213 + (1.252 - 1.213) * ((1 - np.cos(th)) / 2) ** .8
    w = _sm(tope + .022, tope - .004, P[:, 2])
    rmax = .0565
    f = np.where(r > rmax, rmax / np.maximum(r, 1e-6), 1.0)
    f = 1 + (f - 1) * w
    Dz[:, 0] += dx * f - dx
    Dz[:, 1] += (dy * f - dy) * 1.07
    # suavizar el campo de desplazamiento para que no queden escalones
    e, deg = vecinos(ob)
    movido = np.linalg.norm(Dz, axis=1) > 1e-6
    for _ in range(6):
        Dz = np.where(movido[:, None], .5 * Dz + .5 * media(Dz, e, deg), Dz)
        Dz = np.where(movido[:, None], Dz, Dz)
    B.poner_coords(ob, P + Dz)
    print("ENCAJE max %.4f n %d" % (np.linalg.norm(Dz, axis=1).max(), movido.sum()), flush=True)


def borde_buff(x, y):
    """Altura del borde superior del buff: 1.213 delante, 1.252 detras (aprox. en el eje del cuello)."""
    th = math.atan2(x, y - .088)
    return 1.213 + (1.252 - 1.213) * ((1 - math.cos(th)) / 2) ** .8


def vecinos(ob):
    e = B.aristas(ob)
    deg = np.zeros(len(ob.data.vertices))
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    return e, np.maximum(deg, 1)


def media(v, e, deg):
    acc = np.zeros_like(v)
    np.add.at(acc, e[:, 0], v[e[:, 1]])
    np.add.at(acc, e[:, 1], v[e[:, 0]])
    return acc / deg[:, None]


def pesos_cuello(P):
    W = np.zeros((len(P), NH), dtype=np.float32)
    t = np.clip((P[:, 2] - 1.205) / .055, 0, 1)
    t = t * t * (3 - 2 * t)
    W[:, IH["Head"]] = t
    W[:, IH["Chest"]] = 1 - t
    return W


def perfil(ob):
    P = B.coords(ob)
    c = np.abs(P[:, 0]) < .003
    for z in np.arange(1.20, 1.46, .01):
        m = c & (np.abs(P[:, 2] - z) < .004)
        if m.any():
            print("PERFIL z%.2f y %.4f" % (z, P[m, 1].max()), flush=True)


# ------------------------------------------------------------------ ojos

def ojos(M, base, T):
    for s in "LR":
        esc = objeto("esclerotica", base["sclera." + s][0])
        iris = objeto("iris", base["iris." + s][0])
        esc.data.transform(T)
        iris.data.transform(T)
        c = T @ base["sclera." + s][1]
        Pi = B.coords(iris)
        eje = Vector(Pi.mean(axis=0)) - c
        eje.normalize()
        ri = max(((Vector(p) - c) - eje * (Vector(p) - c).dot(eje)).length for p in Pi)
        # la cornea del paquete tapa el iris: se abre la esclerotica por delante del iris
        U.borrar_caras(esc, lambda f: (f - c).normalized().dot(eje) > math.cos(math.asin(min(.99, ri / (f - c).length))) * .999)
        P = B.coords(iris)
        d = P - np.array(c)
        a = np.array(eje)
        rad = np.linalg.norm(d - np.outer(d @ a, a), axis=1) / ri
        ang = np.arctan2(d @ np.array(eje.orthogonal().normalized()), d @ np.array(eje.cross(eje.orthogonal()).normalized()))
        col = np.ones((len(P), 4), dtype=np.float32)
        fibra = .85 + .15 * np.sin(ang * 37 + 3 * np.sin(ang * 5)) * np.sin(ang * 23)
        avellana = np.array((.16, .085, .035)) * (1 - _sm(.45, .75, rad))[:, None] + np.array((.075, .060, .030)) * _sm(.45, .75, rad)[:, None]
        rgb = avellana * fibra[:, None]
        rgb = rgb * (1 - .65 * _sm(.82, 1.0, rad))[:, None]                 # anillo limbal
        rgb = rgb * (1 - _sm(.42, .34, rad))[:, None] + np.array((.008, .007, .006)) * _sm(.42, .34, rad)[:, None]
        col[:, :3] = rgb
        iris.data.color_attributes.new("tinte", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.ravel())
        Pe = B.coords(esc)
        de = Pe - np.array(c)
        lado = np.abs(de @ np.array((1, 0, 0)))
        ce = np.ones((len(Pe), 4), dtype=np.float32)
        ce[:, :3] *= (1 - .18 * _sm(.004, .013, lado))[:, None] * np.array((1, .93, .91))   # rojizo hacia las comisuras
        esc.data.color_attributes.new("tinte", "FLOAT_COLOR", "POINT").data.foreach_set("color", ce.ravel())
        M.add(esc, "Eye", hueso="Head")
        M.add(iris, "Iris", hueso="Head")


# ------------------------------------------------------------------ color de la piel

def _mezcla(col, w, rgb):
    col[:, :3] = col[:, :3] * (1 - w[:, None]) + np.array(rgb) * w[:, None]


def tinte(ob):
    """Multiplicador de color por vertice sobre el tono base de Skin."""
    P = B.coords(ob)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    ex, ez = .031, OJOS.z                                   # ojo derecho/izquierdo a +-3.1 cm
    rng = np.random.default_rng(7)
    col = np.ones((len(P), 4), dtype=np.float32)
    col[:, :3] *= (1 + .035 * U.ruido_np(P, 40, 3.0, 3))[:, None]           # manchas suaves
    frente = _sm(.15, .19, y)
    # rubor de frio: mejillas, nariz y orejas
    mej = _g(np.hypot(ax - .040, z - (ez - .036)), .020) * frente
    _mezcla(col, .30 * mej, (1.0, .80, .78))
    nariz = _g(np.hypot(x, z - (ez - .044)), .011) * _sm(.215, .235, y)
    _mezcla(col, .30 * nariz, (1.0, .82, .80))
    # labios discretos: apenas mas rosados y oscuros
    lab = _g(x / .021, 1) * _g((z - (ez - .076)) / .0085, 1) * _sm(.205, .218, y)
    _mezcla(col, .55 * lab, (.84, .62, .60))
    # sombra de barba: mandibula, menton y bigote, sin tocar los labios
    barba = _sm(ez - .046, ez - .062, z) * _sm(.12, .17, y) * (1 - .9 * lab)
    barba *= .75 + .25 * (rng.random(len(P)) > .5)
    _mezcla(col, .34 * barba, (.58, .56, .58))
    # ojeras y cuenca: un poco mas oscuras
    cuenca = _g(np.hypot(ax - ex, (z - ez + .006) * 1.4), .016) * frente
    _mezcla(col, .16 * cuenca, (.78, .68, .70))
    # cejas
    arco = ez + .0135 + .004 * np.cos((ax - .030) / .022 * 1.4) - .004 * _sm(.040, .055, ax)
    ceja = _g((z - arco) / .0042, 1) * _sm(.008, .014, ax) * _sm(.058, .050, ax) * frente
    ceja *= .8 + .2 * (rng.random(len(P)) > .4)
    _mezcla(col, .92 * ceja, (.22, .17, .14))
    # pelo corto: nuca y patillas que asoman bajo el casco
    nuca = _sm(.11, .07, y) * _sm(1.255, 1.285, z)
    patilla = _sm(.064, .074, ax) * _sm(ez - .028, ez - .012, z) * _sm(.15, .125, y)
    _mezcla(col, .85 * np.clip(nuca + patilla, 0, 1), (.30, .23, .18))
    col[:, :3] = np.clip(col[:, :3], 0, 1)
    ob.data.color_attributes.new("tinte", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.ravel())


# ------------------------------------------------------------------ construccion

def construir(M, D):
    base = cargar()
    me, _ = base["piel"]
    centro = (base["sclera.L"][1] + base["sclera.R"][1]) / 2
    T = matriz(centro)
    ob = objeto("cara", me)
    ob.data.transform(T)
    P = B.coords(ob)
    P[:, 2] -= ALARGA * _sm(OJOS.z + .004, OJOS.z - .036, P[:, 2])
    P[:, 0] *= 1 - ESTRECHA * _sm(1.300, 1.225, P[:, 2])          # mandibula y menton mas estrechos
    B.poner_coords(ob, P)
    perfil(ob)
    encajar(ob, D)
    # el cuello termina 1.6 cm dentro del buff (mas abajo asomaba por la espalda de la chaqueta al agacharse)
    U.borrar_caras(ob, lambda c: c.z > 1.45 or c.z < borde_buff(c.x, c.y) - .016)
    P = B.coords(ob)
    print("CARA verts", len(P), "min", P.min(0).round(3), "max", P.max(0).round(3), flush=True)
    tinte(ob)
    M.add(ob, "Skin", W=pesos_cuello(P))
    ojos(M, base, T)
    return ob
