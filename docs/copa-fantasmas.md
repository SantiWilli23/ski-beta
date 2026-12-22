# Copa Cóndor y fantasmas para cazar

Código: módulos `FANT` (`window.__fant`) y `COPA` (`window.__copa`) en `index.html`, justo antes de `domRunFinish`.

## Tiempos de referencia (`REF_T`)

Segundos entre el 8 % y el 97 % de cada pista. Se midieron con un bot que baja por el centro apretando W, no con una persona. De ahí salen:

- Bronce: referencia × 1,2.
- Plata: referencia × 1,03.
- Rivales de la Copa, con ±4 % según el día:
  - Contrarreloj: tu récord de la pista (liga Estándar), limitado entre 0,9 y 1,45 veces la referencia. Sin récord, referencia × 1,05.
  - Slalom: tu mejor bajada de slalom en la Copa en esa pista (Zorro queda a tu altura). Sin ella, sale de la regla anterior con 30 % extra.
  - Saltos: puntos fijos, escalados por tu mejor puntaje de saltos en la Copa.
  - Las marcas del día se fijan al correr la primera Copa, para que repetir no mueva a los rivales.

Última medición: 2026-12-22 (el mejor de tres topes de velocidad del bot, liga Estándar). Si cambia la física de la nieve pisada, hay que volver a medir.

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

## Reto de hoy

Tarjeta `#retoHoy` del inicio (módulo `RETO`). Rota por día entre Copa, pista del reto diario, cazar un fantasma y patrulla.
