# Zorro el rival, cuerpo de adulto y sus tres trajes

Momentos de la historia: `principe` (1, campeón), `chaqueta` (2, campeón oscuro), `cazador` (3, venganza). Los eligió Willy el 2026-12-22 (1B con detalles negros, 2C, 3B).
Cuerpo: MakeHuman (CC0). Botas y guantes: los del esquiador v5. Lo demás está hecho por código. La cabeza sigue saliendo de `../personajes5` (modelos `zorro_v3` y `zorro_v3l`).

1. Datos de MakeHuman en `~/.cache/mh/` (ver `../personajes5/LEEME.md`). `skier_v5.glb` y `skier_v5u.glb` sin Draco (`gltf-transform copy` de `models/skier_v5*.wasm`) junto a la carpeta de trabajo `$ZV`.
2. `python cuerpo.py $ZV/cuerpo.npz`: cuerpo, huesos y pesos.
3. `EQUIPO=zorro_alta.glb.equipo.png python base.py principe alta salida.glb` (o `baja`; la textura del casco la deja `cabezas.py`).
4. `node empaca.mjs salida.glb models/zorro_t1.wasm` (alta = Ultra; con `l` al final = Baja). Números: 1 principe, 2 chaqueta, 3 cazador.

Traje nuevo: una función en `trajes.py` que use `cuerpo` (tela ceñida o suelta), `faldon`, `cinta`, `calco`, `puno`, `aro`, `piel` y devuelva `B.hornea(...)`; agregar su etapa en `ETAPA`.
En el juego: objeto `ZAD` en `index.html`. `CUT.zorroEtapa(T, 1|2|3 o id de escena)` cambia el traje y baja solo ese modelo. Los huesos del modelo son los grupos que ya mueve `applyPose`; `ZAD.vive` mueve cola, abrigo, muñecas y bastones.
Trampas: cada hueso de brazo y pierna se exporta con un giro de reposo (giro 0 = recto hacia abajo); no poner en cero `rotation.z` de cadera y tobillo; el blanco va en gris claro (#a6a8b4) porque el sol del juego lo quema.

## Tomás (2026-12-22)
Mismo camino, con cuerpo de unos 5 años: `NINO=1 python cuerpo.py $ZV/nino.npz`, `python base.py tomas alta|baja salida.glb`, `node empaca.mjs salida.glb models/tomas_t1.wasm` (con `l` = Baja). Función `tomas` en `trajes.py`. El Tomás de la mochila sigue con su cuerpo propio (`mkTomas({ mochi: 1 })`).
Caras de tensión: `firm` (decidido) y `tense` (preocupado). `CUT.tension()` da 0, 1 o 2 según la historia y `FACT` cambia los gestos de Tomás en cada nivel.
Pelo: el azulejo `pelo` va recortado con canal alfa (`hebras`), por eso el material de Zorro usa alphaTest.
