"""Fase M2-M3: pasa las texturas de nieve (PNG de nieve_tex.py) a JPEG de calidad 88 para empaquetarlas en models/snow_v2.wasm.
Uso: blender -b --factory-startup -P nieve_jpg.py -- <carpeta con los PNG> <carpeta de salida>"""
import os
import sys

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], os.path.abspath(a[1])
os.makedirs(dst, exist_ok=True)
for n in ("polvo_c", "polvo_n", "pana_c", "pana_n", "sastrugi_c", "hielo_c", "var"):
    im = bpy.data.images.load(os.path.join(src, n + ".png"))
    im.colorspace_settings.name = "Non-Color"   # valores tal cual: el color ya va codificado como lo espera el juego
    s = bpy.context.scene.render.image_settings
    s.file_format, s.quality, s.color_mode = "JPEG", 88, "RGB"
    im.save_render(os.path.join(dst, n + ".jpg"), scene=bpy.context.scene)
print("JPG_OK")
