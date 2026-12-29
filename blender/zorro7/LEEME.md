# Zorro, ahora una persona (2026-12-27)

Lo pidió Willy ("no vale la pena que siga siendo un zorro humanizado") y eligió el diseño entre bocetos: mezcla del 1 (cara, pelo colorín, cicatriz) y el 2 (traje de carrera, casco), más moreno, cara más chica y menos cuadrada, más cicatrices y más cara de malo.

Salida: `models/zorro_p.wasm` (Ultra) y `models/zorro_pl.wasm` (Baja y Media). Nodos: `cuerpo` (25 huesos `h_*`), `cara4` (18 huesos `c_*` y gestos sm sad pk gr sk bd bw blR blL sq wi, como la cara de Tomás), `casco4`, `lente4`, `ojo4`, bastones y esquís.

1. `datos/`: mallas de Zorro y Tomás sacadas del juego abierto (`exporta.js` corre en la página; guarda `<modelo>__<malla>__<atributo>.f32` y `meta.json`). No van en el repo (18 MB).
2. `LV=u python3 persona.py 4` y `LV=l python3 persona.py 4`: cara (`cz_u.npz`, `cz_l.npz`) y una foto de control.
3. `python3 arma.py u zorro_p.wasm` y `python3 arma.py l zorro_pl.wasm`: pelo, cuello de tela, casco, huesos, pesos, cuerpo y archivo final. La liviana usa `liviano.mjs` (meshoptimizer, ruta en `MO`).

`corte.bin`: triángulos del cuerpo que quedan al sacar la cola y el cuello de piel. `equipo.png`: textura del casco.

En el juego (`index.html`): `ZPER` (`?zorro=0` vuelve al zorro de antes), `zTraje` pinta el traje sobre la tela de siempre, `ZAD.pon`/`CAR4.viste` lo ponen en las escenas y carreras, y `ZORM` lo pone como esquiador del jugador (traje `zorro`, o `window.__zorroM.wear(true|false)`).
Trampas: el mismo traje se usa en las tres etapas de la historia; las piezas pegadas a la chaqueta (zorro de la espalda, estrella, tiras) no se simplifican en la liviana porque la tela las atraviesa; sus mallas llevan `noSlim` para que el esquiador liviano no les cambie los triángulos (la geometría se comparte con las escenas).
