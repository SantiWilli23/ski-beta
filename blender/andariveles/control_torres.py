"""Render de control de las torres en los 8 pasos del plan (skill diseno-3d-8-pasos).
blender -b --factory-startup -P control_torres.py -- <salida> <pct> <muestras> <modo 1..8|pasos|final> <encuadre: cabezal|base|torre|percha|escalera>
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torres as T  # noqa: E402
from piezas import k  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
ENC = a[4] if len(a) > 4 else "cabezal"
k.iniciar(1600, 900)
tipo = {"percha": "percha", "gondola": "gondola", "detach": "detach"}.get(ENC, "fixed")
Hc = 5.5 if tipo == "percha" else 9.5
obs = T.ensamblar(tipo, Hc, True)
g = {"fixed": 1.95, "detach": 1.95, "gondola": 2.4, "percha": 1.0}[tipo]
suelo = k.terreno("GEO-suelo", tam=60, res=520, alto=0.12, semilla=3)
suelo.location.z = -0.02
cables = [k.tubo("GEO-cable", [(sx * g, -30, Hc), (sx * g, 0, Hc), (sx * g, 30, Hc)], [0.04] * 3, seg=40, lados=16, lobulos=1, hondo=0.0, giro=0, rugosidad=0.0) for sx in (-1, 1)]
CAM = {"cabezal": ((5.8, -7.2, Hc + 1.6), (0.3, 0, Hc - 0.5), 50), "base": ((2.6, -3.0, 1.7), (0, 0, 0.55), 50),
       "torre": ((15, -19, 6.5), (0, 0, Hc * 0.55), 45), "percha": ((2.6, -3.2, Hc + 0.5), (0, 0, Hc - 0.4), 50),
       "escalera": ((1.8, -2.6, Hc - 1.2), (0, 0.4, Hc - 1.2), 50), "gondola": ((4.8, -5.0, Hc + 1.2), (0.8, 0, Hc - 0.5), 50),
       "detach": ((3.8, -4.2, Hc + 1.0), (0.6, 0, Hc - 0.5), 50)}
p, o, l = CAM[ENC]
k.camara(p, o, lente=l)
k.cerrar_paso(1, "formas")

TINT = dict(metal="#8e98a4", dark="#262c36", conc="#9ea1a4", snow="#eef3f8", paint="#d9472b", plate="#e8b92b")
for ob in obs:
    k.color_base(ob, TINT[ob["kind"]])
k.color_base(suelo, "#dfe6ee")
[k.color_base(c, "#1f262e") for c in cables]
k.cerrar_paso(2, "color")

TX = dict(metal=("metal", 1.0), dark=("fibra", 1.5), conc=("piedra", 1.2), snow=("nieve", 1.0), paint=("fibra", 2.0), plate=("metal", 0.8))
for ob in obs:
    t, e = TX[ob["kind"]]
    k.textura(ob, t, escala=e * 3, semilla=len(ob.name))
k.textura(suelo, "nieve", escala=1.2)
[k.textura(c, "fibra", escala=2) for c in cables]
k.cerrar_paso(3, "textura")

SH = dict(metal=dict(rugosidad=(0.3, 0.55), cavidad=0.6, metalico=True), dark=dict(rugosidad=(0.6, 0.9), cavidad=0.5),
          conc=dict(rugosidad=(0.75, 0.95), cavidad=0.7), snow=dict(rugosidad=(0.5, 0.8), cavidad=0.2), paint=dict(rugosidad=(0.6, 0.9), cavidad=0.5),
          plate=dict(rugosidad=(0.4, 0.6), cavidad=0.3, barniz=0.3))
for ob in obs:
    k.shading(ob, **SH[ob["kind"]])
k.shading(suelo, rugosidad=(0.55, 0.8), cavidad=0.2)
[k.shading(c, rugosidad=(0.4, 0.6), metalico=True, cavidad=0.3) for c in cables]
k.cerrar_paso(4, "shading")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "control"))
import escena_valle as ev  # noqa: E402
ev.luces_valle(objetivo=(0, 0, Hc * 0.6))
bpy.context.scene.view_settings.exposure = 0.35
k.cerrar_paso(5, "luces")

k.sombras(suavidad_sol=1.8, tam_relleno=6, tam_contra=1.2)
k.cerrar_paso(6, "sombras")

k.niebla(centro=(0, 20, 5), tam=(80, 80, 18), densidad=0.003, color="#c8d8ee")
k.particulas("nieve", cantidad=140, centro=(0, 0, Hc * 0.6), tam=(10, 6, 7), radio=0.006, color="#ffffff", emision=0.8)
k.cerrar_paso(7, "aire")

bpy.context.scene.view_settings.exposure = 0.15
k.acabado(resplandor=0.12, vineta=0.25, aberracion=0.004)
k.cerrar_paso(8, "final")
