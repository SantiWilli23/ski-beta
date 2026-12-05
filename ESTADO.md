<!-- estado-proyecto -->
**Pedido:** nieve fuera de pista blanca y más alta, esquís que se hunden y dejan hoyos reales (también las huellas por defecto).
**Nieve con volumen (`PLAN-NIEVE.md`): hecha.** `SNOWP` (malla que sigue al esquiador), `skiMark` (huella real), `raceSn` (carrera `#vn=`).
**Hecho (en main):** nieve compresible (`SNOWC`), Tres Puntas como J-bar Poma, presets de hora, nieve más blanca, menú con EMPEZAR fijo y Controles desplegables, andariveles F1-F6.
**Pantalla negra en modo real:** no reproducida.
**Probado en Chrome:** nieve, derrape, ambos estilos, telecuerda, controles táctiles en tamaño celular (33-41 fps a 1920×945). **Sin probar:** celular real, respaldo sin `EXT_blend_minmax`, góndola y sillas en tiempo real.
**Pendiente:** silla en el andén ~6 m sobre la nieve; botón de presets de hora (`__setTOD`); fases 1, 4 y 5 de `PLAN-MODELOS.md`.
**Plan de diseño:** `PLAN-DISENO.md`, a medias en las ramas locales `diseno-a`, `diseno-b` y `diseno-c` (sin revisar ni fusionar).
**Siguiente paso:** probar en un celular real. Detalle menor: cortes breves en la huella al borde de la pista con mucha pendiente.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
