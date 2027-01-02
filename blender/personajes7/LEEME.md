# Ropa de Tomás con cuerpo (1 ene 2027)

Parte de `tomas_t1.wasm` (Ultra) y `tomas_t1l.wasm` (Baja) tal como salían de `../zorro6` y deja los mismos archivos con parka acolchada, pantalón ancho sobre la bota, cierre entero, costuras, bolsillos y sombra propia. Solo pide python con numpy y pillow, node y three r128 (`THREE_DIR`).

1. Modelos de partida: `git show c373205:models/tomas_t1.wasm > viejo.wasm` (y `t1l`). No volver a pasar el guion por un modelo ya pasado: se infla dos veces.
2. `node dec.cjs viejo.wasm u` (Baja: carpeta `l`).
3. `python3 ropa.py u` (o `l`): deja `uo/` con la malla y las tres texturas.
4. `node enc.cjs viejo.wasm uo ../../models/tomas_t1.wasm`.

En `ropa.py`: `H_ch` y `H_pa` son el relieve de chaqueta y pantalón ('g' va en la malla, 'f' en el mapa), `pal` los colores del diseño, `costura` y `cierre` los detalles.
En el juego: materia 9.8 y `tomas()` del módulo `LUZ` (tela, plástico, sombra propia y sombra en la nieve), y `skiActor` (baches y velocidad).
