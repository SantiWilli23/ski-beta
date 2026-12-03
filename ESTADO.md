<!-- estado-proyecto -->
**Pedido:** nieve realmente aplastable (huellas por defecto iguales a las del jugador), mejorar el diseño y arreglar el realismo de Tres Puntas.
**Hecho (en main, sin subir):** nieve compresible (`SNOWC`, un pincel para jugador y huellas por defecto), Tres Puntas como J-bar Poma (1630 m, 3210→3670 m), presets de hora y ventanas cálidas, huella bajo el andarivel y mezcla roca/nieve (`DOM.rockU`).
**Nieve blanca (en main, sin subir):** huellas sin color, solo relieve + sombra del sol (calidad media) + parallax (alta); pista leve; sin rayas ni placas de hielo.
**Pantalla negra en modo real:** no reproducida; probable entorno de pruebas, sin demostrar.
**Sin probar:** jugando con teclado, modo carrera de la percha, móvil, rendimiento, respaldo sin `EXT_blend_minmax`.
**Supuestos:** motriz arriba, colores gris/óxido de Tres Puntas.
**Pendiente:** botón para los presets de hora (`__setTOD`); fases 1, 4 y 5 de `PLAN-MODELOS.md`.
**Diseño (esta tanda):** el botón EMPEZAR del menú queda fijo abajo (antes se cortaba con 600 px de alto); el menú tiene margen para el crédito; la sección Controles es desplegable (cerrada por defecto, `<details>`).
**Andariveles (rama de trabajo, plan F2,F1,F3-F6):** F2 hecha (cable en la rueda, holgura bajo vehículo, torres añadidas, estaciones a la altura de su huella, bases solapadas corridas).
**Siguiente paso:** F1 (circuito cerrado), F3, F4, F5, F6.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
