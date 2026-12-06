"""Fase M1: rocas, pinos y cornisas de la montaña (kit8, 8 pasos).

Uso: blender -b --factory-startup -P env.py -- <salida> <porcentaje> <muestras> <modo>
     modo: 1..8 | pasos | final.  Con la variable ENV_EXPORT=<ruta.glb> hornea y exporta los modelos al juego (Draco) y sale.
kit8: ruta por la variable KIT8 o ~/.claude/skills/diseno-3d-8-pasos/scripts (nunca una ruta personal escrita aquí).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.environ.get("KIT8") or os.path.expanduser("~/.claude/skills/diseno-3d-8-pasos/scripts"))
import kit8 as k

rnd = random.Random(31)
k.iniciar()
EXPORTAR = os.environ.get("ENV_EXPORT")

# ---- PASO 1: FORMAS (primario: volumen, secundario: grietas y estratos, terciario: grano)
suelo = k.terreno("GEO-nieve", tam=46, res=640, alto=0.4, semilla=4)

# (escala x,y,z, bultos, medio, grietas, semilla): ocho tipos distintos, de radio 1 m (en el juego se escalan)
TIPOS = [
    ((1.25, 1.0, 0.75), 0.35, 0.10, 0.045, 11),   # bloque redondeado
    ((0.62, 0.9, 1.55), 0.45, 0.09, 0.060, 12),   # laja alta
    ((1.65, 1.15, 0.46), 0.30, 0.08, 0.050, 13),  # laja baja y ancha
    ((1.1, 0.85, 0.95), 0.62, 0.14, 0.085, 14),   # afloramiento anguloso
    ((1.3, 1.25, 0.72), 0.40, 0.11, 0.040, 15),   # lomo grande
    ((0.8, 0.72, 1.32), 0.58, 0.13, 0.090, 16),   # diente
    ((1.85, 0.8, 0.62), 0.38, 0.09, 0.070, 17),   # alargada
    ((0.95, 0.9, 0.7), 0.28, 0.07, 0.035, 18),    # canto pequeño
]
def fracturar(o, sem, n=12):
    """Roca andina: cortes planos (caras de fractura) con aristas vivas sobre la masa redondeada."""
    r = random.Random(sem * 13 + 5)
    vs = o.data.vertices
    for _ in range(n):
        nv = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.85)))
        if nv.length < 1e-3:
            continue
        nv.normalize()
        if nv.z < -0.25:
            nv.z = -nv.z
        sup = max(v.co.dot(nv) for v in vs)
        d = sup * r.uniform(0.58, 0.82)
        for v in vs:
            t = v.co.dot(nv) - d
            if t > 0:
                v.co -= nv * (t * 0.97)
    o.data.update()


rocas, capas = [], []
for i, (esc, bul, med, gri, sem) in enumerate(TIPOS):
    o = k.masa(f"roca{i}_masa", radio=1.0, escala=esc, subdiv=7, semilla=sem, bultos=bul, medio=med, grietas=gri, fino=0.006)
    fracturar(o, sem)
    # estratos: ligera ondulación horizontal en la altura (la roca de Farellones es estratificada)
    for v in o.data.vertices:
        v.co.z += 0.035 * math.sin(v.co.z * 9.0 + sem) * (1 + 0.5 * math.sin(v.co.x * 3 + v.co.y * 2))
    o.data.update()
    o.location = ((i % 4 - 1.5) * 4.6, (i // 4 - 0.5) * 5.2, 0)
    o.location.z = k.altura(suelo, o.location.x, o.location.y) + esc[2] * 0.62
    rocas.append(o)
    capas.append(k.nevar(o, grosor=0.2, desde=0.5, ruido=0.45, semilla=sem))
    capas[-1].name = f"roca{i}_nieve"
    # la nieve ya sale en coordenadas de mundo (nevar): sin ubicacion propia, para no duplicar el desplazamiento al exportar

# cornisas de nieve en cresta: cuña alargada con labio colgante hacia un lado
cornisas = []
for i in range(3):
    o = k.masa(f"cornisa{i}", radio=1.0, escala=(2.9 + 0.4 * i, 0.85, 0.5), subdiv=7, semilla=40 + i, bultos=0.3, grande=0.12, medio=0.07, fino=0.012)
    for v in o.data.vertices:
        if v.co.z < -0.08:
            v.co.z = -0.08 + (v.co.z + 0.08) * 0.22          # base casi plana: apoya sobre la cresta
        v.co.y += 0.28 * max(0.0, v.co.z + 0.2) * (1 + 0.4 * math.sin(v.co.x * 2.1 + i))   # el labio avanza hacia +Y
        v.co.z += 0.06 * math.sin(v.co.x * 3.0 + i * 2) * 0.5
    o.data.update()
    o.location = (-9 + i * 9, 9.0, k.altura(suelo, -9 + i * 9, 9.0) + 0.35)
    cornisas.append(o)

# pinos de montaña (kit8): tronco, agujas en espiga y nieve en las ramas
pinos = [k.pino(f"pino{i}", alto=5.0 + 0.9 * i, radio=1.35 + 0.17 * i, pisos=13 + i, semilla=70 + i, coleccion="MODELOS") for i in range(3)]
for i, (t, a, n) in enumerate(pinos):
    t.name, a.name, n.name = f"pino{i}_tronco", f"pino{i}_agujas", f"pino{i}_nieve"
    for o in (t, a, n):
        o.location = (-9 + i * 6.0, 17, k.altura(suelo, -9 + i * 6.0, 17) - 0.05)
for q in range(14):   # algunos pinos extra de fondo (instancias) para ver el conjunto
    x, y = rnd.uniform(-20, 20), rnd.uniform(14, 22)
    if abs(y - 17) < 3 and abs(x + 3) < 8:
        continue
    k.plantar(pinos[q % 3], suelo, x, y, rnd.uniform(0.7, 1.3), rnd.uniform(0, 6.28))
k.camara((8.0, -17.0, 6.5), (0.0, 5.0, 2.0), lente=32)
k.cerrar_paso(1, "formas")

# ---- PASO 2: COLOR BASE
NIEVE = "#e9eef5"
k.color_base(suelo, NIEVE)
for o in capas + cornisas:
    k.color_base(o, NIEVE)
for i, o in enumerate(rocas):
    k.color_base(o, ("#86705f", "#766c68", "#8f735d", "#6a6465", "#80695f", "#73696a", "#8a705c", "#7b7370")[i])
for i, (t, a, n) in enumerate(pinos):
    k.color_base(t, "#3d2c20")
    k.color_base(a, ("#2a4631", "#223f2c", "#2e4c33")[i])
    k.color_base(n, NIEVE)
k.cerrar_paso(2, "color")

# ---- PASO 3: TEXTURA PROPIA
for o in [suelo] + capas + cornisas + [p[2] for p in pinos]:
    k.textura(o, "nieve")
for i, o in enumerate(rocas):
    k.textura(o, "piedra", escala=1.2, color2=("#b09a88", "#9a8f89", "#b89f86", "#8c8482", "#a38f80", "#978c86", "#ae9680", "#a39b98")[i])
for t, a, n in pinos:
    k.textura(t, "corteza")
    k.textura(a, "vegetal")
k.cerrar_paso(3, "textura")

# ---- PASO 4: SHADING
for o in [suelo] + capas + cornisas + [p[2] for p in pinos]:
    k.shading(o, rugosidad=(0.35, 0.7), cavidad=0.0, subsuperficie=0.03, barniz=0.12)
for o in rocas:
    k.shading(o, rugosidad=(0.5, 0.92), cavidad=0.55)
for t, a, n in pinos:
    k.shading(t, rugosidad=(0.65, 0.92))
    k.shading(a, rugosidad=(0.5, 0.75), cavidad=0.4, translucidez=0.15)
k.cerrar_paso(4, "shading")

if EXPORTAR:
    # decimado a presupuesto de juego (la forma de alta resolución se hornea en color y relieve)
    sel = []
    for i, o in enumerate(rocas):
        sel.append(o)
    for o in rocas:   # reduccion propia: aristas de fractura marcadas (suavizado por angulo) y sin que el exportador decime despues
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        o.data.calc_loop_triangles()
        m = o.modifiers.new("D", "DECIMATE")
        m.ratio = 3500 / max(1, len(o.data.loop_triangles))
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    k.exportar_juego(rocas, EXPORTAR + ".rocas.glb", textura=1024, max_tris=3600)
    k.exportar_juego(capas, EXPORTAR + ".nieve.glb", textura=512, max_tris=2200)
    k.exportar_juego(cornisas, EXPORTAR + ".corn.glb", textura=512, max_tris=2600)
    k.exportar_juego([p[0] for p in pinos], EXPORTAR + ".tronco.glb", textura=512, max_tris=1400)
    k.exportar_juego([p[1] for p in pinos], EXPORTAR + ".agujas.glb", textura=1024, max_tris=9000)
    k.exportar_juego([p[2] for p in pinos], EXPORTAR + ".pnieve.glb", textura=512, max_tris=3600)
    sys.exit(0)

# ---- PASO 5: LUCES (sol bajo cálido, relleno azul)
SOL = (-9.0, -6.0, 5.2)
k.luces(objetivo=(0, -2, 1.4), sol=3.8, sol_desde=SOL, color_sol="#ffe2b8", relleno=30, contra=110, fuerza_cielo=0.7,
        cielo=("#4f82c6", "#c8d9ec"))
bpy.context.scene.view_settings.exposure = 0.1
k.cerrar_paso(5, "luces")

# ---- PASO 6: SOMBRAS
k.sombras(suavidad_sol=1.2, tam_relleno=6.0, tam_contra=0.8)
k.cerrar_paso(6, "sombras")

# ---- PASO 7: DETALLES DEL AIRE
k.niebla(centro=(0, 4, 3), tam=(46, 40, 8), densidad=0.012, color="#dbe7f4", anisotropia=0.3)
k.particulas("nieve", cantidad=520, centro=(0, -2, 3), tam=(14, 14, 6), radio=0.012, color="#ffffff", emision=0.3)
k.cerrar_paso(7, "aire")

# ---- PASO 8: ACABADO FINAL
k.enfocar((0.0, -1.0, 1.6), apertura=3.5)
k.acabado(resplandor=0.2, umbral=1.2, aberracion=0.004, vineta=0.22)
k.cerrar_paso(8, "final")
