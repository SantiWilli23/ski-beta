# Puntaje por pista y ranking (local + capa online)

**Puntaje** (por bajada completa cronometrada, ver `domRunFinish`):
- Velocidad = 1000 · min(1, velocidad media / 28 m/s). Velocidad media = largo de la pista / tiempo.
- Trucos = 1000 · min(1, puntos de trucos de esa bajada / 3000).
- Total = suma (máx. 2000). Cada tipo tiene tope 1000, así que solo velocidad o solo trucos llega a 1000 como mucho: hay que hacer ambos. Constantes `SC_CAP`, `SC_VREF`, `SC_TREF` (ajustables, no calibradas con jugadores reales).

**Ranking local**: `localStorage skiScores1` = {clave de pista: top 10}. Se ve en Pausa → Retos. Nombre en `skiName`.

**Capa de servicio**: `SCORES` en index.html. `submit` guarda siempre en local y, si `SCORES.cfg.url` está puesto, también hace `POST {url}/scores` con la entrada `{key, run, t, sp, tr, total, name, d, v}`; `top(key,n)` hace `GET {url}/scores?key=&n=` y cae a lo local si falla.

**Qué falta para ir online** (no hecho ni inventado):
1. Un servidor/BD (p. ej. Supabase/Firebase/Workers) con esos dos endpoints y límite de tasa.
2. Identidad: hoy el nombre es libre; falta cuentas o ID anónimo firmado.
3. Anti-trampa: el puntaje se calcula en el cliente y es falsificable; el servidor debería validar rangos (tiempo mínimo posible por pista, tope de trucos) o recibir el fantasma.
4. UI de ranking global (hoy solo se muestra el local) y campo para cambiar el nombre.
