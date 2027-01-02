# Zorro, cara 3 (2026-01-02)

Willy eligió la cara 3 («joven y fría») entre tres bocetos. Reemplaza la cara de `zorro7`; cuerpo, casco, huesos y gestos son los mismos.

- `persona.py <id>` (con `LV=u` o `LV=l`): parte de la cabeza y la textura **nuevas** del Clásico (`nico_v1` / `nico_v1b`), le saca barba y cejas, pasa la foto al tono de Zorro y mueve la forma. Ids: `z` la del juego, `n` la de los catorce (misma cara, más niña, sin cicatrices), `1` `2` `3` los bocetos.
- `arma.py u|l salida.wasm <id>`: pelo, cuello de tela, casco, huesos y archivo. Con `n` sale un archivo chico solo con cara y ojo.
- `todo.sh` hace los cuatro: `zorro_p`, `zorro_pl`, `zorro_n`, `zorro_nl`. Necesita los `datos/`, `corte.bin` y `equipo.png` de `../zorro7` (rutas en `DATOS`, `CORTE`) y los `eq_*` que saca `eq.py`. Borrar `ras.npy` si cambia la malla del Clásico.

En `index.html`: `zPiel` es la piel (sin brillo propio, poros, luz roja en el borde de la sombra, nariz y cachetes fríos); `zNino('')`/`zNino('l')` junta la cara de catorce con el cuerpo de siempre; `__zorroM.wear(true, edad)` la usa cuando la edad es menor a 16 (partes 1 a 4 de ZOR) y `CUT.ZAD.nino(T, 1)` la pone en un actor (el recuerdo de El Plomo en el prólogo).
Trampa: la «envoltura» de luz de la nieve (`lzEnv * lzF`) pinta rayas blancas en párpados, labios y aletas de la nariz; por eso `zPiel` baja el brillo en `aomap_fragment`, que va después.
