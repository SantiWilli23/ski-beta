import numpy as np; from PIL import Image; from ai_edge_litert.interpreter import Interpreter
_i=Interpreter('/home/claude/c2/face_landmark.tflite'); _i.allocate_tensors(); _o=_i.get_output_details(); _q=Interpreter('/home/claude/c2/iris_landmark.tflite'); _q.allocate_tensors(); _qo=_q.get_output_details()
def _corre(im,c,s,r=0):
    a=np.deg2rad(r); k=s/192; M=(k*np.cos(a),-k*np.sin(a),c[0]-s/2*np.cos(a)+s/2*np.sin(a),k*np.sin(a),k*np.cos(a),c[1]-s/2*np.sin(a)-s/2*np.cos(a)); x=np.asarray(im.transform((192*3,192*3),Image.AFFINE,(M[0]/3,M[1]/3,M[2],M[3]/3,M[4]/3,M[5]),Image.BICUBIC).resize((192,192),Image.BOX)).astype(np.float32)[None]/255
    _i.set_tensor(_i.get_input_details()[0]['index'],x); _i.invoke(); L=f=None
    for d in _o:
        v=_i.get_tensor(d['index'])
        if v.size==1404: L=v.reshape(468,3).astype(float)
        else: f=float(v.ravel()[0])
    return np.c_[L[:,0]*M[0]+L[:,1]*M[1]+M[2],L[:,0]*M[3]+L[:,1]*M[4]+M[5],L[:,2]*k],f
def cara(im,c,s):
    im=im.convert('RGB')
    for _ in range(4): L,f=_corre(im,c,s); lo,hi=L[:,:2].min(0),L[:,:2].max(0); c=(lo+hi)/2; s=(hi-lo).max()*1.5
    R=[]
    for dx in (-.03,0,.03):
        for dy in (-.03,0,.03):
            for e in (.94,1,1.07): R.append(_corre(im,c+np.array([dx,dy])*s,s*e)[0])
    L=np.median(R,0); ojos={}
    for lado,(a,b) in {'der':(33,133),'izq':(362,263)}.items():   # índice: ojo de la izquierda de la imagen y el de la derecha
        p,q=L[a,:2],L[b,:2]; cc=(p+q)/2; w=np.linalg.norm(q-p)*2.3; k=w/64; cr=im.transform((192,192),Image.AFFINE,(k/3,0,cc[0]-w/2,0,k/3,cc[1]-w/2),Image.BICUBIC).resize((64,64),Image.BOX)
        if lado=='izq': cr=cr.transpose(Image.FLIP_LEFT_RIGHT)
        _q.set_tensor(_q.get_input_details()[0]['index'],np.asarray(cr).astype(np.float32)[None]/255); _q.invoke(); v={_q.get_tensor(d['index']).size:_q.get_tensor(d['index']).reshape(-1,3) for d in _qo}; E,I=v[213],v[15]
        g=lambda X:np.c_[((63-X[:,0]) if lado=='izq' else X[:,0])*k+cc[0]-w/2,X[:,1]*k+cc[1]-w/2]; ojos[lado]=(g(E),g(I))
    return L,f,ojos
