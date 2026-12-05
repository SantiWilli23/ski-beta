"""Renders de control de los pasos 1-8 del esquiador v2 (skill diseno-3d-8-pasos) en el valle del juego.

blender -b --factory-startup -P control_esq.py -- <carpeta_con_blends> <salida> <porcentaje> <muestras> <paso 1..8>
Necesita esquiador_v2_tex.blend (ya texturado). El paso 2 sustituye los materiales por color plano; el 3 devuelve
las texturas (rugosidad uniforme); el 4 pone la respuesta a la luz de cada material (barniz, tela, piel, metal).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

REPO = os.environ["EV2_REPO"]
sys.path.insert(0, os.path.join(REPO, "blender", "esquiador"))
sys.path.insert(0, os.path.join(REPO, "blender", "control"))
import escena_valle as ev  # noqa: E402
import esquiador_v2 as E2  # noqa: E402
import ev2_textura as T  # noqa: E402

k = ev.k
a = sys.argv[sys.argv.index("--") + 1:]
CARPETA, SALIDA, PCT, MUESTRAS, PASO = a[0], os.path.abspath(a[1]), int(a[2]), int(a[3]), int(a[4])
os.makedirs(SALIDA, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(CARPETA, "esquiador_v2_tex.blend"))
viejo = bpy.data.objects.get("SkierBody")
if viejo:
    bpy.data.objects.remove(viejo, do_unlink=True)
for _o in list(bpy.data.objects):
    if _o.type == "MESH" and not _o.name.startswith("Body_"):
        bpy.data.objects.remove(_o, do_unlink=True)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
cuerpos = [o for o in bpy.data.objects if o.name.startswith("Body_")]
orig = {o.name: o.data.materials[0] for o in cuerpos}
_p = {h: (ax, g) for h, (ax, g) in E2.POSES["agachado"].items()}
_fx = float(os.environ.get("EV2_FLEX", "0"))
if _fx:
    for h_ in ("ThighL", "ThighR"):
        _p[h_] = (_p[h_][0], _p[h_][1] - _fx)
    for h_ in ("ShinL", "ShinR"):
        _p[h_] = (_p[h_][0], _p[h_][1] + _fx)
E2.pose(rig, _p)
for _n in os.environ.get("EV2_HIDE", "").split(","):
    if _n and bpy.data.objects.get("Body_" + _n):
        bpy.data.objects["Body_" + _n].hide_render = True
for o in list(bpy.data.objects):
    if o.type == "LIGHT" or o.type == "CAMERA":
        bpy.data.objects.remove(o, do_unlink=True)

k.render_config(1000, 1000, MUESTRAS)
bpy.context.scene.cycles.device = "CPU"
bpy.context.scene.cycles.max_bounces = 6
k.luz_control()

# suelo de nieve y encuadre (el esquiador mira a +Y: la camara va delante, algo a un lado)
z0 = min((o.matrix_world @ Vector(v))[2] for o in cuerpos for v in o.bound_box)
suelo = k.terreno("SUELO", tam=24, res=200, alto=0.03, semilla=3)
suelo.location.z = z0 - 0.02
cam, centro = ev.camara_alrededor(cuerpos, azimut=float(os.environ.get("EV2_AZ", "150")), elevacion=8, factor=float(os.environ.get("EV2_F", "1.75")), lente=70, centro=Vector((0, 0.1, float(os.environ.get("EV2_CZ", "0.78")))))

HEX = {"Shirt": "#d9591a", "Pants": "#16275c", "Trim": "#d9591a", "Helmet": "#1a3a8a", "Gloves": "#1a2250",
       "Boots": "#c8cbd2", "Skin": "#c9967a", "Hair": "#2a1a10", "GoggleFrame": "#d9591a", "GoggleLens": "#7ea6c4",
       "SkiNavy": "#16275c", "SkiOrange": "#d9591a", "Poles": "#25262a"}


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def set_in(b, nombres, v):
    for n in nombres:
        if n in b.inputs:
            b.inputs[n].default_value = v
            return


if PASO == 2:
    for o in cuerpos:
        k.color_base(o, HEX[o["mat"] if "mat" in o else o.name[5:]])
    k.color_base(suelo, "#dfe6ee")
else:
    k.color_base(suelo, "#e9f0f8")
    for o in cuerpos:
        o.data.materials.clear()
        o.data.materials.append(orig[o.name])
    for n, m in orig.items():
        b = bsdf(m)
        nm = n[5:]
        rug, metal = T.MATS[nm][1], T.MATS[nm][2]
        if PASO == 3:
            b.inputs["Roughness"].default_value = 0.8
            b.inputs["Metallic"].default_value = 0.0
        else:
            b.inputs["Roughness"].default_value = rug
            b.inputs["Metallic"].default_value = metal
            if nm in ("Helmet", "Boots", "SkiNavy", "SkiOrange"):
                set_in(b, ("Coat Weight", "Clearcoat"), 1.0)
                set_in(b, ("Coat Roughness", "Clearcoat Roughness"), 0.06)
            if nm in ("Shirt", "Pants", "Gloves"):
                set_in(b, ("Sheen Weight", "Sheen"), 0.6)
                set_in(b, ("Sheen Roughness",), 0.4)
            if nm == "Skin":
                set_in(b, ("Subsurface Weight", "Subsurface"), 0.25)
                set_in(b, ("Subsurface Radius",), (0.9, 0.35, 0.2))
            if nm == "GoggleLens":
                set_in(b, ("Metallic",), 0.5)
                set_in(b, ("Coat Weight", "Clearcoat"), 1.0)

if PASO >= 5:
    ev.luces_valle(centro, 40.0)
    ev.exposicion("real")
    sol = bpy.data.objects["LGT-sol"]
    sol.data.angle = math.radians(6.0 if PASO == 5 else 1.4)
    if PASO >= 6:
        # rebote de la nieve: el suelo recibe luz y devuelve un relleno calido bajo la chaqueta
        bpy.context.scene.view_settings.exposure += 1.0
    else:
        bpy.context.scene.view_settings.exposure += 1.0
    bpy.context.scene.cycles.max_bounces = 8
if PASO >= 7:
    k.niebla(centro=(0, 4, 1.6), tam=(20, 26, 4.0), densidad=0.012, color="#dfe8f2", anisotropia=0.5)
    k.particulas("nieve", cantidad=420, centro=(0, 0.3, 1.2), tam=(4.2, 4.0, 2.6), radio=0.005, color="#ffffff", emision=0.25, semilla=4)
    k.particulas("spray", cantidad=260, centro=(0.0, -0.3, 0.12), tam=(0.9, 1.4, 0.3), radio=0.006, color="#f2f7ff", emision=0.1, semilla=9)
if PASO >= 8:
    k.enfocar((0, 0.17, 1.2), apertura=5.6)
    k.acabado(resplandor=0.12, umbral=1.4, aberracion=0.004, vineta=0.18)

nombres = {1: "formas", 2: "color", 3: "textura", 4: "shading", 5: "luces", 6: "sombras", 7: "aire", 8: "acabado"}
if PASO == 1:
    m = bpy.data.materials.new("arc")
    m.use_nodes = True
    bsdf(m).inputs["Base Color"].default_value = (0.3, 0.29, 0.28, 1)
    bsdf(m).inputs["Roughness"].default_value = 0.7
    bpy.context.view_layer.material_override = m
k.render(os.path.join(SALIDA, "paso%d_%s.png" % (PASO, nombres[PASO])), PCT, MUESTRAS)
print("PASO_OK", PASO)
