<!-- estado-proyecto -->
**Pedido:** que el juego se vea mucho mejor: modelos 3D (nieve, estaciones, esquiador con 5 versiones nuevas) y gráficos.
**Hecho (en main):** 5 esquiadores nuevos (`pro`, `copa`, `freerider`, `retro`, `condor`) más los 4 anteriores; estaciones propias (las GLB siguen como "Clásicas" en la pausa); luz, sombras, SSAO, rayos de sol, destellos y calidad Baja/Media/Alta/Ultra/Auto; nieve blanca en los dos estilos.
**Antes:** nieve con volumen (`SNOWP`, `SNOWC`, `skiMark`), andariveles F1-F6, controles táctiles.
**Probado en el navegador:** carrera y dominio en ambos estilos, las calidades, silla, góndola y telesilla rápido hasta arriba, estaciones clásicas. Sin errores.
**Sin probar:** celular real, teclado real, fluidez en otros equipos, respaldo sin `EXT_blend_minmax`.
**Pendiente:** fidelidad con fotos en `docs/ref/` (F5). Menor: nieve morada al ocaso; roca a contraluz oscura; fps sin medir.
**En curso (diseño 3D v2):** unidos E0, vehículos, torres, estaciones, nieve y montaña (`env_v2`, `snow_v2`) y esquiador v2 (solo estilizado).
**Hecho (pasos 2-8 de la skill, entorno):** rocas gris pardo con textura propia (vetas, liquen), agujas con contraluz, madera con veta; relleno/contraluz/exposición/gradación y suavidad de sombra por hora; desenfoque de fondo en menú y pausa (Alta/Ultra); spray con polvo fino y nieve arrastrada por el viento. Sin franja blanca bajo las montañas (faldón con bruma de valle); realista menos quemado (exposición 0,6); ocaso con nieve cálida, sin lila.
**Hecho (esquiador v3, hiperrealista):** versión A por defecto (original refinado: tejido fino, casco, botas; cara nueva desde cabeza base CC0, lente semitransparente, casco ceñido, moldeado y de copa redonda y trasera algo salida, cuello visible, cabeza 12 % mayor (`V3_HEAD`)); `?esq=b|c|0` prueba capas, plumón u original. Gemini la criticó y se aplicó lo barato. Sin verificar: agachada/curva, caída, fps (350k tris), hombros y bajo del pantalón (piden Blender).
**Realista (solo luz/color/texturas/shaders, sin tocar formas):** nieve (`snowReal`) montañas (`mtShade`) rocas, laderas y pinos (`SF_COL`) andariveles, edificios, luz y efectos hechos (v4 completo).
**Rendimiento:** el límite es la gráfica (lógica ~2 ms); al usuario le importa la fluidez, no la carga, y no quiere app. Subido: filtro `CULL` y shaders/orden de dibujo (imagen igual). Contador F9/`?fps=1`, Auto a ~60 fps, Baja liviana (75 %, sin contorno, público cercano). Falta que el usuario lo pruebe jugando y mire el contador.
**Siguiente paso:** probar v3 en celular/otros equipos, medir fps; variantes E2 pausadas en `diseno2-esquiador`. Subir siempre a `main`.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
