# Despliegue en Vercel (temporal)

Esta guía deja Django funcionando en Vercel como aplicación (función Python +
estáticos en el CDN), no como sitio estático Vite.

El error `STATIC_BUILD_NO_OUT_DIR` ocurría porque Vercel detectaba
`package.json`/Vite e intentaba buscar una carpeta `dist/`. Ahora
`vercel.json` fuerza el preset **Django**, y Vercel ejecuta `collectstatic`
automáticamente.

## Requisitos importantes

- **Base de datos externa:** Vercel no puede conectarse al PostgreSQL local.
  Usa Neon (se integra desde Vercel Marketplace) u otro PostgreSQL en la nube.
- **Modo de respaldo:** si aún no has configurado `DATABASE_URL` (Neon), el
  proyecto despliega igual usando una copia SQLite de solo lectura incluida
  en `catalogo/vercel_fallback.sqlite3`. La tienda y el catálogo funcionan,
  pero el admin de Vercel no tiene usuarios y los cambios no se guardan. Al
  agregar `DATABASE_URL` de Neon, el sitio pasa automáticamente a PostgreSQL.
- **Fotos:** las fotos actuales de `media/productos/` se incluyen en el
  repositorio. Para subir fotos nuevas desde el admin en Vercel hay que
  configurar un bucket S3-compatible (Cloudflare R2 o AWS S3), porque el
  sistema de archivos de Vercel es de solo lectura/temporal.
- **Variables de entorno:** son recomendables y necesarias para admin y
  persistencia, pero el build ya no falla si todavía no están cargadas.

## 1. Crear la base de datos en Neon

1. En el dashboard de Vercel entra al proyecto → **Storage** (o Marketplace).
2. Busca **Neon** y crea una base PostgreSQL gratuita.
3. Conéctala al proyecto. Copia la **connection string con pooling** y la
   **directa (sin pooling)** desde el panel de Neon.
4. Verifica en **Settings → Environment Variables** que exista `DATABASE_URL`
   (si la integración creó otro nombre como `POSTGRES_URL`, agrega también
   `DATABASE_URL` con la URL con pooling). Debe incluir `sslmode=require`.

> Usa la URL **directa** para migraciones y carga de datos desde tu PC. Usa la
> URL **con pooling** como `DATABASE_URL` en Vercel.

## 2. Variables de entorno en Vercel

En **Settings → Environment Variables** agrega (Production, Preview y
Development):

```bash
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=genera-una-clave-larga-y-aleatoria
DJANGO_ALLOWED_HOSTS=tu-proyecto.vercel.app,tudominio.cl,www.tudominio.cl
DJANGO_CSRF_TRUSTED_ORIGINS=https://tu-proyecto.vercel.app,https://tudominio.cl,https://www.tudominio.cl
DATABASE_URL=postgresql://USUARIO:CLAVE@HOST/BD?sslmode=require
```

- `DJANGO_SECRET_KEY`: genérala con
  `python -c "import secrets; print(secrets.token_urlsafe(64))"`. Si falta,
  el proyecto genera una clave estable para que el build y la tienda
  funcionen; configúrala igualmente para producción real.
- Reemplaza `tu-proyecto.vercel.app` por el dominio real del proyecto en
  Vercel (el mismo que aparece en el dashboard).
- `DATABASE_URL` también se detecta si la integración de Neon la inyecta con
  los nombres `POSTGRES_URL`, `DATABASE_URL_UNPOOLED`, `PGHOST`, etc. Usa la
  URL con pooling para Vercel y la directa/`DATABASE_URL_UNPOOLED` solo para
  migraciones.
- Los dominios `*.vercel.app` de cada deploy se agregan automáticamente desde
  `VERCEL_URL`, pero conviene dejar el dominio de producción en
  `DJANGO_ALLOWED_HOSTS`.
- `DJANGO_BEHIND_PROXY`, `DJANGO_SECURE_SSL_REDIRECT` y `DJANGO_DEBUG=false`
  tienen valores seguros automáticos cuando Vercel está presente (`VERCEL=1`).
- Cuando agregues tu dominio propio más adelante, añádelo también a
  `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS`.

## 3. Migrar los datos locales a la base externa

Desde tu PC, con el proyecto local:

```bash
cd /home/bastian/Proyectos/Modas-Laura

# 1) Exportar los datos actuales (categorías, productos, fotos, admin)
.venv/bin/python manage.py dumpdata \
  --exclude contenttypes --exclude auth.permission \
  --exclude sessions --exclude admin.logentry \
  --indent 2 -o /tmp/modas-data.json

# 2) Migrar y cargar en Neon usando la URL DIRECTA (sin pooling)
export NEON_DIRECT_URL='postgresql://USUARIO:CLAVE@HOST-DIRECTO/BD?sslmode=require'
DATABASE_URL="$NEON_DIRECT_URL" .venv/bin/python manage.py migrate --noinput
DATABASE_URL="$NEON_DIRECT_URL" .venv/bin/python manage.py loaddata /tmp/modas-data.json

# 3) El fallback SQLite incluido se puede regenerar desde la base local:
# .venv/bin/python manage.py shell -c "..." (ver catalogo/vercel_fallback.sqlite3)
# No contiene usuarios ni sesiones; solo catálogo, productos e imágenes.
```

Si prefieres una base nueva sin datos, ejecuta solo `migrate` y luego:

```bash
DATABASE_URL="$NEON_DIRECT_URL" .venv/bin/python manage.py createsuperuser
```

## 4. Subir el proyecto

Asegúrate de incluir `media/` en Git (antes estaba ignorado). No subas `.env`,
`.venv`, `node_modules`, `.vercel` ni `staticfiles`:

```bash
git add .
git commit -m "Preparar despliegue en Vercel"
git push origin main
```

Vercel desplegará automáticamente si el repositorio está conectado, o puedes
ejecutar:

```bash
npx vercel --prod
```

En **Settings → Build & Deployment** revisa que:

- **Framework Preset** sea **Django** (además `vercel.json` lo fuerza).
- **Root Directory** esté vacío.
- No queden overrides antiguos de **Output Directory** (como `dist`) ni de
  **Build Command**.

Para comprobar el resultado:

```text
https://tu-proyecto.vercel.app/
https://tu-proyecto.vercel.app/catalogo/
https://tu-proyecto.vercel.app/nuestra-tienda/
https://tu-proyecto.vercel.app/admin/login/
https://tu-proyecto.vercel.app/sitemap.xml
```

## 5. Fotos: Vercel Blob no, bucket S3/R2

Sin configuración extra, las fotos actuales incluidas en `media/` se sirven
desde Django. Pero para que las fotos subidas desde el admin **persistan** en
Vercel, configura Cloudflare R2 (tiene plan gratuito):

1. Crea un bucket en Cloudflare R2 y activa el acceso público (`r2.dev` o un
   dominio propio).
2. Crea un API Token con permisos de lectura/escritura sobre el bucket.
3. Sube el contenido actual de `media/` al bucket respetando la carpeta
   `productos/` (mismos nombres de archivo).
4. Agrega estas variables en Vercel:

```bash
AWS_STORAGE_BUCKET_NAME=modas-laura
AWS_S3_ENDPOINT_URL=https://ID_DE_CUENTA.r2.cloudflarestorage.com
AWS_S3_REGION_NAME=auto
AWS_ACCESS_KEY_ID=tu-access-key-id
AWS_SECRET_ACCESS_KEY=tu-secret-access-key
AWS_S3_CUSTOM_DOMAIN=pub-xxxxx.r2.dev
```

`AWS_S3_CUSTOM_DOMAIN` debe ser solo el hostname, sin `https://` ni barra
final. Al definir `AWS_STORAGE_BUCKET_NAME`, Django guarda y lee las fotos
desde R2; los estáticos (`/static/`) siguen sirviéndose desde el CDN de Vercel.

Si más adelante usas S3 de AWS en vez de R2, cambia el endpoint y la región
(`AWS_S3_REGION_NAME`) por los de tu bucket.

## 6. Limitaciones de Vercel "por ahora"

- El sitio depende de la base externa (Neon) y de las variables de entorno.
- La protección de intentos fallidos del admin usa caché en memoria por
  instancia; en producción conviene Redis/Memcached si quieres un bloqueo
  global (en VPS no hay este problema).
- El ajuste de fotos desde el admin requiere R2/S3 configurado.
- Cuando contrates el VPS, el despliegue con Nginx + Gunicorn + PostgreSQL de
  `deploy/DEPLOY.md` no necesita R2/S3 ni servicios externos.
