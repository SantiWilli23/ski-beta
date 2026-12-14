"""Esquiador hiperrealista v3d: rediseño del v3a con proporciones de adulto y ropa técnica ajustada.

Uso (Blender de WASD Engine): definir __file__ y exec(open(__file__).read(), globals()).
Lee models/skier_v3a.wasm y escribe models/skier_v3d.wasm con los mismos huesos, nombres y materiales.
  1. Chaqueta de plumón -> chaqueta técnica (shell): menos volumen y canales suavizados.
  2. Pantalón algo más ajustado, botas y guantes iguales.
  3. Tela ripstop nueva en 1024 px (difuso y normal) para chaqueta y pantalón.
  4. Menos triángulos: de ~350k a ~130k (Decimate por pieza).
"""
import os
import shutil
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SRC = os.path.join(RAIZ, 'models', 'skier_v3a.wasm')
DST = os.path.join(RAIZ, 'models', 'skier_v3d.wasm')

# cuánto se acerca cada pieza al hueso (1 = igual)
SLIM = {'Shirt': 0.80, 'JacketSeam': 0.80, 'Vent': 0.80, 'Zipper': 0.80, 'Collar': 0.86,
        'Pants': 0.88, 'PantSeam': 0.88, 'Strap': 0.88, 'PantCuff': 0.93}
SMOOTH = {'Shirt': 6, 'JacketSeam': 3}            # suaviza los canales del plumón
NO_SLIM = {'Head', 'Root'}
TARGET = {'Shirt': 22000, 'Pants': 18000, 'JacketSeam': 7000, 'Metal': 4000, 'Strap': 5000, 'Collar': 7000,
          'Boots': 12000, 'Gloves': 9000, 'GloveSeam': 3000, 'PantSeam': 4000, 'BootStrap': 4000,
          'BootSole': 3000, 'Skin': 14000, 'Helmet': 8000, 'HelmetRidge': 2500, 'Vent': 2500,
          'PantCuff': 3000, 'Zipper': 2500, 'GoggleFrame': 3000, 'GoggleLens': 3000}


def cargar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tmp = os.path.join(tempfile.gettempdir(), 'v3a_in.glb')
    shutil.copy(SRC, tmp)
    bpy.ops.import_scene.gltf(filepath=tmp)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and not o.parent:
            bpy.data.objects.remove(o)


def segmentos(rig):
    S = {}
    for b in rig.data.bones:
        S[b.name] = (np.array(rig.matrix_world @ b.head_local), np.array(rig.matrix_world @ b.tail_local))
    return S


def adelgazar(o, k, S):
    me = o.data
    n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
    W = np.c_[P, np.ones(n)] @ M.T; W = W[:, :3]
    gname = {g.index: g.name for g in o.vertex_groups}
    C = np.zeros_like(W); tot = np.zeros(n); keep = np.zeros(n)
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            nm = gname.get(g.group)
            if nm not in S or g.weight <= 0: continue
            if nm in NO_SLIM: keep[i] += g.weight; continue
            a, b = S[nm]; d = b - a
            t = np.clip(np.dot(W[i] - a, d) / np.dot(d, d), 0, 1)
            C[i] += g.weight * (a + t * d); tot[i] += g.weight
    ok = tot > 0
    C[ok] /= tot[ok][:, None]
    f = np.ones(n)
    f[ok] = k + (1 - k) * (keep[ok] / (keep[ok] + tot[ok]))   # lo pegado a la cabeza no se mueve
    N = W.copy(); N[ok] = C[ok] + (W[ok] - C[ok]) * f[ok][:, None]
    L = np.c_[N, np.ones(n)] @ Mi.T
    me.vertices.foreach_set('co', L[:, :3].ravel()); me.update()


def suavizar(o, it):
    m = o.modifiers.new('suave', 'CORRECTIVE_SMOOTH')
    m.iterations = it; m.factor = 0.5; m.smooth_type = 'LENGTH_WEIGHTED'; m.rest_source = 'ORCO'
    m.use_pin_boundary = True
    o.modifiers.move(len(o.modifiers) - 1, 0)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=m.name)


def reducir(o, objetivo):
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris <= objetivo: return
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = objetivo / tris; m.use_collapse_triangulate = True
    o.modifiers.move(len(o.modifiers) - 1, 0)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=m.name)


def ripstop(nombre, base, n=1024, celdas=48):
    """Tela técnica: cuadrícula ripstop fina + grano; devuelve (difuso, normal)."""
    y, x = np.mgrid[0:n, 0:n] / n
    rng = np.random.default_rng(7)
    g = (np.abs(np.sin(np.pi * x * celdas)) ** 40 + np.abs(np.sin(np.pi * y * celdas)) ** 40) * 0.6
    tram = 0.5 + 0.5 * np.sin(np.pi * x * celdas * 9) * np.sin(np.pi * y * celdas * 9)
    ruido = rng.normal(0, 1, (n, n))
    for _ in range(2): ruido = (ruido + np.roll(ruido, 1, 0) + np.roll(ruido, 1, 1)) / 3
    h = g + 0.12 * tram + 0.08 * ruido
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * 6, -gy * 6, np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    nor = np.dstack([nx / L * 0.5 + 0.5, ny / L * 0.5 + 0.5, nz / L * 0.5 + 0.5, np.ones_like(h)])
    dif = np.clip(base - 0.06 * g - 0.03 * ruido, 0, 1)
    dif = np.dstack([dif, dif, dif, np.ones_like(h)])
    out = []
    for suf, arr, cs in (('_d', dif, 'sRGB'), ('_n', nor, 'Non-Color')):
        im = bpy.data.images.new(nombre + suf, n, n)
        im.colorspace_settings.name = cs
        im.pixels.foreach_set(arr[::-1].astype(np.float32).ravel())
        im.file_format = 'JPEG'; im.pack()
        out.append(im)
    return out


def tela_nueva():
    d, nrm = ripstop('v3d_ripstop', 0.93)
    for mn in ('Shirt', 'JacketSeam', 'Pants', 'PantSeam'):
        m = bpy.data.materials.get(mn)
        if not m: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                nd.image = nrm if nd.image.name.endswith('_n') else d
        b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = 0.55 if mn.startswith('Shirt') or mn == 'JacketSeam' else 0.7


def ruido(n, escala, rng):
    """Ruido suave que se repite en los bordes (FFT con filtro)."""
    w = rng.normal(0, 1, (n, n))
    fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing='ij')
    k = np.sqrt(fx * fx + fy * fy) * n
    h = np.real(np.fft.ifft2(np.fft.fft2(w) * np.exp(-(k / escala) ** 2)))
    return (h - h.mean()) / (h.std() + 1e-9)


def normal_de(h, fuerza):
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * fuerza, -gy * fuerza, np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.dstack([nx / L * 0.5 + 0.5, ny / L * 0.5 + 0.5, nz / L * 0.5 + 0.5, np.ones_like(h)])


def imagen(nombre, arr, cs):
    n = arr.shape[0]
    im = bpy.data.images.new(nombre, n, n)
    im.colorspace_settings.name = cs
    im.pixels.foreach_set(arr[::-1].astype(np.float32).ravel())
    im.file_format = 'JPEG'; im.pack()
    return im


def detalle():
    """2.ª pasada: piel con poros y matices, guantes de cuero granulado (1024 px)."""
    rng = np.random.default_rng(11)
    n = 1024
    poros = np.clip(-ruido(n, 260, rng), 0, None) ** 2 * 0.5      # puntitos hundidos
    pliegue = ruido(n, 60, rng) * 0.06                             # relieve suave de la piel
    hp = pliegue - poros
    manchas = ruido(n, 10, rng)
    base = 0.95 + 0.008 * manchas - 0.02 * poros
    dif = np.dstack([np.clip(base * c, 0, 1) for c in (1.0, 0.98, 0.97)] + [np.ones((n, n))])
    piel = (imagen('v3d_piel_d', dif, 'sRGB'), imagen('v3d_piel_n', normal_de(hp, 1.6), 'Non-Color'))
    grano = ruido(n, 120, rng); celdas = np.abs(ruido(n, 40, rng))
    hc = 0.5 * grano - 0.8 * (celdas < 0.12)
    difc = np.dstack([np.clip(0.885 + 0.05 * grano, 0, 1)] * 3 + [np.ones((n, n))])
    cuero = (imagen('v3d_cuero_d', difc, 'sRGB'), imagen('v3d_cuero_n', normal_de(hc, 2.5), 'Non-Color'))
    for mn, (d, nrm) in (('Skin', piel), ('Gloves', cuero), ('GloveSeam', cuero)):
        m = bpy.data.materials.get(mn)
        if not m: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                nd.image = nrm if nd.image.name.endswith('_n') else d


def construir():
    cargar()
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    S = segmentos(rig)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        mat = o.data.materials[0].name if o.data.materials else ''
        if mat in SMOOTH: suavizar(o, SMOOTH[mat])
        if mat in SLIM: adelgazar(o, SLIM[mat], S)
        if mat in TARGET: reducir(o, TARGET[mat])
    tela_nueva()
    detalle()
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}
    tmp = os.path.join(tempfile.gettempdir(), 'v3d_out.glb')
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', export_draco_mesh_compression_enable=True,
                              export_draco_mesh_compression_level=6, export_skins=True, export_animations=False,
                              export_image_format='JPEG', export_apply=False)
    shutil.copy(tmp, DST)
    return tris


result = construir()
