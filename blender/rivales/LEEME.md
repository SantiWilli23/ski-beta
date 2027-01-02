# Rivales de las carreras (2 ene 2027)
Martina (a), Isidora (b), Pancho (c) y Benja (d) están armados con las piezas del clásico (`skier_v5u` para Ultra, `skier_v5` para Baja): otro cuerpo, otra ropa pintada, otra cara (la cabeza de Nico deformada, con el guion de las caras de Zorro), pelo, barba, mochila, esquís y bastones propios.
1. `node dec.cjs ../../models/skier_v5u.wasm in/u` y `skier_v5.wasm in/b` sueltan las piezas del clásico.
2. Caras: `caras/p5..p8.webp` (piel) y `c5..c8.npz` (malla), hechas con `persona8.py`. Van en `z8/` al lado de `build.py` (las pieles como PNG).
3. `bash todo.sh "a b c d" "u l"`: cuerpo (`build.py`), esquí y bastón (`equipo.py`), textura y GLB (`enc2.cjs`, necesita three y meshoptimizer; revisar las rutas del principio). Sale `models/rival_<x>.wasm` (Ultra) y `rival_<x>l.wasm` (Baja, más la malla de lejos).
Colores, medidas y dibujo de cada uno: el diccionario `R` y la función `chaq` de `build.py`. En el juego los arma y dibuja `RIVM` (index.html).
Una sola malla y una sola textura por corredor: el color va por vértice y el alfa del color es el tipo de material (`TY`), que el shader busca en la tabla `TIPO` de `RIVM`.
