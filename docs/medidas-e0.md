# Medidas de partida (E0)

Base: rama `diseno2-e0` sobre main `d7a154f`. Servidor local `scripts/serve.mjs`, navegador integrado (1024x768, GPU Intel UHD integrada, ANGLE/D3D11), sin Blender renderizando durante la medida.

## Esquiador (`__ski.skier`, mallas visibles)

| Estilo | Triángulos | Mallas | Draw calls (materiales) | Notas |
|---|---|---|---|---|
| Estilizado | 283.454 | 33 | 39 | 141.744 del cuerpo (18 mallas) + 141.710 de contornos (15 mallas, casco invertido) |
| Hiperrealista | 143.582 | 24 | 30 | sin contornos |

Meta E1: no bajar de ~141.700 triángulos de cuerpo reales; <=12 draw calls.

## Escena completa por fotograma (`renderer.info`, incluye sombras y posproceso)

| Posición (`tools/bench.html`) | Estilizado: calls / triángulos | Hiperrealista: calls / triángulos |
|---|---|---|
| A (salida, 11 s) | 403 / 4,27 M | 403 / 4,35 M |
| B (z=-1110) | 209 / 3,51 M | 226 / 3,95 M |
| C (4,2 s) | 407 / 4,19 M | 401 / 4,29 M |
| D (z=-520) | 421 / 3,98 M | 430 / 4,26 M |

## FPS: no fiable en esta máquina

En las cuatro posiciones y en los dos estilos salieron 1,0 a 1,7 fps (A 1,4 / B 1,0 / C 1,2-1,3 / D 1,1). Es casi igual en los dos estilos, lo que apunta al límite del navegador integrado o de la GPU Intel, no al juego. Sirven solo como comparación relativa entre medidas hechas con este mismo navegador. Para fps reales hay que medir en el equipo de juego o con una GPU dedicada.

## Carga

- Tiempo hasta que `window.__ski` existe: 52-60 s desde la navegación (servidor local; 3 cargas).
- Descargado hasta ese momento: 11,4 MB (62 peticiones). Los grandes: `car_gondola_roja.wasm` 2,1 MB, `skier.wasm` 2,0 MB, `skier_real.wasm` 2,0 MB, `car_silla.wasm` 1,2 MB.
- Carpeta `models/` en disco: 23,6 MB de modelos nuevos `.wasm` (tras borrar `skier_new.wasm`, 13 MB que el juego no cargaba) + 7,3 MB en `models/old`.

## Vista por pasos (`?paso=N`)

`index.html?paso=1` arcilla gris sin mapas; `2` colores planos; `3` solo color y textura base; `4` material completo; `5` suma luz de relleno; `6` suma sombras; `7` suma niebla y partículas; sin parámetro (u `8`) = juego completo con posproceso. Los pasos 1-4 van sin sombras, niebla, partículas ni posproceso. Solo para pruebas de diseño; no cambia teclas.
