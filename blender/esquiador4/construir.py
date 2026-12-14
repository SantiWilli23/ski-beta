# Construye models/skier_v4.wasm desde cero en la sesión de Blender de WASD Engine:
#   exec(open(r'<repo>/blender/esquiador4/construir.py', encoding='utf-8').read())
# Importa el esquiador v2 (esqueleto y piel para copiar pesos), arma las piezas nuevas y exporta.
import os, shutil, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))   # define __file__ antes del exec
REPO = os.path.dirname(os.path.dirname(AQUI))
bpy.ops.wm.read_factory_settings(use_empty=True)
tmp = os.path.join(tempfile.mkdtemp(), 'skier_v2.glb'); shutil.copy(os.path.join(REPO, 'models', 'skier_v2.wasm'), tmp)
bpy.ops.import_scene.gltf(filepath=tmp)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent is None: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    if o.name.startswith('Body_'): o.hide_set(True)
G = globals()
exec(open(os.path.join(AQUI, 'esquiador_v4.py'), encoding='utf-8').read(), G)
G['OUT_GLB'] = os.path.join(tempfile.gettempdir(), 'skier_v4.glb')
exec(open(os.path.join(AQUI, 'esquiador_v4_rig.py'), encoding='utf-8').read(), G)
shutil.copy(G['OUT_GLB'], os.path.join(REPO, 'models', 'skier_v4.wasm'))
