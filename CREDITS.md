# Créditos y licencias

Este repositorio es **público por decisión del titular**. Varios puntos de abajo todavía deben aclararse; están marcados como **pendiente**. Hasta entonces, nada de lo marcado como pendiente debe darse por libre de restricciones.

## Tabla de atribuciones

| Elemento | Origen / autor | Licencia | Estado |
|---|---|---|---|
| Código propio (`index.html`, `scripts/`, `tools/`, `blender/`) | SantiWilli23 | MIT (ver `LICENSE`) | Confirmado |
| Three.js r128 y sus ejemplos (cargadores, efectos) | Three.js authors | MIT | Se carga por CDN (cdnjs y jsdelivr); **no se redistribuye** aquí |
| meshoptimizer 1.3.0 (simplificador, para aligerar el esquiador al cargar) | Arseny Kapoulkine | MIT | Se carga por CDN (jsdelivr); **no se redistribuye** aquí |
| Tipografías Barlow y Barlow Condensed | The Barlow Project Authors (Google Fonts) | SIL OFL 1.1 | Se cargan desde Google Fonts por CDN; no se redistribuyen |
| Trazado de pistas y andariveles | © OpenStreetMap contributors | ODbL 1.0 | Estos datos **siguen bajo ODbL, no MIT**. Atribución visible en el menú del juego. Pendiente: confirmar con el titular si se agrega aviso de base de datos derivada |
| Relieve del terreno (`window.VN_REAL.dem`) | El README y el código dicen SRTM de 32 m (31,9 m por píxel); otra fuente interna indica AWS Terrain Tiles (terrarium, z12) | Según la fuente | **Pendiente de verificar:** fuente exacta y texto de atribución |
| Modelos propios hechos en Blender (`blender/`, parte de `models/old/`) | SantiWilli23 | **Pendiente: el titular debe confirmar.** Por defecto, los mismos términos que el código solo si el titular lo confirma | Pendiente |
| `q_pine`, `q_birch`, `q_dead`, `q_bush`, `q_rock` | El juego los atribuye a Quaternius | CC0 (según el juego) | **Pendiente de verificar:** pack exacto sin identificar |
| 8 estaciones `st_*` y 4 vehículos `car_*` | Generados con Tripo | Términos según el plan de la cuenta de Tripo | **Pendiente: no verificado** |
| Cabeza de Tomás (`models/tomas_v5*.wasm`, armada con `tools/cabeza/`) | Malla base, formas y pesos de la boca de [MakeHuman](https://github.com/makehumancommunity/makehuman); casco, forro, cuello y ojos de la cabeza anterior del proyecto | CC0 (datos de MakeHuman, `LICENSE.ASSETS.md`); no se usa su código AGPL | Confirmado |
| Cara del esquiador (antes `skier_new`, archivo ya borrado) | Ver sección de riesgo abajo | Posible CC BY-NC 4.0 y/o CC BY 3.0 | **RIESGO, pendiente de verificar** |
| Ilustraciones de las estaciones (`img/estacion/`) | Generadas con IA: `hero.jpg` con Z-Image-Turbo (Hugging Face); el resto con ChatGPT, cuenta del titular | Z-Image-Turbo: Apache 2.0 (modelo); ChatGPT: según las condiciones de OpenAI | Generadas, no son fotos |
| Fotos de referencia | Terceros | n/d | No incluidas en el repositorio |

## Activos NO cubiertos por la licencia del código

La licencia MIT de `LICENSE` cubre solo el código propio. No cubre:

1. **Datos de OpenStreetMap** (ODbL 1.0).
2. **Modelos de Quaternius** (CC0 según el juego; pack por identificar).
3. **Modelos generados con Tripo** (términos de la cuenta; sin verificar).
4. **Cara del esquiador.** Según las notas del propio proyecto, la cara de `skier_new` proviene de:
   - un avatar `half-body.glb` de **Ready Player Me** (repositorio `readyplayerme/visage`: el código del repositorio es MIT, pero la licencia propia del avatar **no está confirmada**; los avatares de Ready Player Me suelen ser **CC BY-NC 4.0**, es decir, uso no comercial y con atribución), y/o
   - el escaneo 3D de cabeza "Infinite, 3D Head Scan" de **Lee Perry-Smith** (www.triplegangers.com), licencia **CC BY 3.0**, que **exige atribución**. Sus propios términos piden: "Do what you want with the files, but always mention where you got them from".

   Mientras no se aclare cuál se usó y bajo qué licencia, esto es un **riesgo** para uso comercial y para la redistribución de `models/old/skier*.wasm` si contienen la misma cara. Atribución provisional: *Infinite, 3D Head Scan* by Lee Perry-Smith, CC BY 3.0, https://www.triplegangers.com.

## Rafa (models/rafa_v1.wasm, 2026-12-21)

Cuerpo y cara: malla base, expresiones y pesos de **MakeHuman** (https://github.com/makehumancommunity/makehuman), recursos con licencia **CC0**. Ropa y pelo generados con `blender/personajes4/rafa.py`. Casco, antiparras, guantes y botas se copian del esquiador propio (`models/skier_v5u.wasm`).

## Nico, la persona del Clásico (models/nico_v1.wasm y nico_v1b.wasm, 2026-12-22)

Cabeza, ojos, dientes y expresiones: malla base y objetivos de **MakeHuman** (https://github.com/makehumancommunity/makehuman), recursos con licencia **CC0**. Texturas, pelo y barba generados con `blender/clasico-personas/`. Reemplaza la cara anterior en los trajes Clásico, Glaciar, Zorro, Tomás y Rey de Cumbres. La cara anterior sigue dentro de `skier_v5*.wasm` (Copa y Cóndor la usan).

## Notas del proyecto sobre los modelos de Tripo

Las estaciones se generaron con Tripo a partir de una descripción basada en el reportaje fotográfico de remontees-mecaniques.net (julio de 2013) sobre la góndola de Valle Nevado; la descripción buscaba parecerse a la estación real (edificio de dos pisos, techo a dos aguas, cabinas rojas y azules). Eso es solo inspiración: las fotos no se incluyen en este repositorio. Ajustes usados en Tripo: textura 2K, sin iluminación horneada, PBR apagado, 20.000 a 30.000 polígonos.

## Qué hay que aclarar

- [ ] Licencia de los modelos propios hechos en Blender.
- [ ] Pack exacto de Quaternius.
- [ ] Términos de Tripo según el plan de la cuenta.
- [ ] Origen y licencia exactos de la cara del esquiador (Ready Player Me y/o Lee Perry-Smith) y, si hace falta, reemplazarla.
- [ ] Fuente y texto de atribución del relieve (SRTM o AWS Terrain Tiles).
- [ ] Aviso de ODbL para los datos derivados de OpenStreetMap.

## Sonido y música (2026-12-11)
Todo el audio se genera en el juego con WebAudio (ruido filtrado y osciladores): nieve, hielo, viento, andarivel, caídas y la música ambiental. No hay archivos de audio ni licencias de terceros.
