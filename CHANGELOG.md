# Cambios

Resumen de lo que dice el `README.md` del proyecto original (antes de pasar a este repositorio). No hay fechas: el README original no las traía.

Notas:

- Las versiones **v46** y **v50 a v54** no tienen entrada propia en ese README (los parches v49 a v52 se mencionan dentro de v44, y v53 y v54 dentro de v45).
- Los números de los archivos de parche (`patch_v*.js`) **no coinciden** con los números de versión del README. Los parches no se incluyen en este repositorio.

## Fase 3.1: animación procedural del esquiador (dominio)

- `makeSkierAnim` (`index.html`): todas las entradas pasan por muelles críticamente amortiguados (`damp`, solución exacta, estable con cualquier dt) en vez de lerp por frame: tuck, aire, agarre, cuña, esfuerzo, inclinación, desvío, velocidad y los pesos de fase (reposo, salida, meta, perder el equilibrio, suelo, levantarse).
- Inclinación por física: ángulo = atan(v·ω / g) x 0,65, tope 40°, más el cuerpo (Q/E) en Experta. Se reparte en cadera hacia dentro del giro (rodar la pelvis y desplazarla), torso contrarrotado hacia fuera, cabeza nivelada, canteo en los tobillos y rodillas hacia el interior; la pierna exterior queda más extendida y la interior más flexionada.
- Rodillas y cadera más bajas con la velocidad y el tuck (cadera atrás); la pelvis cuelga de un muelle subamortiguado excitado por la aceleración vertical (`p.vy`): absorbe baches y aterrizajes.
- Cuña: rodillas hacia dentro, pies algo más separados y botas con canto interno, siguiendo `p.wedge` (Normal y Experta).
- Desvío de esquís (`p.dL`, `p.dR`, Experta): las rodillas y los tobillos siguen la deriva de cada esquí y, según el esfuerzo de corregir, la cadera baja y los brazos se abren un poco.
- Subida (`p.effort`): torso adelante, cadera baja, patinaje y bastones más marcados y más lentos.
- Largo de pierna: la pelvis baja lo justo para que ninguna pierna pase del 96,5 % de su largo (`LEG_CAP`) y el IK recorta el objetivo como última red. Medido en pruebas: máximo 0,865 del largo.
- `domAnim` recibe además `om`, `body`, `dL`, `dR`, `wedgeK`, `vy` y `real`. Para pruebas: `window.__skiAnim.dbg` (`reach`, `drop`) y `window.__skiAnim.springs`. No cambian teclas ni física.

## Fase 2: HUD (dominio)

- Indicador de esquís (`#skiInd`, `drawSkiInd`): canvas 84x84 a la derecha del velocímetro, vista desde arriba con separación, ángulo real de cada esquí, cuña y color ámbar/rojo cuando puntas o colas se acercan al toque (Experta). En Normal muestra cuña y ángulo de giro.
- Cartel de pista del HUD: ahora muestra todas las pistas (también secundarias y caminos; sin nombre = "Sin nombre", caminos = "Camino") con color de dificultad e histéresis de 0,5 s (`navRunHyst`). No cambia la señalización 3D ni `navPlan`.

## Fase 1: física y controles (dominio)

- Constantes de física del dominio agrupadas en el objeto `PH` (`index.html`, junto a `xpStep`); ganchos de prueba en `PH.dbg` (null = juego normal).
- Avance: en plano no avanzas solo; en pendiente bajas por gravedad (fricción estática: bajo ~2,5° parado = parado); se quitó el freno artificial sin W. W/↑ = agacharse (menos arrastre, algo más de gravedad). Bastones x2 en plano y subida; en subida el valor `p.effort` (0..1) cierra el campo de visión de la cámara y marca más el patinaje.
- Fuera de pista: misma aceleración y misma velocidad punta que en pista; solo cuesta más girar (x0,45), la cuña no aporta giro, y en Experta además hace falta cuerpo. Los caminos de conexión no cuentan como fuera de pista (`nr.conn`).
- Cuña: ahora con `E` (o `C`) en Normal; frena más al girar. Subir al andarivel pasa de `E` a `G`. Capa táctil: CUÑA usa `C`. Al bajar del andarivel sales con un pequeño impulso.
- Experta: `Q`/`E` inclinan el cuerpo; sin cuerpo bajo 45 km/h giras x0,6 y desde 45 km/h aumenta la inestabilidad. A más de 45 km/h los esquís se desvían solos (ruido de baja frecuencia en ángulo y separación). Se quitó la caída por "girar fuerte": ahora solo se cae si las puntas se juntan o los esquís se cruzan (distancia entre puntas y entre colas según el largo de esquís). `C` = cuña asistida.
- Normal: la cuña visual estaba invertida (colas juntas); ahora las puntas van hacia dentro. En Normal no se añadió desvío de esquís.

### Medidas de velocidad (km/h, Normal, pista, `window.__ski` con `PH.dbg`, 60 pasos/s)

| Caso | Antes (2 s / 5 s) | Después (2 s / 5 s) |
|---|---|---|
| Plano, sin W | 0 / 0 | 0 / 0 |
| Plano, W | 10,6 / 17,7 | 18,0 / 24,5 |
| 10°, sin W | 0,2 / 0,2 | 10,4 / 18,9 |
| 10°, W | 12,4 / 24,5 | 12,3 / 24,5 |
| 20°, sin W | 0,4 / 0,4 | 19,8 / 30,3 |
| 20°, W | 24,0 / 40,9 | 23,8 / 40,9 |
| Plano, W, polvo / costra (antes) | 3,7 / 4,5 y 9,2 / 15,4 | 18,0 / 24,5 (igual que pista) |

## v31–v42 (mundo abierto)

- Pantalla de carga con barra y consejos; el teclado se bloquea hasta terminar.
- Pistas con colores reales (verde, azul, roja, negra, freeride, camino), pendiente realista por color, trazado suavizado, vallas en los caminos y pórticos de entrada.
- Solo las pistas del recorrido principal llevan nieve pisada y señales; las demás conservan su forma pero son nieve fuera de pista.
- Esquí: W o ↑ para avanzar; fuera de pista se acelera mucho más; la cámara abre el campo de visión, tiembla y muestra líneas de velocidad; rastros finos en pista y anchos fuera de pista.
- Nieve: modo realista con los mismos tonos que el estilizado, más lisa arriba y más removida junto a andariveles y pistas principales.
- Andariveles: cabinas redondeadas con los esquís guardados afuera; arrastres con minijuego de equilibrio (A/D); estaciones y garaje de sillas más redondeados.
- Mapa: ruta recortada al tramo que recorres, botón "Otra ruta", checkpoint al subir a un andarivel y teletransporte a su base.
- Datos reales: Vals empieza en la llegada de Tres Puntas; Lazo sale directo de Andes Express.

## v43

- Vallas de listones con puntal junto a los arrastres, caseta de troncos y valla en la cima de Andes Express, carteles "LENTO · SLOW" antes de cada base y ondulaciones suaves en Vals.

## v44 (aspecto según fotos reales)

- Cielo azul profundo con nubes finas, luz de cielo azul que rellena sombras, sol cálido y bruma azul lejana.
- Nieve con sastrugi y ondas de viento, pistas con surcos y brillo suave; roca rojiza con estratos; montañas lejanas menos rosadas.
- Saltos con la sombra de la nieve de alrededor; 320 esquiadores lejanos decorativos (sin colisión).

## v45 (modelos de Tripo)

- Esquiador nuevo para el traje Clásico (`skier_new`, mismo esqueleto de 16 huesos); los otros trajes siguen con el modelo antiguo.
- 8 estaciones (`st_*`) y vehículos simplificados (`car_*`), usados en el modo dominio; los vehículos también en carrera.
- Los archivos van aparte como `.wasm` (son GLB) y se piden con `fetch`; si no cargan, el juego usa las formas de siempre.

## v47 (taller, largo de esquís y modo Experta)

- Casa "Taller de esquís" junto a la base del Andes Express (tecla F): cambia de esquiador, largo (140 a 190 cm) y diseño de los esquís; se guarda en el navegador. El largo cambia el giro, la velocidad punta y la flotación en polvo.
- La dificultad "Realista" pasó a llamarse **Experta** y ahora también funciona en el modo dominio.
- Plataformas de nieve más grandes bajo las estaciones nuevas.

## v48 (velocidad realista)

- Medido por pista: antes una verde llegaba a 65 km/h y una negra a 105. Ahora el roce depende del color: verde ~25 km/h de media, azul ~29, negra ~35 a 40, con puntas de 45 a más de 60.

## v49 (sombras de contacto)

- Mancha suave azulada en la nieve bajo cada estación, el taller y cada torre, solo en el modo dominio.

## Mejoras de diseño

- Sensación de juego: temblor de cámara por impacto, pausa breve en golpes fuertes, compresión del esquiador al aterrizar, margen de salto y chispas en trucos.
- Interfaz: consejos de primeros minutos, sonidos de interfaz y lo secundario atenuado a alta velocidad.
- Estilo y accesibilidad: transiciones suaves, foco visible con el teclado, botón "Movimiento" que reduce temblor y líneas de velocidad (y respeta `prefers-reduced-motion`) y viñeta que crece con la velocidad.

## Tandas 1–4 (pulido del modo dominio)

- **Tandas 1 y 2 (menú, pausa, sonido, calidad, ayudas):** menú y pausa con los controles de la dificultad activa; pausa con bloques Controles, Dificultad, Gráficos (estilo y calidad automática, alta, media, baja), Sonido y Personaje; calidad automática; avisos en la guía; "Volver a la base".
- **Tanda 3 (motivo para jugar):** guardado de partida con validación al cargar; pasaporte de pistas completadas; récords (puntos de trucos, salto más largo, velocidad máxima); ayudas contra atascos (mantener R, avisos).
- **Tanda 4 (peso y celular):** capa táctil con botones grandes y multitáctil; media queries para pantallas pequeñas; descarga de los `.wasm` en paralelo desde el inicio.

## Experta

- Dificultad de control independiente por esquí (A/D esquí izquierdo, ←/→ esquí derecho; dos puntas al mismo lado = giro; cuña y tijera combinando teclas) con el cuerpo inclinado para giros rápidos. Detallada en v47 y en los controles del menú.
