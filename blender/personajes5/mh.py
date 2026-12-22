"""Malla base y objetivos de MakeHuman (CC0). MH_OBJ = base.obj (viene en el wheel `anny`, anny/data/mpfb2/3dobjs/base.obj) y MH_NPZ = targets.npz (wheel `makehuman`)."""
import os, numpy as np
H = os.path.expanduser('~/.cache/mh/')
OBJ = os.environ.get('MH_OBJ', H + 'an/anny/data/mpfb2/3dobjs/base.obj'); NPZ = os.environ.get('MH_NPZ', H + 'whl/makehuman/data/targets.npz')
_z = None
def Z():
    global _z
    if _z is None: _z = np.load(NPZ)
    return _z
def base():
    V, G, g = [], {}, None
    for l in open(OBJ):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '): G.setdefault(g, []).append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
    return np.array(V), G
def add(V, n, w):
    z = Z(); V[z['targets/' + n + '.index']] += w * z['targets/' + n + '.vector'] / 1000.0
def both(V, n, w):
    if '{lr}' in n:
        for a in 'lr': add(V, n.replace('{lr}', a), w)
    elif '{s}' in n:
        for a in ('left', 'right'): add(V, n.replace('{s}', a), w)
    else: add(V, n, w)
