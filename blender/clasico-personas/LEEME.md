# Personas para el Clásico
Cabezas hechas con MakeHuman (CC0) y bpy, sin assets externos: a = Mateo, b = **Nico (en el juego)**, c = Leo, d = Bastián, e = Kenji. Rasgos de cada una en `cfg.py`.

1. Carpeta de trabajo `T` con `T/mh/makehuman` (git clone de makehumancommunity/makehuman), `T/mh/whl/makehuman/data/targets.npz` (del wheel de `pip download makehuman`), `T/w/v5u.glb` (`gltf-transform copy models/skier_v5u.wasm T/w/v5u.glb`), `T/node` (npm: @gltf-transform/core, extensions, functions, sharp) y estos scripts en `T/p`. `pip install bpy scipy pillow`.
2. `bash todo.sh "a b"`: cabeza.py (malla y expresiones) -> pinta.py (texturas) -> arma.py (`glb/a.glb`, con morphs sonrisa, risa, susto, concentrado, parpadeo; `a` también escribe `glb/ropa.glb`, el Clásico sin cara, para capturas).
3. Versión para el juego: `python nico.py` (malla única con atlas; quita lo que tapan casco y chaqueta) y `node comprime.mjs` -> `juego/nico_v1.wasm` (Ultra) y `juego/nico_v1b.wasm` (Baja). Se copian a `models/`. Para poner a otra persona: cambiar la `b` por su letra en nico.py (`sys.argv` y los nombres `tex/b_*`, `build/b.npz`); el juego espera una barba en `_MASC` (puede ser toda cero) y el color de la barba está en `texRuido` de index.html.
4. En el juego: módulo `NICO` de index.html (materiales, barba por capas, qué malla se dibuja según la cámara y `gesto()`, que elige la expresión). `window.__nicoCara = 'risa'` fija una expresión.
5. Capturas: `node juego.cjs real cara:risa,cuerpo:base:zorro` (toma:expresión:traje; `real` = Ultra, `realb` = Baja, `actual` = la cara anterior, una letra = esa propuesta). `node gestos.cjs` comprueba que cada situación pone su cara. Necesitan Playwright y las librerías en `~/.cache/ski-bench` (ver `tools/rendimiento/preparar.sh`).
6. La cabeza tiene que caber en el casco: `cabe()` de nico.py la mete 6 mm por dentro de la cáscara (sin eso la nuca salía 3 cm). Comprobar con `python mide_casco.py juego/nico_%s.glb` (necesita `T/w/v5u.glb` y `T/w/v5b.glb`, este último de models/skier_v5.wasm): todo debe decir `fuera 0`. Si cambia la forma del casco, volver a correr nico.py.
7. `node juego.cjs real c135y30:base:zorro` = la cabeza de cerca a 135 grados y 30 cm más arriba; `node movimiento.cjs real` = girando, saltando, cayendo y levantándose.

## Cara del boceto (2027-01-01)
Willy eligió la cara de la primera fase del boceto helado como cara por defecto del Clásico. `cara-boceto/` la pasa a la cabeza de Nico sin rehacerla (gestos, boca y casco siguen iguales):
1. `orig/`: los `nico_v1.wasm` y `nico_v1b.wasm` de antes de la cara nueva (`git show 200bd5b:models/nico_v1.wasm`). Nunca partir de los nuevos.
2. `node saca.mjs` (vértices y texturas a `w/`), `python ver.py` (vista de frente y posición 3D por pixel), `python ajusta.py` (cámara de la foto a partir de los puntos marcados), `python proyecta.py` (mueve la cara hasta 7 mm, pinta el atlas con la foto, recorta la barba), `node mete.mjs` y `comprime.mjs`.
3. El color de cada pelo de la barba sale del atlas (`matBarba` en index.html). Necesita numpy, scipy, opencv y `node/` con gltf-transform y sharp.
