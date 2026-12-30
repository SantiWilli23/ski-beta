import os
import numpy as np
# carpeta makehuman/data de https://github.com/makehumancommunity/makehuman (la malla base, las formas y los pesos son CC0)
R=os.environ.get('MAKEHUMAN_DATA','makehuman/makehuman/data').rstrip('/')+'/'
def base():
    V=[];VT=[];F=[];FT=[];G=[];g=None;names=[]
    for l in open(R+'3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '):
            g=l.split()[1]
            if g not in names: names.append(g)
        elif l.startswith('f '):
            p=[s.split('/') for s in l.split()[1:]]
            F.append([int(a[0])-1 for a in p]); FT.append([int(a[1])-1 for a in p]); G.append(names.index(g))
    return np.array(V),np.array(VT),F,FT,np.array(G),names
def target(V,name,w):
    for l in open(R+'targets/'+name+'.target'):
        if l[0]=='#' or not l.strip(): continue
        i,x,y,z=l.split()[:4]; V[int(i)]+=w*np.array([float(x),float(y),float(z)])
    return V
