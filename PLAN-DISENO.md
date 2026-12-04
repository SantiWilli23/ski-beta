# Plan de diseño: modelos y gráficos (sin aprobar, 2026-12-04)

Líneas de `index.html` aproximadas. Sin motion blur, sin paquetes npm, sin bajar polígonos del esquiador; los dos modos visuales siguen.

## Parte 1: modelos
- **Esquiadores:** el actual intacto + Clásico Pro, Corredora de Copa, Freerider, Retro y Cóndor. Mismo esqueleto y animación; `buildBody(model, real, variante)` (L2865) con una ficha por tipo, generado al elegirlo. Tarjetas con miniatura (L6042, L6931).
  - Antes: guardar piezas originales y pose de reposo en `model.userData` (`buildBody` solo corre una vez por modelo); construir en reposo y sin escala de cabeza (L3711); recorte de `Grip` una sola vez (L3691); `applySkis` depende de los nombres `Body_*`.
  - `skier_new.wasm` (13 MB) se descarga aunque está apagado (`NEW_CRIT`, L768).
- **Estaciones (L6135-6254):** recuperar relieve, brillo y metal (L6144 deja solo el color); vidrio y sombra de contacto; rueda y mástil integrados; andén, barandas, luces, nieve en techos; silla a ~6 m; versión simple a distancia.
- **Nieve con volumen:** `PLAN-NIEVE.md`, otra sesión.

## Parte 2: gráficos
- G0 composer HalfFloat, antialias y una sola salida de color (L5862, L5959); exposición. G1 trocear terreno (804 mil triángulos siempre dibujados) y descartar lo no visible.
- G2 sombras en 2 zonas. G3 destellos y azul translúcido en la nieve (con `chainCompile`). G4 cielo, niebla por altura, sombras de nubes, hora del día. G5 bloom y color. G7 reflejos.
- Solo en Ultra (nivel nuevo): G6 oclusión ambiental y rayos de sol; G8 profundidad de campo en menú y fotos.
- r128: evitar SSAOPass/SAOPass y CSM (redibujan la escena o pisan los shaders). El estilizado necesita su propia salida de color.

## Fases
1. En paralelo: Clásico Pro; estaciones (materiales); composer y niveles.
2. En paralelo: los otros 4 esquiadores; estaciones (detalle); sombras, cielo, color, reflejos.
3. Con la nieve de la otra sesión ya commiteada: terreno, shader de nieve, exposición del dominio.
4. Efectos de Ultra y ajuste final.

**Verificar:** capturas antes/después en ambos modos y 4 niveles; cada esquiador en todas las animaciones; Media no más lenta que hoy; `npm run check`.
