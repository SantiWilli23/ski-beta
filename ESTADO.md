<!-- estado-proyecto -->
**Pedido:** mejorar los modelos 3D (ideas de Gemini, revisadas contra el código).
**Hecho:** brillo en andariveles/torres (`liftMat`, `toReal`), esquís (franja y dibujo en cubierta), antiparras espejo y ranuras `Vent`. Fusionado en main, sin push.
**Probado:** `npm run check`; carga sin errores; capturas con cámara forzada en los dos estilos (esquiador y góndolas).
**Sin probar:** jugando: parpadeo en movimiento, cambio de estilo durante un viaje, skins/yeti, rendimiento y móvil.
**A revisar:** en hiperrealista las góndolas blancas, la lente y los esquís vistos de atrás se ven muy claros por el reflejo.
**Siguiente paso:** que el usuario lo mire; ajustar brillo si hace falta; push solo con su sí.
**Verificar:** `npm run check`; `npm run serve` (puerto 8791).
