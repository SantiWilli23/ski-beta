"""Malla de cabeza de MakeHuman (CC0) -> coordenadas del esquiador, con morphs lineales."""
import os, json, numpy as np
R = os.environ.get('SCR', os.path.abspath('..')); D = R + '/mh/makehuman/makehuman/data'
_z = None
def Z():
    global _z
    if _z is None: _z = np.load(R + '/mh/whl/makehuman/data/targets.npz')
    return _z
def base():
    V, VT, G, GT, g = [], [], {}, {}, None
    for l in open(D + '/3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '):
            q = [x.split('/') for x in l.split()[1:]]
            G.setdefault(g, []).append([int(a[0]) - 1 for a in q]); GT.setdefault(g, []).append([int(a[1]) - 1 for a in q])
    return np.array(V), np.array(VT), G, GT
def add(V, n, w):
    z = Z(); V[z['targets/' + n + '.index']] += w * z['targets/' + n + '.vector'] / 1000.0
def both(V, n, w):   # objetivos con l-/r- o left/right
    if '{s}' in n:
        for a in (('l', 'r') if n.split('{s}')[1].startswith('-') and '-{s}-' not in n else ('left', 'right')): add(V, n.replace('{s}', a), w)
    else: add(V, n, w)
