# Uso: python.exe build.py <script.py> <nombre> [args...]   (runtime bpy de WASD Engine; ver ESTADO.md)
import sys, os, json
HOME = os.path.expanduser('~/.wasdengine/blender/payload')
sys.path.insert(0, os.path.join(HOME, 'f0ff339e47eee978'))
sys.path.insert(0, os.path.join(HOME, 'e2dadf15f1ec75fd'))
import wasd_build_model as B
script, name = os.path.abspath(sys.argv[1]), sys.argv[2]
out = os.path.abspath('out'); os.makedirs(out, exist_ok=True)
spec = dict(mode='model', name=name, script=script, args=sys.argv[3:], glb=os.path.join(out, name + '.glb'),
            blend=os.path.join(out, name + '.blend'), report=os.path.join(out, name + '.json'), replace=True, picture=dict(edge=768))
B.build(spec, out)
