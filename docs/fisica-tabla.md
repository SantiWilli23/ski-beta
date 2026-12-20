# Física: valores clave y resultados (2026-12-11, simulación numérica)

Banco de pruebas en `tools/fisica/` (Playwright sin cabeza + `domainStep` con teclas, pendiente forzada con `PH.dbg.along`).
Necesita `three@0.128.0` y `meshoptimizer@1.3.0` (`npm pack`) descomprimidos en `three/package` y `mo/package` dentro de la carpeta indicada por `SKI_DEPS`, y el repo en `/home/user/ski-beta`.
Ejecutar: `NODE_PATH=$(npm root -g) node tools/fisica/t3.js` (giros, cuña, S), `t4.js` (caídas), `t5.js` (saltos), `t6.js` (esquís).

Pendiente real por clase de pista (tan): novicia 0,10 · fácil 0,19 · intermedia 0,25 · avanzada 0,30.

| Requisito | Valor clave | Resultado medido |
|---|---|---|
| Aceleración y tope >47 km/h | `DRAGK`, `DRAG_TUCK` | Intermedia sin agachar 50 km/h, agachado 71; avanzada agachado 93; experta 106. Experta recta con W 30 km/h a los 1,9 s, 45 a los 3,6 s |
| Giro Normal (A) | `ALAT_N` 6,5, `OM_MAX` 1,8 | 11 km/h: 1,2 rad/s (radio 5 m) · 36: 0,6 (17 m) · 80: 0,39 (43 m) · 108: 0,32 y pierde 50 km/h en 3 s |
| Doblar frena | `TD_*` | A a 54 km/h: termina a 46; a 79: 52; solo ←: 39 y 49 |
| Frenar S | `SKID_B` 6, `SKID_FAST` 0,5 | 50 km/h: para en 3 s · 79: queda a 17 · 101: 27 (cuesta frenar rápido) |
| Cuña | `WEDGE_B` 1,3 + `WEDGE_BV` 0,13·v | 79 → 36 km/h en 3 s; a 11 km/h en 0,25 casi no frena (la gravedad gana) |
| Experta paralelo sin cuerpo | `ALAT_NB` 3,8 | 11 km/h radio 7 m · 36: 27 m · 79: 45 m (S grandes). Con cuerpo (Q/E): 36 km/h radio 12 m, y menos freno y menos inestabilidad (`unb` 0,33 vs 1) |
| Caídas | `FALL_V0/1`, `TOUCH` | 0 caídas en 160 simulaciones con teclas al azar (Experta 2-50 km/h) y 0 en Normal. Recto sin teclas a 56-75 km/h: sin caída ni aviso |
| Fuera de pista | `OFF_TURN` 0,45, `OFF_BODY_MIN` 0,4 → 0,6 | Polvo: Normal A 0,28 rad/s; Experta paralelo sin cuerpo 0,07 (antes) → ~0,10; con cuerpo 0,39; cuña y un solo esquí ~0,05 |
| Esquís (largo 140-190, 4 tipos) | `STY()`, `LEN_*` | Tope agachado 75-87 km/h, giro a 36 km/h 0,50-0,82 rad/s, sin valores fuera de rango |
| Saltos y aterrizajes | `hard` nImp>11,5, `bad` err>0,8 | Salto limpio, 180, 360 y mortal aterrizan bien; lateral (←/→) aterriza si queda a menos de ~40° de la vuelta entera, igual que el mortal |

No se puede probar sin sentirlo: la sensación de velocidad en pantalla, el tacto de los tobillos y la respuesta en control físico.

## 2026-12-11: frenado sin S, saltos grandes, cámara lenta en el aire
- Frenar sin S: A+D a la vez = cuña (Normal); mantener A o D a fondo frena (`SLIDE_B` 3,4 m/s²); S + A/D = derrape de lado (`HOCK_B`). A 79 km/h en 3 s: nada 55 · cuña 36 · A a fondo 38 · S 17.
- Saltos de la Línea Candonga: labios de 2,2 a 6,3 m (antes 1 a 2,8), rampa +4°; fuera de pista 2,6-5,2 m.
- En el aire el tiempo corre a `AIR_SLOW` 0,4 (el velocímetro marca ~40 %); al aterrizar limpio vuelve la velocidad del despegue + hasta 16 % (`LAND_BOOST`) con golpe de FOV. Probado: 40→44, 47→53 km/h.
- A ≥ 80 km/h: FOV +7, líneas de velocidad más fuertes y percepción +14 km/h.

## 2026-12-11 (2): saltos grandes y mortales
- Línea Candonga: labios 5–12 m (`SZ` [5,7,9,11,12,9,7], caben 3-4), ángulo min(37°, 24+1,5h), aterrizaje cóncavo (`k.cv`, más empinado justo tras la mesa), bajada 6h. Fuera de pista 4–7,6 m.
- Subir la rampa de un salto frena un 70 % menos (`alongG`). A 18 m/s en el salto de 9 m: ~4 m de altura, ~3 s de aire en pantalla.
- `AIR_SLOW` 0,55. Giros, mortales y laterales usan tiempo real (antes la cámara lenta los frenaba a 40 %). Al soltar la tecla terminan solos en la vuelta entera (media vuelta en giro) más cercana si faltan <45 %. Probado: 1 y 2 mortales aterrizan limpios.
- El cuerpo se inclina hacia dentro de la curva (`p.bnk`, `om·v/g`, máx ~24°).

## 2026-12-11 (3): el carving limpio no frena
- `SLIDE_B` (frenada al girar a fondo) ahora se multiplica por cuánto derrapas: Normal = parte del giro hecha con ←/→, Experta = 1 − cuerpo (Q/E), o `p.unst` (resbalar por pasarte de velocidad); mínimo `SLIDE_MIN` 0,08. Cuña (A+D) y S no cambian.
- Tras 3 s de giro (km/h final): Normal A 54→44 (antes 32), 79→51 (38), 108→56 (43); A+← (derrape) 54→36, 90→45; solo ← 54→39. Experta paralelo con cuerpo 54→44 (32), 101→51 (40); sin cuerpo (derrape) 54→35, igual que antes. Cuña 79→36 y S 79→17 sin cambios.
## 2026-12-11 (3): saltos menos flotantes
- `AIR_SLOW` 0,55 solo al subir y en la cima; al caer el tiempo sube hacia `AIR_FALL` 0,92 y la gravedad bajando es `GDOWN` 1,3x. Aire real a 18 m/s, vy 6: 1,8 s → 1,23 s; altura 2,33 → 2,07 m. Giros y mortales siguen aterrizando limpios.

## 2026-12-11: caídas reales y vuelta al último punto seguro
- Borde enganchado (`PH.EDGE_*`, `LVS[].fl` = 0,6 / 1 / 1,25 / 1,6 por nivel): giro brusco a >50 km/h sin canteo, cambio de lado de golpe, hielo y derrape a fondo a alta velocidad suman riesgo `p.edgeR`; sostenido ~0,35 s tira (`fallWhy 'edge'`, voltereta/cartwheel según velocidad).
- Simulación (pendiente .3, 8 s): Normal A a fondo 100 km/h cae a 0,8 s (Normal), 0,7 (Rápido), 0,5 (Extremo), no cae en Tranquilo; 70 km/h solo Rápido/Extremo; A+S a 90 y zigzag a 90 caen en Rápido/Extremo; ← flechas, recto y pulsos sueltos a 70 no caen.
- Vuelta: se guarda un punto cada 0,5 s (`DOM.sring`); al caer se fija `DOM.safePt` (último punto en pista ≥2 s antes); T vuelve ahí (4 m/s, cronómetro sigue) durante 30 s; si no, T hace lo de antes (pista más cercana). Levantarse con W/A/D/↑ dura 2,1 s en vez de 2,8.

## 2026-12-11: giros y mortales 100 % manuales, rampa que frena de verdad
- Quitado el imán (`mag`) que completaba el giro hasta 162°: al soltar la tecla el giro/mortal/lateral solo se frena (28-34 rad/s²) y se queda donde esté. Aterrizar con más de ~46° de error en giro, o ~40° en mortal/lateral (`err` > 0,8), es MAL ATERRIZAJE y caída; PERFECTO exige error <0,22 rad (antes casi siempre).
- Rampa: ya no se rebaja la gravedad de la subida (`alongG` = `along`, antes ×0,3) ni se aplica el arrastre bajo de snowpark sobre los labios (`PARK_DRAG` solo dentro del parque). La subida frena g·senθ.
- Banco `tools/fisica/t7.js` (copiar a .cjs; ver memoria): Línea Candonga, salto 2 (9 m), entrando a 65 km/h a 14 m del labio: despega a 33-39 km/h (antes 38-43); a 90 km/h despega a 58 (antes 61). Aire 1,7-2 s.
- Mortal con ↑ en el salto 2: soltar a 0,3 s (226° de giro) cae; 0,5 s (~1 vuelta) limpio; 0,6-1,0 s (media vuelta de más) cae; 1,1-1,6 s (~2 vueltas) limpio. Giro lateral/D: 0,2 s (180°) y 0,4 s (360°) bien; 0,8 s (~640°, a 40° de la vuelta entera) cae.

## 2026-12-12: frenar solo girando, rampas del Snowpark, aviso de mortal
- La tecla no frena: S sola y la cuña (A+D) sin girar ya no frenan (`SKID_TURN` 0,3 y `WEDGE_STRAIGHT` 0: solo cuentan si `|giro|` > 0,2-0,7). El freno viene de girar: `SLIDE_MIN` 0,75 (el carving también frena) y `SLIDE_B` 3,4, que baja un `SLIDE_FAST` 80 % entre 43 y 100 km/h (a mucha velocidad girar frena menos).
- En recta pierdes menos: `STRAIGHT_DRAG` 0,72 sobre el arrastre del aire sin girar.
- Banco `/tmp/bench/t8` (3 s, intermedia 0,25), km/h final: recto 29→42, 54→54, 76→61, 90→66 (antes 39/48/-/57). A 29→28, 54→31, 76→37 (antes 35/44); A+← 54→27; S sola 54→54 (antes 4); A+D 54→54 (antes 30); A+S 54→19. En llano (0,02) recto 90→49 (antes 42).
- Snowpark: las subidas frenan `PARK_UP` 0,5 (solo dentro del parque). Saltos de la Línea Candonga: rampa ang min(37, 24+1,5h), mesa 3+1,4h y caída `4h` (antes 5+2,2h y 6h): ahora caben 4 saltos en vez de 3 y el montículo mide ~la mitad. Entrando a 43 km/h despegas a 20-32 km/h (antes 21-29); a 58 km/h aire 2,0-2,3 s; a 72 km/h con saltos chicos pasas de largo y caes.
- Mortales (salto 2, 65 km/h): ↑0,5 s y 1,1 s limpios, 0,6-0,9 s caen (media vuelta de más), igual que antes.
- Aviso: sobre la rampa, si la velocidad estimada en el labio (`v² − g·PARK_UP·altura que falta`) es menor a `FLIP_V` 9 m/s (32 km/h) sale «Vas muy lento para un mortal: X km/h · necesitas Y km/h aquí (32 en el labio)».

## 2026-12-12: terreno del Snow Park (base pareja con saltos encima)
- Causa: la pista Snow Park seguía el relieve natural (perfil con meseta, loma y bajada brusca, 9-31 % de pendiente) y al lado el suavizado de la plataforma/andarivel dejaba hoyos y escalones.
- Ahora (`buildDomain`, tras `DOM.runs`): `ys` de la pista es una recta entre la altura de salida y la de llegada (~21 % = ~12°, uniforme), ancho fijo 14 m (`run.park`). `carve(..., pk)` talla la base plana de lado a lado (sin peralte ni bordes) con talud de 30 m; se vuelve a tallar después de plataformas/suavizado de andariveles y el talud se alisa 8 pasadas (3×3) para quitar escalones.
- Saltos: tolerancia de rectitud 0,93 (antes 0,96): ahora caben 4 saltos (5, 7, 9 y 11 m) en vez de 3; subida, mesa y bajada cortas (sin cambios) entre pista lisa. t7 (v 43-72 km/h, saltos 0, 2, 3): despegue 23-52 km/h, aire 1,3-3,1 s, mortales como antes.

## 2026-12-12: girar frena más a poca velocidad
- Antes el freno del giro valía 0 bajo ~18 km/h y la gravedad ganaba: A a 22 km/h terminaba a 27 km/h (intermedia 0,25, 3 s). Ahora `smr(1.2,4,v)` en vez de `smr(5,11,v)` y `SLIDE_LOW` 0,8 (hasta x1,8 bajo 18 km/h, normal sobre 43 km/h).
- A: 15→26 antes, 15→9 ahora; 30→28 antes, 30→9; 54→31 antes, 54→25; 76→37 igual. Alta velocidad, recto, S sola y A+D sin girar sin cambio.

## 2026-12-12 (2): el freno de girar depende del ángulo, no de la velocidad
- `angF`: ángulo entre los esquís y la línea de máxima pendiente (0° cuesta abajo, 90° cruzado, 180° cuesta arriba). Frena `SLIDE_B` 4,5 × angF; angF sube suave de 0 (≤12°) a 1 (90°) y hasta 1,8 mirando hacia arriba (150°). Sin multiplicadores por velocidad (`SLIDE_LOW`/`SLIDE_FAST` fuera). En llano (sin línea de caída) frena la mitad si giras a fondo.
- Banco `/tmp/bench/t10` (rumbo fijo 1 s, pendiente 0,27), km/h finales; sin freno sería ~+5: 30 km/h: 0° 33 · 30° 31 · 45° 28 · 60° 23 · 90° 18 · 120° 12 · 150° 6. 90 km/h: 0° 77 · 45° 72 · 90° 64 · 150° 53. A mayor velocidad el mismo ángulo frena igual de fuerte en m/s², pero cuesta más llegar a él porque el giro es más abierto.

## 2026-12-12: más aceleración en plano, esquís paralelos al impulsarte, más velocidad, poses con WASD + flechas
- Bastones: `POLE_A` 5,5 (antes 4), `POLE_V` 9 (32 km/h; en plano no pasas de ahí), `POLE_ALONG` 0,11. La animación de patinar ya no abre los esquís en V: van paralelos (la cuña solo existe con E/C/A+D y frena girando).
- `PH.SPD` 1,17: la gravedad de bajada se multiplica por SPD² (velocidad punta ×1,17, aceleración ×1,37). Arrastre sin cambios. Experta sigue siendo ~6 % más rápida encima.
- Banco `tools/fisica/t11.js` (km/h a los 2/5/10/20 s, W agachado, desde parado): antes plano 19/29/32/32 → ahora 22/28/29/29 (techo 29, se llega más rápido); plano 0,05: 22/33/36 → 25/32/35; pendiente 0,1 intermedia: 7/16/29/41 → 28/38/47/54; 0,25: 18/41/64/75 → 25/55/80/89; 0,4 avanzada: 28/63/95/108 → 39/84/118/128.
- Poses: en el aire, si tienes pulsada una tecla WASD y una flecha, las flechas dejan de dar mortal/lateral y dan una pose (A/D siguen girando): ← X-Skis · → Spread · ↑ Daffy · ↓ Tuck · ↑← Kosak · ↑→ Águila · ↓← Tips up · ↓→ Tijera. Las flechas solas siguen igual. Probado en salto 2 (65 km/h): ↑ sola 205° de mortal; W+↑ 0° y pose daffy; A+↑ gira con A y pose; D+↓→ tijera.

## 2026-12-12: salir de errores fácil en plano y en subida
- `POLE_A` 7 (antes 5,5) con empuje que se mantiene casi completo hasta cerca del techo (`1-(v/POLE_V)²`), `POLE_V` 10 (36 km/h), `POLE_ALONG` 0,14, y `POLE_UP` 2: ayuda extra al subir (m/s² por 1,0 de pendiente, tope 0,3), solo fuera de rampas de salto y del Snow Park. `UP_K` y los saltos no cambian.
- Banco `tools/fisica/t12.js` (W desde parado, km/h a 1/2/3/5/10 s). Plano (0): antes 14,7/21,9/25,5/28,2/29 → ahora 21,7/30,8/33,3/34,1/34,1 (+7 km/h en el 1.er s, ~+9 a los 2 s). Plano 0,05 de bajada: 16,7/25/29,1/32,1 → 23,7/33/35,4/36. Subida 0,06: 13,8/20,6/24/26,6 → 21/29,9/32,5/33,3. Subida 0,15: 12,5/18,6/21,8/24,1 → 20/28,7/31,3/32,1. Subida 0,3: 10,3/15,4/18/20 → 18,4/26,6/29,2/30.

## 2026-12-13: girar con W bajo 30 km/h no frena
- `PH.WGO_V` 8,33 m/s (30 km/h). Con W (o ↑) presionado y bajo 30 km/h, `slideB` y el arrastre de giro (`TD_*`) valen 0; entre 28 y 30 km/h vuelven a subir (smr). Sin W no cambia nada. Banco `tools/fisica/t13.js` (1,5 s, km/h finales).
- Pendiente 0,05, 10 km/h inicial: W+A antes 21,4 → ahora 29,1 (W solo 32,2). 20 km/h: 25,8 → 29,1. Pendiente 0,2, 10 km/h: 3,3 → 24,2 (W solo 24,5). 28 km/h: 28,8 → 29,3. Sobre 35 km/h sin cambio (36,2 y 49,5 iguales). A sola sin W sin cambio (2,2 / 3,9 / 3).

## 2026-12-13 (hilo saltos/giro/poses)
- Rampa de salto: el freno por ángulo (`slideB`, b290aa6) veía los esquís "mirando cuesta arriba" (~175°) y frenaba 3,6 m/s² en toda la subida; ahora `PH.RAMP_SLIDE` 0. Entrando a 36 km/h (14 m antes del labio) despegas a 21-22 km/h (antes no llegabas); 50 → 34; 65 → 45 (antes 19-21). A 79 km/h pasas de largo y caes (aire 3 s).
- Experta en la rampa y el aire: sin desvío de los esquís y con gracia (`p.ramp > 0.05`); Normal y Experta despegan y giran igual (banco t14).
- Giro paralelo (Experta): esquís al mismo lado con ≤0,2 rad de diferencia dan canteo mínimo `PAR_BODY` 0,55 sin Q/E y tobillos a `ANK_PAR` 1,8 rad/s. A 50 km/h con D+→ el giro pasa de 0,88 a 1,62 rad en 3 s; con E 1,97→2,11.
- Aire: con WASD + flecha, W/S dan mortal y A/D giro; las flechas eligen la pose (→ spread, ← cross, ↑ daffy, ↓ tuck, diagonales).

- 2026-12-13: en el aire W/S = mortal (adelante/atrás) con o sin flechas, A/D = giro; flechas con WASD = poses; flechas solas siguen igual. Agarres: Q (nose), Mayús+W/S/Q; antes W/S solo eran mortal si pulsabas también una flecha, por eso «no salía» el backflip.

**Freno S (2026-12-18):** STOP_B 6→3,5 y rampa STOP_RAMP 1,2 s (antes 0,5); en carrera 6,5→4. Pista intermedia 0,10: de 72 a 18 km/h pasa de 2,5 s a 4,3 s; con pendiente 0,25 sigue deslizando (como debe).

**Aire y postura (2026-12-18, plan del PDF paso 10):** SPD 1,17→1,05, DRAG_TUCK 0,0008→0,0005, DRAG_UP 0,0014→0,0011 (intermedia agachado: tope 89→99 km/h, pero a los 4 s va a 39 en vez de 47), AIR_SLOW 0,55→0,85, GDOWN 1,3→1,15 (banco de saltos t5: mismas 3 caídas antes y después). Cadera: flex 0,16, tuck 0,22, vel 0,08, aL 0,14; inclinación 0,9·atan tope ±1,0; pie interior +6 cm.

## Puerta de física (2026-12-20)
`npm run fisica` (con `npm run serve` abierto) mide 8 escenarios fijos y 20 corridas de teclas al azar y los compara con `docs/fisica-baseline.json` (±15-25 %). Falla si algo se mueve. Si cambias la física a propósito: `node tools/fisica/puerta.cjs --guardar` y explícalo en el commit. Regla: ningún hilo sube un cambio de física sin pasar esta puerta.
