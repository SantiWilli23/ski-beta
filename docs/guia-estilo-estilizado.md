# Guía de estilo del modo estilizado

Una sola fuente de verdad: el objeto `ESTI` de `index.html` (junto a la luz hemisférica). Todo lo que se dibuja en estilizado toma de ahí sus colores, su contorno y su regla de luz. **El hiperrealista no la usa** y se ve igual que antes.

Sale de la investigación de juegos de esquí estilizados (Lonely Mountains, Grand Mountain Adventure, Alto's Odyssey, Hyperyuki).

## Regla de luz
Sol cálido (crema), sombra azul. Nunca gris. La nieve va del blanco hacia el crema al sol y al azul (`sombra`) en sombra; las hondonadas se van al lila (`hondo`).

## Paleta (14 colores, `ESTI.pal`)
| Rol | Color | Uso |
|---|---|---|
| luz | `#fff6e4` | nieve al sol, nubes, bloque iluminado de montañas |
| medio | `#eee4d8` | nieve en tono medio |
| sombra | `#9db4e3` | sombra de nieve y montañas |
| hondo | `#b9b0e2` | hondonadas, lejanía |
| huella | `#7f98d1` | huellas y marcas en la nieve |
| roca | `#5c4f5e` | rocas oscuras y cálidas para enmarcar |
| tinta | `#1a1830` | contorno |
| naranja | `#ff6a2b` | acento principal (chaqueta, postes) |
| azul | `#2b5fe0` | pantalón, casco |
| amarillo | `#ffc93a` | detalles, confeti |
| verde | `#2fb36b` | banderas, vallas |
| rojo | `#e5393b` | pistas rojas, carteles |
| rosa | `#ff7fa6` | confeti |
| cielo | `#7fb6f5` | cielo |

Los trajes del ropero siguen eligiendo sus propios colores; el confeti y los efectos usan esta paleta.

## Contorno
Un solo color (`ESTI.ol`, la tinta) en esquiador, cuerpo nuevo, Tomás, yeti y variantes. Grosor: `olRad` = 3 % del radio de la malla (esquiador de siempre), `olNew` = 0,011 (cuerpo nuevo), Tomás 0,0055, variantes 0,006. El contorno es la malla invertida por detrás: no se agregan llamadas de dibujo.

## Sombreado de 3 tonos
Rampa toon `ESTI.ramp` con filtro NEAREST: sombra (112), medio (190), luz (255), bandas en N·L = 0 y 0,5. La usan el esquiador, las sillas, las torres y todo lo que usa `TOON_RAMP`. El relieve de tela (normal map) del cuerpo nuevo baja a 0,2 para que se lean bloques de color limpios.

## Esquiador (~5 cabezas)
El cuerpo de reposo mide 1,44 m de la bota al casco y la cabeza (mentón a tope del casco) 0,43 m: eran ~3,4 cabezas. `ESTI.headK` = 0,66 escala el hueso `Head` y deja ~5 cabezas (1,44 / 0,29). Para cambiarlo: cabezas ≈ 3,4 × 0,989 / headK.

## Nieve
`SNOWG` en el shader de nieve: al sol `snowLit` (crema), tope `snowTop`, sombra `snowShade` (azul). La nieve del hiperrealista copia el material estilizado; `SNOWG0` guarda el color de antes y lo recupera allí, así no cambia.

## Para agregar algo nuevo al estilizado
1. Colores solo de `ESTI.pal`.
2. Material toon con `TOON_RAMP`.
3. Contorno con `ESTI.ol` si es un personaje.
4. No sumar llamadas de dibujo (banco: `tools/rendimiento/`).
