# Plan: nieve con volumen y hoyos reales

Estado: **propuesto, sin programar**. Técnica probada en una copia aparte (estilizado e hiperrealista).

## Qué se verá
| | Hoy | Después |
|---|---|---|
| Nieve fuera de pista | a la altura de la pista, azulada | ~42 cm más alta que la pista, blanca |
| Huella en polvo | sombra dibujada | zanja real de ~29 cm, con paredes |
| Esquís en polvo | apoyados encima | en el fondo de la zanja, punta a la vista |
| Huella en pista | banda azul | surco real de 4-7 cm, sin tinte azul |
| Huellas por defecto | dibujadas | el mismo hoyo que deja el jugador |

## Técnica
Malla densa (celdas de 5 cm junto a los esquís) que sigue al esquiador y se deforma de verdad con el mapa de huellas `SNOWC`. Dentro de ese círculo sustituye al terreno normal, cuyas celdas de 8 m no pueden tener hoyos.

Una sola función `V(x,z)` (altura de nieve virgen) para física, huella, objetos y dibujo. V = 0 en pistas, enlaces, saltos, snowpark, andenes, pasillo de las perchas y alrededor de edificios; también en roca.

## Fases (todo en `index.html`)
1. **`V` y borde de pista** (6330-6403, 7340, 7490): distancia propia a las pistas principales, no a la más cercana. Comprobar V = 0 en toda la cinta y que "pisada/polvo" cambie donde cambia la altura.
2. **Malla, saltos y estilo hiperrealista** (6441, 6475, 6791): los saltos usan el material que se descarta y desaparecerían; el clon hiperrealista pierde `defines`. Comprobar los saltos en ambos estilos.
3. **Esquí hundido y hoyo** (7026, 7351, 7552, 7615, 4071, 4086, 7640): la huella se marca de cola a punta de cada esquí, también parado; hoyo del cuerpo al caer y de los esquís al aterrizar; partículas y cámara sobre la nieve nueva. Comprobar parado, recto, girando, derrapando, cayendo y aterrizando.
4. **Nieve blanca y terreno lejano más alto** (1449-1470, 6350-6401): quitar el filtro azul, suavizar el relieve de textura y elevar también el terreno lejano. Comprobar 100 m de bajada sin círculo visible ni nieve que "crece".
5. **Objetos**: rocas, sombras de torres, caseta, tienda y NPC a la altura nueva. Balizas, vallas y postes quedan hundidos, como en la realidad.
6. **Rendimiento, calidades y respaldo** (1216, 5708): bloques fuera de cámara sin dibujar; círculo de ~14 m en calidad media/baja y móvil; sin WebGL2, nieve como hoy.
7. **Carrera de una pista** (`#vn=…`; 1549-1600, 2065, 5481): la misma malla con su relieve.

## Rendimiento (Intel UHD integrada, 800×600)
- Hoy: ~23 ms por imagen. Prototipo: ~28,5 ms.
- Meta: 26 ms o menos. Fuera de cámara sobra cerca de la mitad de los triángulos.

## Riesgos
- Pistas que se cruzan: un muro de nieve en mitad de una pista (fase 1).
- Enlaces estrechos frente a la rejilla de 8 m: pueden pedir un mapa de bordes más fino.
- Solo se recuerdan las últimas ~1,2 km de huella propia.
- No cambian controles, velocidad ni polígonos del esquiador.
