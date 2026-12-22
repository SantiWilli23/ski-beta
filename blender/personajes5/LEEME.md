# Cabezas de Tomás y de Zorro el rival (v5)

Cara: MakeHuman (CC0) deformada con estilo propio. Casco, antiparras, pelo, correa, cejas, orejas y melena: hechos por código.

1. Datos (PyPI, CC0): `targets.npz` sale del paquete `makehuman` y `base.obj` del paquete `anny`. Van en `~/.cache/mh/` (rutas en `mh.py`).
2. `python cabezas.py tomas|zorro alta|baja cabeza.glb` (pide bpy, numpy, scipy, pillow).
3. `node une.mjs modelo_viejo.glb cabeza.glb models/tomas_v3.wasm` (alta = `_v3`, Ultra; baja = `_v3l`). Zorro: `OSCURO=1 TELA="#2e1f52,#c15bff"` (OSCURO baja los lilas del cuerpo viejo). El modelo viejo sale de git: `git show 933f236~1:models/tomas_v3.wasm`.

Perillas: forma de la cara y expresiones en `cara.py` (`CFG`, `EX`); pintura, casco, cejas y orejas en `estilo.py`.
En el juego: `buildFace5` y `updateFace5` (index.html). Cada gesto es una mezcla de morphs; three r128 usa a la vez los 8 más fuertes.
Trampas: `getX` de three r128 no desnormaliza; por eso cara y ojos van en enteros ±1 m y sin escala en el nodo. gltf-transform escribe mal los `sparse` normalizados (`une.mjs` lo corrige).
