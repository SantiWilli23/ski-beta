"""Render de control de la estación (fija, motriz) en los 8 pasos, con la escena del valle.
blender -b --factory-startup -P control_est.py -- <salida> <pct> <muestras> <modo> [vista: gen|rueda|caseta|anden]"""
import math, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "control"))
import estaciones as E
from estaciones import k
import escena_valle as ev

a = sys.argv[sys.argv.index("--") + 1:]
VISTA = a[4] if len(a) > 4 else "gen"
k.iniciar(1600, 900)
TIPO = a[5] if len(a) > 5 else 'd'
import estaciones2 as E2
obs = []
def poner(lst, loc=(0, 0, 0), rot=0.0, esc=(1, 1, 1)):
    for o in lst:
        o.location = Vector((loc[0], -loc[2], loc[1]))
        o.rotation_euler = (0, 0, -math.radians(rot))
        o.scale = (esc[0], esc[2], esc[1])
        obs.append(o)
    return lst
def poner_m(lst, loc=(0, 0, 0), rot=0.0, esc=(1, 1, 1), ray=8):
    E.hornear_ao(lst, ray)
    return poner(lst, loc=loc, rot=rot, esc=esc)
if TIPO == 'd':
    H, Gp, W = 3.75, 1.95, 3.75 + 0.4
    poner_m(E.anden(4.15, -5.55, 14), (0, 0, 0))
    poner_m(E.columna(), esc=(1, (H - 0.25) / 3.0, 1))
    poner_m(E.rueda(1.95), (0, H, 0))
    poner_m(E2.termd(True, 'termd'), (0, 0, 0))
    poner_m(E2.motriz('d', True, 'motd'), (0, 0, 0))
    poner_m(E.caseta(), (W + 3.1 - 0.4, 0, 2), rot=-90)
    poner_m(E.portico(8.3), (0, 0, -3.5))
    rails = W
elif TIPO == 'g':
    H, Gp, W = 3.15, 2.4, 5.8
    poner_m(E.anden(5.8, -9.7, 18), (0, 0, 0))
    poner_m(E.columna(), esc=(1, (H - 0.25) / 3.0, 1))
    poner_m(E.rueda(2.4), (0, H, 0))
    poner_m(E2.termg(True, 'termg'), (0, 0, 0))
    poner_m(E2.motriz('g', True, 'motg'), (0, 0, 0))
    poner_m(E.caseta(), (8.5, 0, 2.5), rot=-90)
    rails = None
else:
    H, Gp, W = 5.2, 1.0, 2.6
    poner_m(E2.anden_percha(), (0, 0, 0))
    poner_m(E.rueda(1.0), (0, H, 0))
    poner_m(E2.ptorre(True, 'ptorre'), (0, 0, 0), esc=(1, (H + 0.3) / 5.5, 1))
    poner_m(E.caseta(w=2.2, d=2.0, h=2.3), (4.4, 0, -1.0), rot=-90, esc=(1, 1, 1))
    poner_m(E.portico(5.6), (0, 0, -3.0))
    rails = 2.6
if rails:
    for s in (-1, 1):
        for i in range(4):
            poner_m(E.baranda(False), (s * (rails - 0.1), 0, 4 + 2.5 * i))
        poner_m(E.baranda(True), (s * (rails - 0.1), 0, 14))
        for z in (6, 11):
            poner_m(E.poste_luz(), (s * (rails - 0.1), 0, z), rot=0 if s > 0 else 180)
for i, (x, z) in enumerate([(-W - 0.7, 2), (W + 0.8, 9), (-W - 0.6, -3), (W + 0.9, -3)]):
    poner_m(E.monton(i % 3), (x, 0, z))
suelo = k.terreno("GEO-suelo", tam=70, res=520, alto=0.12, semilla=3)
suelo.location.z = -0.25
cables = [k.tubo("GEO-cable", [(sx, 20, H), (sx, 6, H), (sx, -4, H)], [0.04] * 3, seg=30, lados=16, lobulos=1, hondo=0.0, giro=0, rugosidad=0.0) for sx in (-Gp, Gp)]
CAM = {"gen": ((22, -20, 9), (0, 2.5, 3.0), 36), "rueda": ((8, -9, 6.2), (0, 1.0, 3.9), 50),
       "caseta": ((11.5, -2.0, 2.6), (7.0, -2.0, 1.9), 50), "anden": ((3.0, 16.0, 2.6), (0, 5.0, 3.0), 40)}
E.USE_AO = False
p, o, l = CAM[VISTA]
k.camara(p, o, lente=l)
k.cerrar_paso(1, "formas")
for ob in obs:
    k.color_base(ob, E.KINDS[ob["kind"]][1])
k.color_base(suelo, "#dfe6ee"); [k.color_base(c, "#1f262e") for c in cables]
k.cerrar_paso(2, "color")
for ob in obs:
    ob.data.materials.clear(); ob.data.materials.append(E.material(ob["kind"], 3))
k.textura(suelo, "nieve", escala=1.2); [k.textura(c, "fibra", escala=2) for c in cables]
k.cerrar_paso(3, "textura")
for ob in obs:
    ob.data.materials.clear(); ob.data.materials.append(E.material(ob["kind"], 4))
k.shading(suelo, rugosidad=(0.55, 0.8), cavidad=0.2); [k.shading(c, rugosidad=(0.4, 0.6), metalico=True, cavidad=0.3) for c in cables]
k.cerrar_paso(4, "shading")
ev.luces_valle(objetivo=(0, 0, 2)); bpy.context.scene.view_settings.exposure = 0.35
k.cerrar_paso(5, "luces")
k.sombras(suavidad_sol=1.8, tam_relleno=6, tam_contra=1.2)
k.cerrar_paso(6, "sombras")
k.niebla(centro=(0, 8, 3), tam=(80, 80, 18), densidad=0.003, color="#c8d8ee")
k.particulas("nieve", cantidad=160, centro=(0, 0, 3), tam=(16, 10, 6), radio=0.006, color="#ffffff", emision=0.8)
k.cerrar_paso(7, "aire")
bpy.context.scene.view_settings.exposure = 0.15
k.acabado(resplandor=0.12, vineta=0.25, aberracion=0.004)
k.cerrar_paso(8, "final")
