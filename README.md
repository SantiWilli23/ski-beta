# Ski Beta

Juego de esquí 3D que corre en el navegador, ambientado en el centro de esquí **Valle Nevado** (Chile). Es un **proyecto de aficionado, sin relación alguna con Valle Nevado** ni con sus operadores: usa datos abiertos de pistas y andariveles y reinterpreta el entorno.

Todo el juego vive en un solo `index.html` (Three.js r128, sin paso de compilación) más los modelos 3D de la carpeta `models/`.

## Cómo jugar

- **Artefacto de Claude (versión publicada):** https://claude.ai/artifact/5hyYRuErXQna4knbjH3gpC
- **GitHub Pages:** próximamente.
- **En tu computador:** ver "Correrlo en local".

## Controles

| Tecla | Acción |
|---|---|
| `W` o `↑` | agacharse y empujar con bastones: en plano avanzas; en pendiente aceleras más (sin ellas, en plano no avanzas y en pendiente bajas solo) |
| `A` / `D` | girar inclinando el cuerpo |
| `←` / `→` | girar solo con los esquís (más rápido, pero inestable) |
| `E` o `C` | cuña (Normal): frena más al girar; fuera de pista no ayuda a girar |
| `Q` / `E` | Experta: inclinar el cuerpo a izquierda / derecha |
| `C` | Experta: cuña asistida (puntas hacia dentro, sin riesgo) |
| `S` | derrape / freno |
| `Espacio` | saltar (mantén y suelta para saltar más alto) |
| `G` | subir al andarivel (en su base; antes era `E`) |
| `M` | mapa y ruta |
| `Esc` | pausa y configuración |
| `R` (mantenida) | volver a la base (sirve si te quedas atascado) |

En el aire, `A`/`D` giran, `↑`/`↓` hacen mortales y `W`/`S`/`Q` son agarres. En dificultad **Experta**, `Q`/`E` inclinan el cuerpo (sin cuerpo, bajo 45 km/h giras más lento; desde 45 km/h, inestable), a alta velocidad los esquís se desvían solos y hay que corregirlos (si se juntan las puntas o se cruzan, te caes), y los esquís se controlan por separado (consulta el menú del juego, que lista los controles de la dificultad activa). En celulares aparece una capa táctil.

## Dos estilos visuales

- **Estilizado premium:** sombreado suave, nieve cálida al sol y azul en sombra.
- **Hiperrealista:** entorno más detallado, materiales satinados, más sol y resplandor suave (con calidad alta).

Se elige al empezar o en Pausa, Configuración, Gráficos.

## Dificultades

- **Normal:** giro con el cuerpo, más estable.
- **Experta:** control independiente de cada esquí; más técnica y menos perdón.

## Correrlo en local

Requiere [Node.js](https://nodejs.org) 18 o superior. No hay dependencias que instalar.

```
npm run serve
```

y abre http://localhost:8791/ (cambia el puerto con la variable `PORT`). Hay que servirlo por http: los modelos se piden con `fetch`. Otras órdenes: `npm run check` (comprobaciones), `npm run build:artifact` (genera `dist/artifact/`), `npm run build:models` (regenera `models/models.js`). Más detalle en [docs/DESARROLLO.md](docs/DESARROLLO.md).

## Qué pide a la red

El juego carga desde internet, al abrirlo:

- **cdnjs.cloudflare.com:** Three.js r128.
- **cdn.jsdelivr.net:** los cargadores y efectos de Three.js r128 (GLTFLoader, EffectComposer, etc.).
- **fonts.googleapis.com:** las tipografías Barlow y Barlow Condensed.

Los modelos 3D, el relieve y los datos de pistas van dentro de este repositorio (no se piden a servicios externos).

## Estructura

| Ruta | Qué es |
|---|---|
| `index.html` | Todo el juego: escena, física, controles, HUD, menú y datos del terreno. |
| `models/*.wasm` | 12 modelos nuevos (esquiador, estaciones, vehículos). Son GLB con extensión `.wasm` porque el artefacto solo sirve ciertos tipos de archivo. |
| `models/old/*.wasm` | 47 modelos antiguos, uno por archivo, más `keys.json` (orden de carga). |
| `models/models.js` | Los mismos 47 modelos antiguos en base64, como respaldo si no se pueden pedir por red. |
| `blender/` | Scripts de Blender que generan los modelos propios. |
| `scripts/` | Servidor local, comprobaciones y generadores. |
| `tools/` | Auditoría, página de pruebas y herramientas de modelos (con rutas por línea de comandos). |
| `docs/` | Guía de desarrollo y de publicación. |

## Licencias

El código propio es **MIT** (ver [LICENSE](LICENSE)). **No todo el contenido del repositorio está cubierto por esa licencia**: los datos de OpenStreetMap, varios modelos 3D y la cara del esquiador tienen otros términos, algunos todavía por verificar. Los detalles y los puntos pendientes están en [CREDITS.md](CREDITS.md).
