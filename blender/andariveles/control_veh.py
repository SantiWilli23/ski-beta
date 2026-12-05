"""Render de control de los vehículos: los 8 pasos del plan, en fila bajo un cable.
blender -b --factory-startup -P control_veh.py -- <salida> <pct> <muestras> <modo> [encuadre]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas import Grupo, k  # noqa: E402
import vehiculos as V  # noqa: E402

ENC = (sys.argv[sys.argv.index("--") + 5] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 5 else "todos")
k.iniciar(1600, 900)
ORDEN = ["fija2", "fija4", "desemb4", "gondola", "percha"] if ENC == "todos" else [ENC]
M = V.todo(True)
SEP = 5.4
for n in list(M):
    if n not in ORDEN:
        for o in M[n]:
            bpy.data.objects.remove(o, do_unlink=True)
M = {n: M[n] for n in ORDEN}
for o in M.get("percha", []):      # percha recogida: barra bajo la caja del resorte y platillo en su extremo
    if "bar_" in o.name:
        o.location.z -= 0.7
    if "plat_" in o.name:
        o.location.z -= 1.7
V.colocar(M, ORDEN, SEP)
todos = [o for n in ORDEN for o in M[n]]

# ---- escena: nieve, cable y torre lejana
Z0 = -4.4   # altura de la nieve bajo el cable (el juego sube el cable ~9 m; aquí 4,4 m basta para encuadrar)
suelo = k.terreno("GEO-suelo", tam=70, res=520, alto=0.12, semilla=3)
suelo.location.z = Z0
HERO = {'fija4': ((3.9, -5.6, -1.2), (0, 0, -2.2), 55), 'desemb4': ((3.9, -5.6, -1.2), (0, 0, -2.2), 55), 'fija2': ((2.8, -4.4, -1.2), (0, 0, -2.2), 55),
        'gondola': ((4.6, -6.2, -1.0), (0, 0, -1.9), 55), 'percha': ((1.5, -2.2, -0.5), (-0.3, 0, -0.5), 55)}
if ENC == 'todos':
    k.camara((1.5, -23, -0.9), (0, 0, -2.0), lente=32)
else:
    p, o, l = HERO[ENC]
    k.camara(p, o, lente=l)
cables = []
for n in ORDEN:
    x = M[n][0].location.x
    c = k.tubo('GEO-cable', [(x, -20, 0), (x, -6, 0), (x, 6, 0), (x, 20, 0)], [0.04] * 4, seg=40, lados=24, lobulos=1, hondo=0.0, giro=0, rugosidad=0.0)
    cables.append(c)
cable = cables[0]
k.cerrar_paso(1, "formas")

# ---- PASO 2
TINT = {"fija2": "#6f7c8c", "fija3": "#6f7c8c", "fija4": "#6f7c8c", "desemb2": "#1f3a6b", "desemb3": "#1f3a6b", "desemb4": "#1f3a6b", "gondola": "#b3262a", "percha": "#7b746c"}
BASE = dict(metal="#a3acb6", dark="#262c36", glass="#3c5068", fabric="#243252")
for n in ORDEN:
    for o in M[n]:
        kd = o["kind"]
        k.color_base(o, TINT[n] if kd == "paint" else (TINT[n] if kd == "fabric" and n.startswith("fija") else BASE[kd]))
k.color_base(suelo, "#dfe6ee")
[k.color_base(c, "#1f262e") for c in cables]
k.cerrar_paso(2, "color")

# ---- PASO 3
TX = dict(metal=("metal", 1.2), dark=("fibra", 1.5), glass=("metal", 0.15), fabric=("fibra", 2.5), paint=("metal", 0.7))
for n in ORDEN:
    for o in M[n]:
        t, e = TX[o["kind"]]
        k.textura(o, t, escala=e * 3, semilla=len(o.name))
k.textura(suelo, "nieve", escala=1.2)
[k.textura(c, "fibra", escala=2) for c in cables]
k.cerrar_paso(3, "textura")

# ---- PASO 4
SH = dict(metal=dict(rugosidad=(0.28, 0.5), cavidad=0.55, metalico=True), paint=dict(rugosidad=(0.35, 0.6), cavidad=0.5, barniz=0.45),
          dark=dict(rugosidad=(0.55, 0.85), cavidad=0.5), glass=dict(rugosidad=(0.03, 0.08), cavidad=0.0, barniz=1.0), fabric=dict(rugosidad=(0.8, 0.95), cavidad=0.5, translucidez=0.1))
for n in ORDEN:
    for o in M[n]:
        k.shading(o, **SH[o["kind"]])
k.shading(suelo, rugosidad=(0.55, 0.8), cavidad=0.2, subsuperficie=0.0)
[k.shading(c, rugosidad=(0.4, 0.6), metalico=True, cavidad=0.3) for c in cables]
for o in todos:
    if o["kind"] == "glass":
        b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
        b.inputs["Alpha"].default_value = 0.35
k.cerrar_paso(4, "shading")

# ---- PASO 5: sol del valle (0xffe4c2), cielo 0x9ec0ff
SOL = (-7, -5, 7)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "control"))
import escena_valle as ev  # noqa: E402
ev.luces_valle(objetivo=(0, 0, -1.8))
bpy.context.scene.view_settings.exposure = 0.35
k.cerrar_paso(5, "luces")

# ---- PASO 6
k.sombras(suavidad_sol=1.8, tam_relleno=6, tam_contra=1.2)
k.cerrar_paso(6, "sombras")

# ---- PASO 7
k.niebla(centro=(0, 8, -1), tam=(60, 60, 14), densidad=0.0035, color="#c8d8ee")
k.particulas("nieve", cantidad=140, centro=(0, 0, -1.8), tam=(14, 6, 5), radio=0.006, color="#ffffff", emision=0.8)
k.cerrar_paso(7, "aire")

# ---- PASO 8
bpy.context.scene.view_settings.exposure = 0.15
k.acabado(resplandor=0.12, vineta=0.25, aberracion=0.004)
k.cerrar_paso(8, "final")
