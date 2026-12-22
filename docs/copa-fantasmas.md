# Copa Cóndor y fantasmas para cazar

Código: módulos `FANT` (`window.__fant`) y `COPA` (`window.__copa`) en `index.html`, justo antes de `domRunFinish`.

## Tiempos de referencia (`REF_T`)

Segundos entre el 8 % y el 97 % de cada pista. Se midieron con un bot que baja por el centro apretando W, no con una persona. De ahí salen:

- Bronce: referencia × 1,2.
- Plata: referencia × 1,03.
- Rivales de la Copa: referencia × su factor, con ±4 % según el día.

Si cambia la física de la nieve pisada, hay que volver a medir.

## Fantasmas «Willy»

1. Pausa › Retos › Fantasmas para cazar › «● Grabar mis fantasmas».
2. Bajar las pistas. Se guarda la mejor bajada de cada una (nivel de pista Normal).
3. «Descargar willy.json» y reemplazar `fantasmas/willy.json` del repo.

Conviene grabarlos al final, cuando la física ya no cambie.

## Copa del día

Tres pruebas (slalom, saltos en Snow Park y contrarreloj), elegidas por la fecha. Puntos por puesto: 10, 8, 6, 4, 3, 2. Un reintento por Copa si te sales de la pista.

## Datos guardados (por perfil)

- `skiCaza1`: nivel cazado por pista (1 bronce, 2 plata, 3 Willy).
- `skiCopa1`: día, mejor puesto, puntos y copas ganadas.
- `skiWilly1`: tus grabaciones (todavía sin publicar).
