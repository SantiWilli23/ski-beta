from lib import *
J, P, N, UV, F = carga('u'); tex = cv2.imread('w/u_tex0.png')
img, pos, cov = render(P, N, UV, F, tex); cv2.imwrite('nico_frente.png', img); np.save('nico_pos.npy', pos); print(P.min(0), P.max(0))
cv2.imwrite('atlas_ver.png', cv2.resize(tex, (1024, 1024)))
