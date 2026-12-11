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

## Tanda 2 (2026-12-11): pista suelta y pantalla dividida

Medido igual (Chromium + SwiftShader, pista Sol, salida; cuenta cada llamada real de `renderBufferDirect`, sin instancias vacías ni rangos vacíos, incluye pase de sombra en 1 jugador). Antes = 9e68ecf.

| Escenario | Antes | Después | Cambio |
|---|---|---|---|
| 1 jugador, hiperrealista, Baja (salida) | 342 | 251 | -27 % |
| 1 jugador, hiperrealista, Ultra (salida) | 342 | 251 | -27 % |
| 1 jugador, hiperrealista, km 450 | 283 | 230 | -19 % |
| 1 jugador, estilizado (salida) | 313 | 224 | -28 % |
| Dividida, hiperrealista (las dos vistas) | 607 | 386 | -36 % |
| Dividida, estilizado (las dos vistas) | 506 | 292 | -42 % |

Triángulos: 1 jugador -7 % (real) / +1,5 % (estilizado); dividida -23 % (real) / -15 % (estilizado) por quitar el parche de nieve.

Qué se hizo:
- Puertas del slalom: todos los palos y banderines son instancias (rojo, azul y apagada = ya pasada): ~54 → ≤9 llamadas. `gateSync()` pone las matrices cada cuadro (palo rozado, puerta siguiente más alta).
- Montañas (`ringSectors`) y terreno (`splitRows`): UNA malla por capa con todos los índices; `onBeforeRender` mira los sectores contra la cámara que dibuja (cada vista de la dividida, la de sombra) y fija `drawRange` al tramo que se ve (`rangeMesh`). Sin llamadas extra por tener más sectores.
- `mergeQueue()`: señales de obstáculos, flechas pintadas, postes de banderas de la meta y edificios quietos se funden por material y trozo de 150 m (se anotan en `STQ` al crearlos).
- Bosque y rocas instanciados en trozos de 240 m (antes 80) y lejanos de 300-400 m.
- Torres: la versión lejana de cada módulo es una sola InstancedMesh con el color en los vértices (`twLoMerged`, acabado `twlo` como las sillas lejanas; `TW_LO` cambia entre color sRGB y lineal al cambiar de estilo).
- Pantalla dividida: el parche de nieve aplastable (que ya no se actualiza ahí) se oculta; el rival fuera de la imagen no se dibuja y a más de 20 m se omiten sus detalles diminutos (`rivalCull`).

Lo que queda: el esquiador hiperrealista son ~30 llamadas por esquiador (23 piezas PBR con color y acabado propios que el código cambia en vivo: ropero, tono de piel), o sea ~60 por vista en dividida. No se pueden fundir sin perder esas personalizaciones; el siguiente paso sería un material único con color por vértice o textura de atlas para las piezas chicas. También quedan sillas cercanas (~17 por vista), torres cercanas (~8) y rocas del bosque (~15).
