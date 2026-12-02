<!-- estado-proyecto -->
**Pedido:** nieve realmente aplastable (huellas por defecto iguales a las del jugador), mejorar el diseño general y arreglar el realismo de Tres Puntas.
**Hecho:** fases 2 y 3 de `PLAN-MODELOS.md` (góndolas, sillas, ropa) y sus correcciones, subidas a GitHub. Consultadas 4 IAs; plan de nieve/Tres Puntas/diseño listo, sin programar.
**Plan:** F0 formato común de huellas (`domTrail`) + fábrica `snowShader`; luego en paralelo 1A nieve (mapa de compresión toroidal RGBA8 + pincel MAX, respaldo a rectángulos si no hay `EXT_blend_minmax`; 512 px/≈50 m móvil, 1024 px/80 m escritorio), 1B Tres Puntas (J-bar Poma: torres en nodos OSM, torre en el codo, cable con comba, subida y retorno, barra solo con esquiador, estaciones distintas), 1C diseño (ACES, sombras azuladas, cámara, HUD, techos nevados); F2 integrar huella del andarivel y mezcla roca/nieve.
**Datos Tres Puntas:** J-bar Poma individual, 1630 m, 460 m de desnivel, 3210→3670 m, 720 p/h, 3 m/s (skiresort.info); el código usa 1650 m y 3235 m.
**Sin probar:** jugando (góndola, silla, skins, móvil, rendimiento).
**Rama modelos-lift:** Tres Puntas realista hecho (torres en nodos OSM, torre de ángulo, cable recto con comba, dos líneas, platillo con barra extensible, estaciones motriz/retorno y caseta de vigías; carrera con rama de percha). Sin ver en modo real ni en carrera.
**Fusionado en main (sin subir):** nieve compresible (`SNOWC`, un pincel para jugador y huellas por defecto), Tres Puntas y presets de hora/ventanas cálidas. `npm run check` y carga sin errores.
**Fase 2 (rama modelos-f2b):** huella compactada bajo la subida de Tres Puntas y mezcla roca/nieve por pendiente en el terreno del dominio (`DOM.rockU`: 0,65 estilizado, 0,92 real). La pantalla negra en modo real no se reprodujo.
**Siguiente paso:** fusionar modelos-f2b, probar jugando (modo real, carrera, móvil) y decidir el push.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
