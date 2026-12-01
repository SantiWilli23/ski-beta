# Plan de mejoras 3D (pendiente de aprobación)

Origen: Google AI Studio, con aportes de ChatGPT, Gemini y Perplexity (2026-11-30). Resumido. Nada programado.

## Fases
1. **Arranque.** `buildFigure`/`buildBody`/`buildYeti`/`applyMode`/`applySkin`: medir por bloque; `Set` de aristas en vez de `includes`; selección lineal de los 4 pesos; trabajo por lotes con `vnYield`; construir solo el estilo activo y el yeti al elegirlo.
   Verificar: tiempos con `performance.now()`; mismos vértices e índices en `Body_Figure` y `Body_Helmet`.
2. **Góndolas y sillas.** `newCar`/`carParts`/`liftMat`/`toReal`/`chairParts`: todas las mallas del GLB con `updateMatrixWorld`; conservar uv y textura (color blanco si hay `map`); normalizar atributos antes de fusionar; sin `transmission`.
   Verificar: los tres GLB de vehículos en ambos estilos; portaesquís alineado; sin errores WebGL.
3. **Ropa.** UV por zonas anatómicas en `FIG.g`; textura textil y roughness; `receiveShadow`; encadenar `onBeforeCompile` (`addCloth`, `rimLight`, `addSway`).
   Verificar: todas las skins; costuras en axilas y entrepierna; la tela sigue ondeando.
4. **Pasajeros en sillas.** `buildLiftRider` + `InstancedMesh` en `updateLift`; ninguno en góndola.
   Verificar: alineación en fija y desembragable; FPS en móvil.
5. **Yeti continuo (SDF).** Malla única con `buildFigure`; carga diferida; mantener cara, gorro, cuernos y bufanda.
   Verificar: flexión de codos y rodillas; contorno sin rayas internas.

## Resuelto
- GLB con varias mallas: sí, hornear la matriz relativa a la raíz.
- `vnYield`, no Web Worker.
- UV explícitas, no triplanar.
- Móvil: vidrio opaco reflectante y pasajeros solo en telesillas; escritorio: alfa simple.

## Reservas (revisión propia, antes de programar)
- Fase 1: diferir estilo y yeti cambia el comportamiento (pausa la primera vez). Requiere confirmación.
- Paralelismo: F3 y F5 tocan `buildFigure`; no hacerlas a la vez. F2 y F3 pueden cruzarse en materiales.
- Fase 2: pasar metal y oscuros a `MeshStandardMaterial` altera el brillo ya ajustado; comparar capturas.
- Fases 4 y 5: las de más riesgo y menos urgentes.
