# Uso: python.exe ver.py <glb> <salida.png> [vista]: render rapido (Workbench, con textura) de frente / 3cuartos / cabeza
import sys, math, bpy
from mathutils import Vector
glb, png, view = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else 'all')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = False
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.55, 0.62, 0.72)
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 70
def shot(name, tgt, dist, az, el=8, w=700, h=700):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    a, e = math.radians(az), math.radians(el)
    cam.location = Vector(tgt) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = png.replace('.png', '_' + name + '.png'); bpy.ops.render.render(write_still=True)
shot('cara', (0, 0.1, 1.75), 1.3, 180)
shot('cara34', (0, 0.1, 1.75), 1.5, 140)
shot('cuerpo', (0, 0, 1.0), 4.2, 145, 10, 600, 900)
