<!-- estado-proyecto -->
**Pedido:** mejorar los modelos 3D (ideas de Gemini, revisadas contra el código).
**Hecho:** plan; nada programado todavía.
**Queda (esperando el "ya"):**
1. Brillo en sillas, góndolas y torres: `liftMat` + acabado en `toReal`; toon en estilizado (`carParts`, creación de materiales, `rideCar`).
2. Esquís: franja `SkiOrange` sin parpadeo (offset, polygonOffset, sin sombra) y dibujo en `SkiNavy` con UV (`buildBody`).
3. Antiparras espejo opacas en real y ranuras del casco con material `Vent` (`buildBody`).
**Notas:** los vehículos Tripo son una sola malla de un color; vidrio solo en geometría de reserva. Textura de tela en ropa descartada (sin UV, moiré). Las 3 mejoras no comparten líneas: paralelizables en worktrees.
**Siguiente paso:** con el "ya", implementar 1–3 y probar en los dos estilos.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791) y mirar en el navegador.
