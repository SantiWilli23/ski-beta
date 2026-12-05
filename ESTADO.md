<!-- estado-proyecto -->
**Pedido:** que el juego se vea mucho mejor: modelos 3D (nieve, estaciones, esquiador con 5 versiones nuevas) y gráficos.
**Hecho (en main):** 5 esquiadores nuevos (`pro`, `copa`, `freerider`, `retro`, `condor`) más los 4 anteriores; estaciones propias (las GLB siguen como "Clásicas" en la pausa); luz, sombras, SSAO, rayos de sol, destellos y calidad Baja/Media/Alta/Ultra/Auto; nieve blanca en los dos estilos.
**Antes:** nieve con volumen (`SNOWP`, `SNOWC`, `skiMark`), andariveles F1-F6, controles táctiles.
**Probado en el navegador:** carrera y dominio en ambos estilos, las calidades, silla, góndola y telesilla rápido hasta arriba, estaciones clásicas. Sin errores.
**Sin probar:** celular real, teclado real, fluidez en otros equipos, respaldo sin `EXT_blend_minmax`.
**Pendiente:** trocear el terreno (G1), fidelidad con fotos en `docs/ref/` (F5). Menor: nieve morada al ocaso.
**En curso (diseño 3D v2):** unidos E0, vehículos (`lift_v2_veh`) y torres y cables (`lift_v2_torres`, instancias por distancia). En ramas: estaciones (`diseno2-and-est`, segunda ronda) y esquiador (`diseno2-esquiador`, tercera ronda: cara y pasos 2-8); luego variantes y yeti, después terreno.
**Hecho (pasos 2-8 de la skill, entorno):** rocas gris pardo con textura propia (vetas, liquen), agujas con contraluz, madera con veta; relleno/contraluz/exposición/gradación y suavidad de sombra por hora; desenfoque de fondo en menú y pausa (Alta/Ultra); spray con polvo fino y nieve arrastrada por el viento. Sin franja blanca bajo las montañas (faldón con bruma de valle); realista menos quemado (exposición 0,6); ocaso con nieve cálida, sin lila.
**Siguiente paso:** unir estaciones y esquiador cuando terminen. Después de programar, subir siempre a GitHub (`main`) sin preguntar.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
