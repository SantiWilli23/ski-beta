# Materia: tela, cuero y piel (2026-12-25)
`python hazmat.py` (numpy, scipy no hace falta, pillow) crea `pliegue.webp` y `micro.webp`; se copian como `models/materia_p.wasm` y `models/materia_m.wasm`.
- `materia_p`: baldosa de 0,5 m de pliegues trazados uno a uno (R,G inclinación; B altura).
- `materia_m`: R trama de la tela, G cuero, B poros.
El shader está en `MATERIA` (index.html): `tela(material, nombre, geometría, malla)` para ropa, guantes y piel; `PIEL` para la cara de Nico; `PRO` para el Clásico Pro. La tabla `T` tiene las perillas de cada prenda (pliegue, tamaño de trama, hondura, rugosidad).
Para comparar con y sin: `__materia.U.uMtK.value = 0` (o 1).
