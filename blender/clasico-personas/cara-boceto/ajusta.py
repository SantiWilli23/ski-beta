# ajusta una camara a la foto del boceto, deforma la cabeza de Nico hacia ella y proyecta la foto a la textura
import numpy as np, cv2, json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from lib import *
foto = cv2.imread('cara_boceto.png').astype(np.float32)          # 880x1040
pos = np.load('nico_pos.npy')
# (pixel en la vista de frente de Nico, pixel en la foto, peso)
L = {'ojoR_ext': ((258,405),(343,340),1), 'ojoR_int': ((408,411),(488,349),1), 'pupR': ((350,405),(402,336),1),
     'ojoL_int': ((592,411),(668,362),1), 'ojoL_ext': ((742,405),(828,353),1), 'pupL': ((650,405),(748,355),1),
     'cejaR_ext': ((272,289),(268,268),.5), 'cejaR_pico': ((385,258),(420,210),.5), 'cejaR_int': ((446,297),(555,234),.5),
     'cejaL_int': ((554,297),(668,238),.5), 'cejaL_pico': ((615,258),(760,218),.5), 'cejaL_ext': ((730,289),(846,256),.4),
     'puente': ((500,408),(580,352),.7), 'punta': ((500,600),(622,565),1), 'base_nariz': ((500,645),(592,612),1), 'alaR': ((424,615),(502,585),1), 'alaL': ((576,615),(690,590),1),
     'bocaR': ((378,756),(440,742),1), 'bocaL': ((622,756),(704,746),1), 'labio_a': ((500,728),(585,712),1), 'labio_b': ((500,822),(580,786),1),
     'menton': ((500,1000),(575,975),.6), 'oreja_a': ((124,392),(25,325),.4), 'oreja_b': ((152,630),(85,600),.4)}
names = list(L); X = np.array([pos[L[n][0][1], L[n][0][0]] for n in names]); U = np.array([L[n][1] for n in names], float); w = np.array([L[n][2] for n in names])
assert (np.abs(X).sum(1) > 0).all(), [n for n, x in zip(names, X) if not x.any()]
FOC = 5000.0; CX, CY = 440, 520
def cam(p): R = Rotation.from_rotvec(p[:3]).as_matrix() @ np.diag([-1., -1., 1.]); return R, p[3:6]
def proj(p, Q):
    R, t = cam(p); C = Q @ R.T + t; return C[:, :2] / C[:, 2:] * FOC + [CX, CY], C[:, 2]
p0 = np.array([0, .3, 0, 0, 1.34, 1.2])
sol = least_squares(lambda p: ((proj(p, X)[0] - U) * w[:, None]).ravel(), p0, loss='soft_l1', f_scale=20, x_scale=[.2, .2, .2, .05, .05, .3])
p = sol.x; res = U - proj(p, X)[0]
print('giro (grados)', np.degrees(p[:3]).round(1), 'dist', p[5].round(2), 'error medio px', np.abs(res).mean().round(1))
for n, r in zip(names, res): print(n, r.round(0), end='; ')
np.save('cam.npy', p); np.save('lm_x.npy', X); np.save('lm_res.npy', res)
