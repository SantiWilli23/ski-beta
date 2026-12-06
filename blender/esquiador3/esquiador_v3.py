"""Esquiador v3: tres versiones mejoradas del esquiador hiperrealista original.

Uso:  blender -b --factory-startup -P blender/esquiador3/esquiador_v3.py -- <volcado.json> <salida> <a|b|c> <modo> [vistas]
modo: 1 formas (arcilla) · 2 color · 3 textura · 4 sombreado · final · export
El volcado es la figura original del juego (buildBody) serializada desde el navegador.
"""
import importlib
import json
import math
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import ev3_base as B  # noqa: E402
import ev3_util as U  # noqa: E402
from ev3_base import L  # noqa: E402

FIJOS = ("Body_SkiNavy", "Body_SkiBase", "Body_SkiEdge", "Body_SkiOrange", "Body_Binding", "Body_Grip", "Mesh_19",
         "Mesh_23", "Body_Metal")


def construir(dump, version, modulos=("cuerpo", "equipo", "cabeza")):
    t = time.time()
    rig, J = B.armadura()
    D = B.leer(dump)
    M = U.Modelo(rig)
    if "cuerpo" in modulos:
        import ev3_cuerpo
        c = ev3_cuerpo.Cuerpo(D, rig, M, version)
        c.chaqueta()
        print("chaqueta", round(time.time() - t, 1), flush=True)
        c.pantalon()
        print("pantalon", round(time.time() - t, 1), flush=True)
        c.cuello()
    if "equipo" in modulos:
        import ev3_equipo
        ev3_equipo.construir(D, rig, M, version)
        print("equipo", round(time.time() - t, 1), flush=True)
    if "cabeza" in modulos:
        import ev3_cabeza
        ev3_cabeza.construir(D, rig, M, version)
        print("cabeza", round(time.time() - t, 1), flush=True)
    piezas = M.juntar()
    for ob, mat, W in piezas:
        me = ob.data
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in [p[0] for p in piezas]:
            bpy.data.objects.remove(o, do_unlink=True)
    return rig, D, piezas


def contexto(D, faltan=()):
    """Lo que el juego conserva del original (esquís, fijaciones, bastones): solo para los renders."""
    obs = []
    for n in FIJOS + tuple(faltan):
        p = D.get(n)
        if p is None:
            continue
        for i, mn in enumerate(p.mats):
            filtro = None
            if n == "Body_Metal":
                filtro = lambda c: c[:, 2] < .13  # noqa: E731
                filtro = lambda c: (c[:, 2] < .125) & ~((np.abs(c[:, 0]) > .172) & (c[:, 2] > .075))  # noqa: E731
            ob = p.objeto("ctx_%s_%s" % (n, mn), mat=mn, col="CTX", filtro=filtro)
            c = U.COLORES.get(mn)
            col = U.lineal(c[0]) if c else p.color[i]
            ob.data.materials.append(B.material_plano("ctx_" + mn, col, c[1] if c else .5, c[2] if c else 0))
            obs.append(ob)
    return obs


def arcilla(piezas):
    m = B.material_plano("arcilla", (.36, .35, .34), .62)
    for ob, mat, W in piezas:
        ob.data.materials.clear()
        ob.data.materials.append(m)
    for o in bpy.data.collections["CTX"].objects:
        o.data.materials.clear()
        o.data.materials.append(m)


def color_base(piezas):
    for ob, mat, W in piezas:
        h, rug, met = U.COLORES.get(mat, ("808080", .6, 0))
        ob.data.materials.clear()
        ob.data.materials.append(B.material_plano(mat, U.lineal(h), rug, met))


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    dump, salida, version, modo = a[:4]
    vistas = a[4].split(",") if len(a) > 4 else ["frente", "34", "lado", "34atras", "torso", "cabeza", "botas", "manos"]
    modulos = tuple(os.environ.get("EV3_MOD", "cuerpo,equipo,cabeza").split(","))
    rig, D, piezas = construir(dump, version, modulos)
    faltan = []
    if "equipo" not in modulos:
        faltan += ["Body_Gloves", "Body_Boots", "Body_BootSole", "Body_BootStrap"]
    if "cabeza" not in modulos:
        faltan += ["Body_Helmet", "Body_GoggleFrame", "Body_GoggleLens"]
    contexto(D, faltan)
    tris = {mat: L.n_tris(ob) for ob, mat, W in piezas}
    print("TRIS", sum(tris.values()), tris, flush=True)
    os.makedirs(salida, exist_ok=True)
    ancho, alto = int(os.environ.get("EV3_W", 600)), int(os.environ.get("EV3_H", 700))
    if modo == "export":
        import ev3_export
        ev3_export.preparar(rig, piezas)
    if modo == "1":
        arcilla(piezas)
    elif modo == "2":
        color_base(piezas)
    else:
        import ev3_material
        ev3_material.aplicar(piezas, D, modo, version)
    if modo == "export":
        import ev3_export
        ev3_export.exportar(rig, piezas, version, salida)
        return
    B.escena_control()
    for ob, mat, W in piezas:
        if mat in os.environ.get("EV3_OCULTA", "").split(","):
            ob.hide_render = True
    if os.environ.get("EV3_RELLENO"):
        bpy.ops.object.light_add(type="AREA", location=(.25, 1.0, 1.1))
        o = bpy.context.object
        o.data.energy, o.data.size = float(os.environ["EV3_RELLENO"]), .5
        o.rotation_euler = (-1.62, 0, 3.14)
    if modo in ("final", "4"):
        import ev3_material
        ev3_material.luces_finales()
    B.renderizar(salida, vistas, ancho, alto, prefijo="%s%s_" % (version, modo))


main()
