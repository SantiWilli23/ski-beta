<!-- estado-proyecto -->
**Pedido:** nieve fuera de pista blanca y más alta, esquís que se hunden y dejan hoyos reales (también las huellas por defecto).
**Nieve con volumen (`PLAN-NIEVE.md`): hecha.** `SNOWP` (malla que sigue al esquiador), `skiMark` (huella real), `raceSn` (carrera `#vn=`).
**Hecho (en main):** nieve compresible (`SNOWC`), Tres Puntas como J-bar Poma, presets de hora, nieve más blanca, menú con EMPEZAR fijo y Controles desplegables, andariveles F1-F6.
**Pantalla negra en modo real:** no reproducida.
**Sin probar:** teclado, móvil real, respaldo sin `EXT_blend_minmax`. La malla de nieve cuesta 0-5 ms por imagen.
**Pendiente:** silla en el andén ~6 m sobre la nieve; botón de presets de hora (`__setTOD`); fases 1, 4 y 5 de `PLAN-MODELOS.md`.
**Plan de diseño:** `PLAN-DISENO.md` (5 esquiadores, estaciones, gráficos), **sin programar**, a la espera de aprobación.
**Siguiente paso:** que el usuario pruebe la nieve; `PLAN-DISENO.md` espera su "ya".
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
