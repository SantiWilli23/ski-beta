<!-- estado-proyecto -->
**Pedido:** nieve realmente aplastable (huellas por defecto iguales a las del jugador), mejorar el diseño y arreglar el realismo de Tres Puntas.
**Hecho (en main, sin subir):** nieve compresible (`SNOWC`, un pincel para jugador y huellas por defecto), Tres Puntas como J-bar Poma (1630 m, 3210→3670 m), presets de hora y ventanas cálidas, huella bajo el andarivel y mezcla roca/nieve (`DOM.rockU`).
**Pantalla negra en modo real:** no reproducida; probable entorno de pruebas, sin demostrar.
**Sin probar:** jugando con teclado, modo carrera de la percha, móvil, rendimiento, respaldo sin `EXT_blend_minmax`.
**Supuestos:** motriz arriba, colores gris/óxido de Tres Puntas.
**Pendiente:** botón para los presets de hora (`__setTOD`); fases 1, 4 y 5 de `PLAN-MODELOS.md`.
**Siguiente paso:** probar jugando y decidir el push.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
