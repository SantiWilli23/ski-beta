"""Escena de control del valle: sol, cielo y exposición iguales a los del juego (index.html).

Se usa para los renders de cada paso del diseño 3D (skill diseno-3d-8-pasos), de modo que lo que
se ve en Blender se parezca a lo que luego se ve en el juego.

Valores tomados de index.html (sistema del juego: Three.js, Y arriba; Blender: Z arriba):
  SUN_DIR      (-0.3, 0.52, -0.8) normalizado  -> hacia el sol, en Blender (x, -z, y)
  sol          DirectionalLight 0xffe4c2, intensidad 0.98 (Three r128 no divide por pi: en Blender = 0.98 * pi)
  hemisferio   HemisphereLight 0x9ec0ff (cielo) / 0x55688f (suelo), intensidad 0.5 (= fuerza del mundo 0.5)
  exposición   realista: ACES con toneMappingExposure 0.72 (EV -0.47); estilizado: sin tone mapping, 1.0
  Tabla "nieve" de 05-luces.md: la nieve refleja casi todo, por eso el sol es suave y sin relleno duro.

Uso desde otro script (blender -b --factory-startup -P mi.py):
    import sys, os; sys.path.insert(0, "<carpeta de este archivo>"); import escena_valle as ev
    ev.montar_valle(objeto, estilo="real")      # luces + cielo + exposición + cámara + suelo de nieve
Para correr solo la prueba: blender -b --factory-startup -P escena_valle.py -- salida.png
"""
import math
import os
import sys

# kit8: variable de entorno KIT8 o la carpeta de la skill del usuario (sin rutas personales en el repo)
_KIT = os.environ.get("KIT8") or os.path.expanduser("~/.claude/skills/diseno-3d-8-pasos/scripts")
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)
import kit8 as k  # noqa: E402

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

SOL_HACIA = Vector((-0.3, 0.8, 0.52)).normalized()  # SUN_DIR del juego pasado a Z arriba
COLOR_SOL = "#ffe4c2"
CIELO = "#9ec0ff"
SUELO_HEMI = "#55688f"
FUERZA_SOL = 0.98 * math.pi
FUERZA_HEMI = 0.5
EXPOSICION = {"real": math.log2(0.72), "styl": 0.0}
NIEVE = "#e9f0f8"


def luces_valle(objetivo=(0, 0, 0.8), distancia=40.0):
    """Sol del juego (sin relleno ni contraluz extra) y hemisferio cielo/suelo como mundo."""
    o = Vector(objetivo)
    k._borrar("LGT-")
    # ángulo de 2.5 grados: sombra algo suave como la del sol del juego (PCF suave)
    k._luz("LGT-sol", "SUN", FUERZA_SOL, COLOR_SOL, o + SOL_HACIA * distancia, o, angle=math.radians(2.5))
    w = bpy.data.worlds.new("W-valle")
    bpy.context.scene.world = w
    if not w.node_tree:
        w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    col = k._rampa(nt, k._rango(nt, sep.outputs["Z"], 0.0, 1.0), [(0.0, k.lin(SUELO_HEMI)), (1.0, k.lin(CIELO))])
    bg = nt.nodes["Background"]
    nt.links.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = FUERZA_HEMI


def exposicion(estilo="real"):
    """AgX con la exposición del juego (real: ACES 0.72; estilizado: 1.0 y vista estándar)."""
    v = bpy.context.scene.view_settings
    if estilo == "real":
        v.view_transform, v.look = "AgX", "AgX - Base Contrast"
    else:
        v.view_transform, v.look = "Standard", "None"
    v.exposure = EXPOSICION[estilo]


def suelo_nieve(radio=12.0, z=0.0):
    """Disco de nieve (con su textura del kit si se pide después); un plano liso no se usa como protagonista."""
    s = k.terreno("SUELO", tam=radio * 2, res=160, alto=0.03, semilla=3)
    s.location.z = z
    k.color_base(s, NIEVE)
    return s


def camara_alrededor(objeto, azimut=35.0, elevacion=12.0, factor=2.6, lente=70, centro=None):
    """Cámara a `factor` veces el tamaño del objeto, girada `azimut` grados y elevada `elevacion`."""
    bpy.context.view_layer.update()
    obs = objeto if isinstance(objeto, (list, tuple)) else [objeto]
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    c = Vector(centro) if centro is not None else (lo + hi) / 2
    d = max((hi - lo).length, 0.1) * factor
    a, e = math.radians(azimut), math.radians(elevacion)
    pos = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    return k.camara(pos, c, lente), c


def montar_valle(objeto, estilo="real", azimut=35.0, elevacion=12.0, factor=2.6, lente=70, suelo=True):
    """Monta luces, cielo, exposición, cámara y suelo alrededor de `objeto` (o lista de objetos)."""
    cam, c = camara_alrededor(objeto, azimut, elevacion, factor, lente)
    luces_valle(c)
    exposicion(estilo)
    if suelo:
        obs = objeto if isinstance(objeto, (list, tuple)) else [objeto]
        z0 = min((o.matrix_world @ Vector(v))[2] for o in obs for v in o.bound_box)
        suelo_nieve(z=z0 - 0.02)
    return cam


def _prueba():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    salida = os.path.abspath(a[0] if a else "prueba_valle.png")
    estilo = a[1] if len(a) > 1 else "real"
    k.escena_limpia()
    k.render_config(900, 600, 32)
    bpy.context.scene.cycles.device = "CPU"
    esq = k.esqui("ESQUI-prueba", largo=1.7)
    esq.rotation_euler = (math.radians(90), 0, math.radians(20))
    esq.location = (0, 0, 0.1)
    k.color_base(esq, "#d9531e")
    bola = k.masa("BOLA-prueba", radio=0.35, subdiv=5, semilla=2)
    bola.location = (0.9, 0.2, 0.35)
    k.color_base(bola, "#8a8f98")
    montar_valle([esq, bola], estilo=estilo, azimut=30, elevacion=14, factor=1.6, lente=60)
    k.render(salida, 100, 32)
    print("OK", salida)


if __name__ == "__main__":
    _prueba()
