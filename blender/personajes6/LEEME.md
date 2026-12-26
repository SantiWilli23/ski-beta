# Tomás, cara castaña y redonda (25 dic 2026)

Hace `models/tomas_v4.wasm` (Ultra) y `models/tomas_v4l.wasm` (Baja y celular): cara, pelo, forro y cuello en una malla con 18 huesos, más el casco y los ojos.

1. Se abre el juego con `?cara=0` y se carga `caras.js` en la página. Deforma la cabeza de siempre (tomas_v3) hasta la cara `1f` y la pinta en el material.
2. `exporta.js` guarda la malla, los gestos y las texturas ya horneadas en `trabajo/`.
3. `python3 arma.py u models/tomas_v4.wasm` y `python3 arma.py l models/tomas_v4l.wasm` calculan los huesos a partir de los gestos (mandíbula, párpados y cejas salen del movimiento real de cada gesto; lo que el giro no alcanza a hacer queda como forma), ponen las pestañas y escriben el archivo. La versión `l` usa las texturas que deja la `u`.

En el juego lo usa el módulo `CAR4` de `index.html`. `?cara=0` deja la cara anterior.
