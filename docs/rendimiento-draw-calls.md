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

## Tanda 3 (2026-12-11): solo pantalla dividida

Mismo banco (Chromium + SwiftShader, pista Sol, salida, las dos vistas por cuadro, `renderer.info.render.calls`). Todo vive dentro del módulo SPLIT y se deshace al salir: el modo de 1 jugador no cambia (249 llamadas antes y después).

| Dividida | Antes (tanda 2) | Después | Cambio | Triángulos |
|---|---|---|---|---|
| Hiperrealista | 386 | 162 | -58 % | 2,48 M → 2,03 M |
| Estilizado | 292 | 146 | -50 % | 1,64 M → 1,63 M |

En una partida simulada de 1500 cuadros (los dos jugadores corriendo) el hiperrealista osciló entre 77 y 175 llamadas.

Qué se hizo (`LITE` e `ICULL` en el módulo SPLIT, antes de `S.frame`):
- **Esquiador ligero (`LITE`)**: cada esquiador costaba ~33 llamadas por vista (66 por vista con el rival). Justo antes de dibujar, las piezas visibles que comparten esqueleto se funden en UNA malla con el color ya mezclado en los vértices (color del material x color de vértice x color medio de la textura; en el estilizado, un material toon con la misma rampa). Se ocultan las piezas originales, se dibuja, y se restauran: el código del juego nunca ve el cambio. Se omiten costuras, cremalleras, correas, hebillas, ojos y ventilas (a esta distancia no se ven; baja también los triángulos). La lente de las gafas y los logos (transparentes) siguen como piezas aparte. Se vuelve a fundir solo si cambia el traje, el estilo, la visibilidad de una pieza o un color (ropero, tono de piel, diseño de esquís).
- **Instancias fuera de vista (`ICULL`)**: las mallas instanciadas (bosque, torres, sillas, puertas, rocas) se dibujaban en las dos vistas aunque todas sus instancias quedaran detrás de la cámara. Se guarda el centro y radio de cada instancia (solo se rehace si cambian las matrices) y, si ninguna toca la vista, no se dibuja.
- **Alcance de dibujo**: en dividida, lo que queda a más de 420 m de la cámara (edificios y torres del fondo, de ~20 píxeles) no se dibuja. Es lo único visible: aparece al acercarse.

Pérdidas visibles solo en dividida: la ropa pierde el relieve de tela y el brillo del casco/botas (un solo material), las gafas siguen con lente y marco pero sin cremalleras ni costuras, y el fondo lejano aparece a 420 m.
Interruptores para comparar en consola: `__split.lite = false`, `__split.icull = false`.

## Banco automático (2026-12-12)

Herramienta repetible en `tools/rendimiento/` (ver `LEEME.md` ahí). Misma regla que antes: llamadas y triángulos son exactos; los ms son CPU de JS en SwiftShader y solo comparan entre sí. **No medible en la nube:** fps y tiempo de GPU reales (los da F9 en el equipo del usuario).

Estado de main (`b5c6189`, hiperrealista salvo donde se indica). Base completa guardada en `tools/rendimiento/base.json`:

| Escena | Estilizado Baja | Estilizado Ultra | Hiperrealista Baja | Hiperrealista Ultra |
|---|---|---|---|---|
| Pista suelta, salida | 242 | 236 | 264 | 265 |
| Dominio, base | 325 | 322 | 336 | 337 |
| Dividida (las dos vistas, Baja forzada) | 152 | (igual) | 170 | (igual) |

Triángulos: suelta 1,3 M (estil.) / 2,2 M (real, esta cuenta); dominio 2,5-2,6 M; dividida 1,6-2,6 M. CPU de dibujo por cuadro: suelta 2-3 ms, dominio 3-6 ms, dividida 4-7 ms.

### Cambios recientes, commit por commit (hiperrealista, Baja; llamadas · triángulos)

| Commit | Qué entró | Suelta | Dominio | Dividida |
|---|---|---|---|---|
| 845c841 | punto de partida (fin de tanda 3) | 257 · 1,63 M | 337 · 2,48 M | 162 · 2,03 M |
| b997132 / 8c2211f | perfiles, Tomás nuevo y acompañante | 257 | 331 / 337 | 162 |
| ad7e49b | pistas, andariveles y vallas | 263 | 333 · 2,35 M | 168 |
| eaecf4a | efectos de nieve | 263 | 324 · 2,26 M | 168 |
| aaf247a | cámara dinámica | 263 | 333 | 168 |
| 3389ea9 | flechas en la nieve, Tomás | 264 | 333 | 168 · 2,36 M |
| ffb7af4 | montañas realistas | 263 | 339 · 2,38 M | 168 |
| 5c7b0c8 | sensación de velocidad (postes/bultos) | 264 | 340 · 2,41 M | 170 |
| b5c6189 | caídas (HEAD medido) | 264 | 340 | 170 |

Conclusión: ninguna de las tandas recientes (nieve, cámara, velocidad, historia, Tomás, montañas) subió las llamadas de forma importante: en total +7 en suelta (+2,7 %, casi todo de ad7e49b: vallas/pistas), +3 en dominio y +8 en dividida (+5 %, de ad7e49b y el postproceso de velocidad). Lo que sigue pesando es lo que ya estaba: esquiador hiperrealista (~30 llamadas), torres y sillas cercanas, bosque. Los ms por commit tienen ruido (un 17 ms suelto en 441d3ee es una muestra mala, no un cambio).
