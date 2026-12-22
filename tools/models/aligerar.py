#!/usr/bin/env python3
"""Aligera un GLB para que baje más rápido (GitHub Pages lo sirve con gzip) sin cambiar su estructura:
- redondea los decimales sobrantes de posiciones, normales y UV (error de milímetros), así comprime mucho mejor;
- pasa las imágenes PNG/JPEG a WebP (EXT_texture_webp, que GLTFLoader r128 ya lee).
Nombres, nodos, tipos de atributo y huesos quedan igual. Uso: python3 tools/models/aligerar.py models/*.wasm"""
import io, json, struct, sys, gzip
from PIL import Image

BITS = {'POSITION': 14, 'NORMAL': 10, 'TEXCOORD_0': 14, 'TEXCOORD_1': 14}   # bits de mantisa que se conservan
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def aligerar(path):
    b = open(path, 'rb').read()
    if b[:4] != b'glTF': return
    jl = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + jl])
    bo = 20 + jl
    data = bytearray(b[bo + 8: bo + 8 + struct.unpack_from('<I', b, bo)[0]])
    draco = 'KHR_draco_mesh_compression'
    done = set()
    for m in j.get('meshes', []):
        for p in m['primitives']:
            if draco in p.get('extensions', {}): continue
            for name, ai in p['attributes'].items():
                a = j['accessors'][ai]
                if name not in BITS or a['componentType'] != 5126 or ai in done or 'bufferView' not in a or 'sparse' in a: continue
                done.add(ai)
                bv = j['bufferViews'][a['bufferView']]; n = NC[a['type']]
                base = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride') or n * 4
                drop = 23 - BITS[name]; half = 1 << (drop - 1); mask = ~((1 << drop) - 1) & 0xffffffff
                for i in range(a['count']):
                    for c in range(n):
                        o = base + i * stride + c * 4
                        v = struct.unpack_from('<I', data, o)[0]
                        struct.pack_into('<I', data, o, ((v + half) & mask) & 0xffffffff)
                if 'min' in a:   # los límites se recalculan con los valores redondeados
                    vals = [[struct.unpack_from('<f', data, base + i * stride + c * 4)[0] for i in range(a['count'])] for c in range(n)]
                    a['min'] = [min(v) for v in vals]; a['max'] = [max(v) for v in vals]
    # imágenes
    nuevos = {}
    normales = set()
    for mt in j.get('materials', []):
        t = mt.get('normalTexture')
        if t: normales.add(j['textures'][t['index']].get('source'))
    webp_imgs = set()
    for ii, im in enumerate(j.get('images', [])):
        if im.get('mimeType') not in ('image/png', 'image/jpeg') or 'bufferView' not in im: continue
        bv = j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
        raw = bytes(data[o:o + bv['byteLength']])
        img = Image.open(io.BytesIO(raw)); img = img.convert('RGBA' if 'A' in img.getbands() or 'transparency' in img.info else 'RGB')
        out = io.BytesIO(); img.save(out, 'WEBP', quality=96 if ii in normales else 82, method=6)
        if len(out.getvalue()) < len(raw) * 0.9:
            nuevos[im['bufferView']] = out.getvalue(); im['mimeType'] = 'image/webp'; webp_imgs.add(ii)
    for t in j.get('textures', []):
        s = t.get('source')
        if s in webp_imgs:
            t.setdefault('extensions', {})['EXT_texture_webp'] = {'source': s}; del t['source']
    if webp_imgs:
        for k in ('extensionsUsed', 'extensionsRequired'):
            j[k] = sorted(set(j.get(k, [])) | {'EXT_texture_webp'})
    # se rearma el binario en el mismo orden
    out = bytearray()
    for vi in sorted(range(len(j['bufferViews'])), key=lambda i: j['bufferViews'][i].get('byteOffset', 0)):
        bv = j['bufferViews'][vi]; o = bv.get('byteOffset', 0)
        chunk = nuevos.get(vi, bytes(data[o:o + bv['byteLength']]))
        out += b'\0' * (-len(out) % 4)
        bv['byteOffset'] = len(out); bv['byteLength'] = len(chunk); out += chunk
    out += b'\0' * (-len(out) % 4); j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    res = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + out
    antes, despues = len(gzip.compress(b, 6)), len(gzip.compress(res, 6))
    if despues < antes * 0.95 or antes - despues > 100_000:
        open(path, 'wb').write(res)
        print(f'{path}: {len(b)/1e6:.2f} -> {len(res)/1e6:.2f} MB (comprimido {antes/1e6:.2f} -> {despues/1e6:.2f})')

for f in sys.argv[1:]: aligerar(f)
