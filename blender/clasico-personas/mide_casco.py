import bpy, sys, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
CZ=-.075
def ge(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); return {o.name:o for o in bpy.data.objects if o.type=='MESH'}
y=lambda v: np.stack([v[:,0],v[:,2],-v[:,1]],-1)
for q,cas in (('u','v5u'),('b','v5b')):
    O=ge('../w/%s.glb'%cas); h=[O[k] for k in O if k.startswith('V3_Helmet')][0]; print(q,'huesos del casco',{h.vertex_groups[g.group].name for v in h.data.vertices for g in v.groups if g.weight>.01})
    h.data.calc_loop_triangles(); B=BVHTree.FromPolygons(y(np.array([h.matrix_world @ v.co for v in h.data.vertices])).tolist(),[tuple(t.vertices) for t in h.data.loop_triangles])
    for archivo in sys.argv[1:]:
        N=ge(archivo%q)
        for n,o in N.items():
            if n=='Icosphere': continue
            caras=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else ['malla']; nor=y(np.array([v.normal[:] for v in o.data.vertices]))
            for c in caras:
                P=y(np.array([(o.data.shape_keys.key_blocks[c].data[i].co if c!='malla' else v.co)[:] for i,v in enumerate(o.data.vertices)])); peor=0; k=0
                for p in P:
                    u=np.array([p[0],0,p[2]-CZ]); r=np.linalg.norm(u); u/=r+1e-9; H=B.ray_cast(V((0,p[1],CZ)),V(u),.4)
                    if H[0] is not None and r>H[3]: k+=1; peor=max(peor,r-H[3])
                print('  ',q,archivo%q,n,c,'fuera',k,'de',len(P),'peor %.1f mm'%(peor*1000))
