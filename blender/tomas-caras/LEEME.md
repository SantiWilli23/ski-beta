# Tres bocetos de cara para Tomás (2 ene 2027), ninguno en el juego todavía
Un retrato de un niño que no existe (`foto1.webp`, hecho con IA) proyectado sobre la cabeza de Nico (la del Clásico), deformada a proporciones de niño. 1 castaño, 2 trigueño, 3 rubio.
1. `python3 caras.py 1|2|3` (con `com.py` y `ras.py` de `../personajes7` al lado): deja malla, atlas, relieve, ojo y pelo.
2. `cara.js` los pone sobre Tomás en el juego abierto, solo para la foto.
La malla conserva los vértices de Nico, así que sus gestos (`masCaras`) se pueden pasar a la cara elegida.

## Segunda ronda (2 ene): 1A redondo, 1B pillo, 1C tranquilo. Tampoco están en el juego
Mismo retrato, pero la forma 3D del niño sale de 468 puntos de la cara (modelo libre de MediaPipe, corre sin internet) y no de estirar a mano la cabeza del Clásico.
1. `lm.py` y `p1.py` sacan los puntos; ya están guardados en `lms.npz`.
2. `base.py` lleva la cabeza de Nico a esa forma y alisa la piel dejando quietos ojos, nariz y labios.
3. `pelotex.py` pinta los mechones y `caras2.py 1|2|3` arma cada cara.
4. `cara2.js` las pone en el juego abierto, solo para la foto.
