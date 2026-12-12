# Banco de rendimiento (llamadas de dibujo y CPU)

Mide `renderer.info.render.calls` y triángulos en escenas fijas (pista suelta, dominio, pantalla dividida; estilizado/hiperrealista; Baja/Ultra) y compara con la medición guardada anterior.

```
tools/rendimiento/preparar.sh                       # una vez: baja three@0.128 y meshoptimizer a ~/.cache/ski-bench
node tools/rendimiento/banco.cjs --rapido           # ~25 min en la nube; compara con base.json
node tools/rendimiento/banco.cjs --rapido --solo=suelta   # una sola escena (suelta | dominio | dividida)
node tools/rendimiento/banco.cjs --rapido --base    # además guarda este resultado como nueva base.json
node tools/rendimiento/historial.cjs <commit> ...   # mide commits viejos (git worktree), solo hiperrealista+Baja, ~3 min cada uno
```
Requiere `playwright` (Chromium viene en la nube). No hace falta servidor: el banco sirve los archivos del repo por `page.route` (`SKI_REPO` para otra carpeta).

**Qué es medible en la nube (SwiftShader):** llamadas de dibujo y triángulos, exactos y repetibles. Tiempo de CPU del hilo de JS por cuadro (`CPU dibujo`, `CPU lógica`): sirve solo para comparar entre sí, con ±30 % de ruido. **No es medible:** fps reales ni tiempo de GPU (SwiftShader es CPU y tarda segundos por cuadro), ni calentamiento/ahorro de energía del notebook, ni celular. Los fps reales los da el contador F9 / `?fps=1` en el equipo del usuario.

Detalles que importan:
- `setQuality('2'|'3', false)` (Baja/Ultra). La pantalla dividida fuerza Baja real: **no** llamar `setQuality` ahí (desarma el modo y sube de ~152 a ~246). El banco solo mide Baja en dividida.
- Cuenta `info.render.calls` con `autoReset=false` y `info.reset()` antes de cada cuadro (no cuenta instancias vacías). Con `--mini` se dibuja llamando al bucle del juego (sirve en commits viejos sin `renderFull`).
- Pistas de las que depende: la pista suelta es `#vn=sol`; hay que cargar con `?guest=1` (si no, se detiene en la pantalla de perfiles).
- `ultimo.json/.md` se regeneran en cada corrida (no se suben); `base.json` y `historial.md` sí.
- Los triángulos de la dividida bailan entre 2,03 y 2,36 M según el momento (Tomás/rival dentro de vista); las llamadas no.
