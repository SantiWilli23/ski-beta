# Llamadas de dibujo (2026-12-11)

Medido en la nube (Chromium + SwiftShader, hiperrealista, dominio). Las llamadas y los triángulos son exactos (envolviendo `renderBufferDirect`, sin contar instancias vacías); los ms de SwiftShader NO sirven como fps de un notebook.

| Punto | Baja antes | Baja después | Ultra antes | Ultra después |
|---|---|---|---|---|
| Base (Bajo Zero) | 439 | 362 | 428 | 345 |
| Pista A (mitad) | 295 | 235 | 300 | 240 |
| Pista B | 247 | 203 | 252 | 208 |
| Pista C | 243 | 181 | 254 | 192 |
| Cima de andarivel | 338 | 283 | 349 | 294 |

Triángulos: +2 a +6 % (lo fundido ya no se descarta por cámara). Incluye el pase de sombra y el postproceso.

Cambios: nieve cercana en bloques grandes (anillos 0-1 en uno, 2-3 en cuatro; ~58 → ~12 llamadas), cables y sombras de contacto de todos los andariveles en una malla, piezas quietas de estaciones/talleres fundidas entre sí.

Pendiente (lo que más pesa aún): torres instanciadas por módulo y material (~95), mallas lejanas de estación (~32, una por estación), terreno lejano en trozos (~22).
Herramienta: el contador F9 / `?fps=1` muestra llamadas y triángulos en vivo.

## Pantalla dividida (2 jugadores)

Medido igual (SwiftShader, pista Sol, ~6 s después de salir, `renderer.info`): cada mitad se dibuja con calidad Baja real (sin sombras ni postproceso) y lleva a los dos esquiadores.

| Estilo | 1 jugador (escena, Baja con sombras) | una mitad | las dos mitades (por cuadro) |
|---|---|---|---|
| Estilizado | 307 llamadas, 1,35 M tris | 257, 1,07 M | 514, 2,14 M |
| Hiperrealista | 341, 2,18 M | 306, 1,91 M | 613, 3,85 M |

O sea, unas 2,0-2,5 veces las llamadas de una vista. Sin medir fps reales en el notebook del usuario.
