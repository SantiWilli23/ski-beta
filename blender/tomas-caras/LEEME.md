# Tres bocetos de cara para Tomás (2 ene 2027), ninguno en el juego todavía
Un retrato de un niño que no existe (`foto1.webp`, hecho con IA) proyectado sobre la cabeza de Nico (la del Clásico), deformada a proporciones de niño. 1 castaño, 2 trigueño, 3 rubio.
1. `python3 caras.py 1|2|3` (con `com.py` y `ras.py` de `../personajes7` al lado): deja malla, atlas, relieve, ojo y pelo.
2. `cara.js` los pone sobre Tomás en el juego abierto, solo para la foto.
La malla conserva los vértices de Nico, así que sus gestos (`masCaras`) se pueden pasar a la cara elegida.

## Segunda ronda (2 ene): 1A redondo, 1B pillo, 1C tranquilo. Willy eligió la 1B
Mismo retrato, pero la forma 3D del niño sale de 468 puntos de la cara (modelo libre de MediaPipe, corre sin internet) y no de estirar a mano la cabeza del Clásico.
1. `lm.py` y `p1.py` sacan los puntos; ya están guardados en `lms.npz`.
2. `base.py` lleva la cabeza de Nico a esa forma y alisa la piel dejando quietos ojos, nariz y labios.
3. `pelotex.py` pinta los mechones y `caras2.py 1|2|3` arma cada cara.
4. `cara2.js` las pone en el juego abierto, solo para la foto.

## La elegida, 1B, en el juego (2 ene): `models/tomas_v5.wasm` (Ultra) y `tomas_v5l.wasm` (Baja)
1. `python3 cara5.py`: forma, piel, párpados pintados sobre el ojo cerrado, cejas y mechones. Deja `trabajo.npz` y las texturas.
2. `python3 arma5.py u|l salida.wasm`: dientes, encías, lengua, fondo del ojo, 18 huesos (los mismos nombres `c_*` de v4), 13 formas y el archivo final. El cierre del ojo sale del parpadeo que ya tenía la cabeza de Nico. Para Baja usa `simpl.mjs` (meshoptimizer).
3. Usa de `tomas_v4` solo el forro, la correa y el aro del cuello. En el juego la viste `CAR4` (`index.html`): el pelo (`pelo4`) y el aro (`aro4`) van aparte de la piel.
