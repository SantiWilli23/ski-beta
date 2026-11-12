# Publicar en GitHub (para el día de la publicación)

Estos pasos **no se han ejecutado**. El repositorio local ya tiene un commit inicial en `main`, sin remoto. Antes de publicar, revisa `CREDITS.md`: varios puntos siguen pendientes (cara del esquiador, Tripo, Quaternius, relieve, modelos propios).

Reemplaza `NOMBRE` por el nombre que elijas para el repositorio.

```
cd <carpeta del repositorio>
gh auth status

# 1. Crear el repositorio público y subir (crea el remoto y hace push de main)
gh repo create NOMBRE --public --source . --remote origin --push \
  --description "Ski Beta: juego de esquí 3D en el navegador (proyecto de aficionado, Valle Nevado, Chile)"

# 2. Activar GitHub Pages desde la rama main, carpeta raíz
gh api -X POST repos/{owner}/NOMBRE/pages -f "source[branch]=main" -f "source[path]=/"

# 3. Ver la URL y el estado
gh api repos/{owner}/NOMBRE/pages --jq '.html_url, .status'
```

Con Pages, `index.html` se sirve por https y los `.wasm` se piden con `fetch`; el archivo `.nojekyll` evita que Jekyll procese la carpeta. Cuando esté activo, agrega la URL de Pages al `README.md` (hoy dice "próximamente").
