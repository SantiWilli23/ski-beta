# Desarrollo

**Fuente única: este repositorio.** `index.html` y `models/` son lo que se edita; el archivo para el artefacto de Claude se genera, no se edita a mano.

## Estructura

- `index.html`: el juego completo. Tiene 3 scripts en línea; el segundo incluye una línea de datos de ~1,6 millones de caracteres (relieve, pistas y andariveles). **No la abras entera en un editor ni la pegues en una conversación**; para tocarla usa búsquedas acotadas.
- `sw.js`: en la web publicada hace que al abrir se cargue siempre lo último de `main` sin Ctrl+F5, y guarda `models/` y `audio/` para bajar solo los que cambiaron (compara el SHA de git). No hay que actualizar versiones a mano. En local no se activa salvo con `?sw=1`.
- `models/*.wasm`: 12 modelos nuevos (GLB con extensión `.wasm`).
- `models/old/*.wasm` y `models/old/keys.json`: 47 modelos antiguos y su orden.
- `models/models.js`: los 47 antiguos en base64 (respaldo; se regenera con `npm run build:models`).
- `blender/`: scripts de Blender (5.x) que generan los modelos propios.
- `tools/audit.js`, `tools/bench.html`: auditoría de pistas y página de pruebas.
- `tools/models/*.mjs`: herramientas de modelos de Tripo. Reciben la carpeta de trabajo como argumento; requieren `@gltf-transform/*`, `meshoptimizer` y `jpeg-js`, que **no** se instalan con este repo.
- `scripts/`: `serve.mjs`, `check.mjs`, `build-artifact.mjs`, `build-models-js.mjs`.

## Flujo

1. Editar `index.html` (o los modelos).
2. `npm run serve` y probar en http://localhost:8791/ (espera a que `window.__loading` sea `false`, unos 20 s).
3. `npm run check`: sintaxis de los 3 scripts, archivos de modelos presentes, `models.js` coherente, sin rutas de usuario ni correos, ningún archivo de más de 50 MB.
4. `node scripts/build-artifact.mjs --stamp vNN` (con `npm run build:artifact -- --stamp vNN`): crea `dist/artifact/` quitando del HTML el doctype, `<html>`, `<head>`, las metas `charset` y `viewport`, `</head>`, `<body>`, `</body>` y `</html>`, y agrega el sello `<!-- vNN -->` al final. Falla si alguna de esas piezas no aparece exactamente una vez.
5. Publicar con la herramienta Artifact **en la misma URL** del artefacto existente: `dist/artifact/ski.html` como página y el resto de `dist/artifact/` como archivos de apoyo, con las mismas rutas relativas (`models/...`).
6. Confirmar los cambios en git.

## Archivos del manifiesto (`dist/artifact/manifest.json`)

- `ski.html`
- `models/<nombre>.wasm` (12 archivos)
- `models/old/<nombre>.wasm` (47 archivos)
- `manifest.json` (ruta, bytes y sha256 de cada archivo, más el sha256 del `index.html` de origen y el sello)

`models/models.js` **no** va en el artefacto: el juego solo lo usa de respaldo si no puede pedir los `.wasm` por red.

## Cambiar un modelo

Los modelos antiguos se cambian en `models/old/<nombre>.wasm`; después `npm run build:models` regenera `models/models.js` (`node scripts/build-models-js.mjs --check` compara sin escribir). Si cambia el orden o la lista, hay que actualizar `models/old/keys.json` y `OLD_KEYS` en `index.html`.

## Pruebas de física del dominio

Con `window.__ski`: `__skiFreeze = true`, `startDomain(true)`, fijar `PH.dbg.along` (tan de la pendiente), `PH.dbg.surf` ('groomed' | 'powder' | 'crust'), `PH.dbg.conn`, y llamar `domainStep(1/60)` mientras se reponen `p.x`, `p.z`. Tabla de velocidades antes/después: ver CHANGELOG, "Fase 1".

## Pruebas de animación del esquiador

Con `__skiFreeze = true` se llama `domainStep(1/60)` en bucle (reponiendo `p.x`, `p.z`, `p.h`) con teclas en `__ski.keys` y `PH.dbg.along`; después `__skiHold = true`, se coloca `camera` junto a `__ski.skier` y se hace `__ski.render()`. En la tarjeta del navegador integrado hay que esperar 1-2 s antes de capturar (la imagen llega con retraso). `__skiAnim.dbg.reach` da la fracción del largo de pierna usada (debe quedar bajo 0,965).
