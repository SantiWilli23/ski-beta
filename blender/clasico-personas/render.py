import bpy, math, numpy as np, os
from mathutils import Vector
def go(ID, exprs, res=(560, 600), spp=32):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 40; sc.view_settings.view_transform = 'Standard'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.62, .74, .92, 1); bg.inputs['Strength'].default_value = .75
    for rot, e, c in (((52, 0, 150), 2.6, (1, .95, .88)), ((70, 0, -120), .7, (.85, .92, 1))):
        L = bpy.data.lights.new('s', 'SUN'); L.energy = e; L.color = c; L.angle = .15; o = bpy.data.objects.new('s', L); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 85
    os.makedirs('r', exist_ok=True); sc.render.resolution_x, sc.render.resolution_y = res
    for ex in exprs:
        n, ang = ex.split(':') if ':' in ex else (ex, '20')
        for o in bpy.data.objects:
            if o.get('nuevo') and o.data.shape_keys:
                for k in o.data.shape_keys.key_blocks[1:]: k.value = 1.0 if k.name == n else 0
        a = math.radians(float(ang)); d = Vector((math.sin(a), math.cos(a), .02)).normalized(); c = Vector((0, .10, 1.365)); co.location = c + d * 1.02; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.abspath(f'r/{ID}_{n}_{ang}.png'); bpy.ops.render.render(write_still=True)
