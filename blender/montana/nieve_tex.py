"""Fase M2-M3: texturas de nieve periodicas de 1024 px horneadas en Blender (sin imagenes externas).

Uso: blender -b --factory-startup -P nieve_tex.py -- <carpeta_salida>
Genera (todas se repiten sin costura, porque se sintetizan en el espectro de Fourier):
  polvo_c/polvo_n      nieve polvo (terreno)       pana_c/pana_n        pista pisada (surcos paralelos)
  sastrugi_c/sastrugi_n  crestas del viento         hielo_c/hielo_n      hielo con grietas finas
  var                  mapa de variacion de baja frecuencia (rompe la repeticion), 512 px
Color: siempre blanco azulado claro, nunca gris ni morado (la nieve es blanca en los dos estilos).
Ademas renderiza una escena de control con los cuatro tipos.
"""
import math
import os
import sys

import bpy
import numpy as np

S = 1024
out = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "salida_nieve")
os.makedirs(out, exist_ok=True)


def freq(n):
    f = np.fft.fftfreq(n)
    return np.meshgrid(f, f)  # kx (columnas), ky (filas)


def pnoise(n, beta, seed, aniso=(1.0, 1.0)):
    """Ruido periodico 1/f^beta (0..1). aniso escala las frecuencias en x e y: (0.2, 1) estira las formas a lo largo de x."""
    rng = np.random.default_rng(seed)
    kx, ky = freq(n)
    k = np.sqrt((kx * aniso[0]) ** 2 + (ky * aniso[1]) ** 2)
    k[0, 0] = 1.0
    amp = k ** (-beta / 2.0)
    amp[0, 0] = 0.0
    F = np.fft.fft2(rng.standard_normal((n, n))) * amp
    a = np.real(np.fft.ifft2(F))
    a = (a - a.mean()) / (a.std() + 1e-9)
    return np.clip(0.5 + a * 0.2, 0.0, 1.0)


def suav(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def normales(h, fuerza):
    # misma convencion que el juego: canvas con y hacia abajo, R=-dx, G=+dy
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    l = np.sqrt(dx * dx + dy * dy + 1.0)
    return np.stack([-dx / l * 0.5 + 0.5, dy / l * 0.5 + 0.5, 1.0 / l * 0.5 + 0.5], -1)


def color(h, base, frio, calido=None):
    """Blanco con ligera variacion: las hondonadas (h bajo) hacia azul claro, las crestas hacia blanco calido."""
    b = np.array(base)[None, None, :]
    f = np.array(frio)[None, None, :]
    c = f + (b - f) * suav(h, 0.15, 0.7)[..., None]
    if calido is not None:
        c = c + (np.array(calido)[None, None, :] - c) * suav(h, 0.78, 1.0)[..., None] * 0.6
    return np.clip(c, 0, 1)


def guardar(nombre, arr, normal=False):
    arr = np.clip(arr, 0, 1)
    n = arr.shape[0]
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = arr
    img = bpy.data.images.new(nombre, n, n, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"   # se guardan tal cual (valores ya codificados)
    img.pixels.foreach_set(rgba[::-1].ravel())   # Blender cuenta las filas desde abajo
    img.filepath_raw = os.path.join(out, nombre + ".png")
    img.file_format = "PNG"
    img.save()
    return img


# ---------------- POLVO: grumos suaves de varias escalas + grano fino
h = 0.55 * pnoise(S, 3.0, 1) + 0.28 * pnoise(S, 2.2, 2) + 0.17 * pnoise(S, 1.0, 3)
h = (h - h.min()) / (h.max() - h.min())
guardar("polvo_c", color(h, (0.975, 0.985, 1.0), (0.90, 0.94, 0.995)))
guardar("polvo_n", normales(h, 3.6 * 0.5), True)
H_POLVO = h

# ---------------- PANA: surcos finos (~4-5 cm) que corren a lo largo de la pista (el eje v de la textura va por la pista en el juego)
u = (np.arange(S)[None, :] / S) * np.ones((S, 1))
warp = (pnoise(S, 3.2, 11, aniso=(1.0, 0.18)) - 0.5) * 0.9 + (pnoise(S, 2.0, 12, aniso=(1.0, 0.25)) - 0.5) * 0.25
fase = 2 * math.pi * (192 * u + warp * 0.9)             # 192 surcos por repeticion de 9 m: ~4,7 cm cada uno
sur = 0.5 + 0.5 * np.sin(fase)
sur = sur ** 1.2
rotos = suav(pnoise(S, 2.6, 13, aniso=(1.0, 0.2)), 0.42, 0.62)   # tramos largos donde el surco se aplana (nieve removida)
h = 0.5 * sur * (0.4 + 0.6 * rotos) + 0.3 * pnoise(S, 1.2, 14, aniso=(1.0, 0.3)) + 0.2 * pnoise(S, 2.5, 15)
h = (h - h.min()) / (h.max() - h.min())
guardar("pana_c", color(0.25 + 0.5 * h, (0.985, 0.99, 1.0), (0.94, 0.965, 0.997)))
guardar("pana_n", normales(h, 0.9 * 0.6), True)
H_PANA = h

# ---------------- SASTRUGI: crestas esculpidas por el viento, alargadas en una direccion, con borde afilado
a = pnoise(S, 2.6, 21, aniso=(0.16, 1.0))
b = pnoise(S, 2.0, 22, aniso=(0.25, 1.0))
cres = 1.0 - np.abs(2.0 * (0.6 * a + 0.4 * b) - 1.0)    # ridged
cres = suav(cres, 0.35, 0.98)
h = 0.7 * cres + 0.2 * pnoise(S, 1.6, 23, aniso=(0.3, 1.0)) + 0.1 * pnoise(S, 1.0, 24)
h = (h - h.min()) / (h.max() - h.min())
guardar("sastrugi_c", color(h, (0.985, 0.99, 1.0), (0.905, 0.94, 0.99), (1.0, 0.995, 0.97)))
guardar("sastrugi_n", normales(h, 4.2 * 0.5), True)
H_SAST = h

# ---------------- HIELO: superficie casi lisa, ligeramente ondulada, con grietas finas y burbujas
g = pnoise(S, 3.4, 31)
fis = np.exp(-(((pnoise(S, 2.4, 32) - 0.5) / 0.012) ** 2))    # lineas finas donde el ruido cruza 0.5
bur = suav(pnoise(S, 0.9, 33), 0.68, 0.75)
h = 0.75 * g + 0.2 * (1 - fis) * 0.0 + 0.0 - 0.18 * fis + 0.06 * bur
h = (h - h.min()) / (h.max() - h.min())
col = color(h, (0.91, 0.955, 0.99), (0.80, 0.89, 0.97))
col = col * (1 - 0.1 * fis[..., None]) + np.array([0.7, 0.82, 0.93])[None, None, :] * 0.1 * fis[..., None]
guardar("hielo_c", col)
guardar("hielo_n", normales(h, 1.6 * 0.5), True)
H_HIELO = h

# ---------------- VARIACION (512 px): ondas anchas de claro/oscuro; el juego la lee a baja frecuencia
vv = 0.6 * pnoise(512, 3.2, 41) + 0.4 * pnoise(512, 2.4, 42)
vv = (vv - vv.min()) / (vv.max() - vv.min())
guardar("var", np.repeat(vv[..., None], 3, -1))

# ---------------- renderizado de control: cuatro parches de 2x2 m con el patron repetido 2x2
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.film_transparent = False
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.7, 0.95, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.8


def material(nombre, rug, rep=3.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rug
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (rep, rep, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    for suf, sock in (("_c", "Base Color"), ("_n", None)):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(out, nombre + suf + ".png"))
        t.image.colorspace_settings.name = "sRGB" if suf == "_c" else "Non-Color"
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
        if sock:
            nt.links.new(t.outputs[0], b.inputs[sock])
        else:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 2.2
            nt.links.new(t.outputs[0], nm.inputs["Color"])
            nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


for i, (nom, rug) in enumerate((("polvo", 0.55), ("pana", 0.45), ("sastrugi", 0.4), ("hielo", 0.12))):
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=((i - 1.5) * 2.15, 0, 0))
    p = bpy.context.active_object
    p.data.materials.append(material(nom, rug))
bpy.ops.object.light_add(type="SUN", location=(0, 0, 5))
sol = bpy.context.active_object
sol.data.energy = 4.0
sol.rotation_euler = (math.radians(70), 0, math.radians(35))   # rasante: marca el relieve
bpy.ops.object.camera_add(location=(0, -5.2, 3.6))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(53), 0, 0)
cam.data.lens = 38
sc.camera = cam
sc.view_settings.view_transform = "Standard"
sc.render.filepath = os.path.join(out, "control_texturas.png")
bpy.ops.render.render(write_still=True)
print("TEXTURAS_OK", out)
