# Modas Laura

Sitio web y catálogo de **Modas Laura**, tienda de ropa y más en Lago Ranco.
Construido con Django 6 y pensado para mostrar productos y recibir consultas
por WhatsApp.

## Puesta en marcha local

El proyecto usa **PostgreSQL** instalado en el sistema (en Arch/CachyOS):

```bash
sudo pacman -S postgresql
sudo -iu postgres initdb -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
```

Crea el usuario y la base de datos locales:

```bash
sudo -iu postgres psql -c "CREATE ROLE modas_laura LOGIN PASSWORD 'modas_laura_local_2026' CREATEDB;"
sudo -iu postgres createdb -O modas_laura modas_laura
```

Después crea un `.env` con la conexión local (el archivo está ignorado por git):

```bash
echo 'DATABASE_URL=postgresql://modas_laura:modas_laura_local_2026@127.0.0.1:5432/modas_laura' > .env
```

Y prepara Django:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

- Tienda: <http://127.0.0.1:8000/>
- Catálogo: <http://127.0.0.1:8000/catalogo/>
- Administración: <http://127.0.0.1:8000/admin/>

Las credenciales del administrador están en el archivo local
`Cuenta Administrador Modas.txt` (no se versiona).

## Estructura

```text
catalogo/           Modelos, vistas, admin, validadores, sitemap y tests
config/             Settings, URLs y middleware de seguridad
templates/catalogo/ base, portada, catálogo, detalle y tarjeta de producto
components/ui/      Componentes React/shadcn (liquid-chrome-hero.tsx)
frontend/           Entrada de React y CSS de Tailwind para el hero
static/css/         estilos.css (base) + mejoras.css + liquid-chrome.css compilado
static/js/          Interacciones del sitio + liquid-chrome-hero.js compilado
static/fonts/       DM Sans y Playfair Display autoalojadas (woff2)
static/img/         Logo optimizado en WebP, letrero de la tienda
media/productos/    Fotos subidas desde el administrador
deploy/             Gunicorn, systemd, Nginx, Cloudflare Tunnel y guía de despliegue
vercel.json         Preset Django para Vercel (despliegue temporal)
```

## Hero Liquid Chrome (React + Tailwind + TypeScript)

La portada monta el componente `components/ui/liquid-chrome-hero.tsx`
(alias `@/components/ui/liquid-chrome-hero`) dentro de
`#liquid-chrome-hero-root`, con un fallback renderizado por Django para
mantener SEO, accesibilidad y el enlace al catálogo antes de cargar JavaScript.
El resultado compilado se sirve localmente desde `static/`, sin CDNs y
respetando el CSP (`script-src 'self'`).

Para modificar el hero y recompilar:

```bash
npm install
npm run typecheck
npm run build
```

`npm run build` genera `static/js/liquid-chrome-hero.js` y
`static/css/liquid-chrome.css`. La estructura shadcn ya está configurada en
`components.json` (componentes en `components/ui`, alias `@/*` en
`tsconfig.json`, Tailwind en `tailwind.config.js` y entrada CSS en
`frontend/liquid-chrome.css`). Para añadir más componentes con shadcn CLI:

```bash
npx shadcn@latest add button
```

En producción basta con incluir los archivos compilados de `static/`; no es
necesario instalar Node en el servidor.

## Funcionalidades

- Portada enfocada en el hero Liquid Chrome con acceso al catálogo y a Nuestra tienda.
- Página Nuestra tienda con historia local, valores, dirección y horarios de atención.
- Catálogo con búsqueda, filtro por categoría y talla, orden y paginación.
- Tarjetas de producto con precio, tallas, colores, segunda foto al pasar el mouse
  y botón directo a WhatsApp.
- Detalle de producto con galería ampliable, precio, disponibilidad, datos de
  retiro y productos relacionados.
- Datos estructurados JSON-LD (`ClothingStore` y `Product`) para buscadores y
  anuncios, Open Graph para compartir en redes y `robots.txt` + `sitemap.xml`.
- Diseño responsive, navegación móvil y soporte de `prefers-reduced-motion`.

## Seguridad implementada

- `SECRET_KEY`, `DEBUG` y hosts se leen desde variables de entorno. En producción
  el arranque falla si no se define `DJANGO_SECRET_KEY`.
- Cookies de sesión y CSRF `HttpOnly`, `Secure` (cuando `DEBUG=false`) y `SameSite=Lax`.
- Cabeceras `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, `Permissions-Policy` y `Cross-Origin-Opener-Policy`.
- Protección contra fuerza bruta en `/admin/login/`: bloqueo por IP y usuario tras
  5 intentos fallidos durante 15 minutos (configurable).
- Validación de imágenes subidas: JPG/PNG/WEBP, máximo 6 MB, máximo 40 MP y
  verificación real del contenido con Pillow.
- Límites de tamaño de formularios/uploads y paginación del catálogo.
- Búsqueda acotada a 80 caracteres y consultas ORM parametrizadas.

## Guía de despliegue

Los archivos para publicar con dominio propio están en `deploy/` y el paso a
paso completo en [`deploy/DEPLOY.md`](deploy/DEPLOY.md):

- **VPS recomendado:** Gunicorn + systemd + Nginx + HTTPS con Let's Encrypt.
- **Este PC:** Gunicorn + Nginx local + Cloudflare Tunnel.

Incluye migración de PostgreSQL, copia de `media/`, configuración de `.env`,
verificación y pasos para Google Search Console.

Para una publicación temporal en **Vercel** (Django como función + base
PostgreSQL externa como Neon), sigue [`deploy/VERCEL.md`](deploy/VERCEL.md).
Vercel requiere configurar `DATABASE_URL`, `DJANGO_SECRET_KEY` y, para subir
fotos desde el admin, un bucket S3-compatible (Cloudflare R2 o AWS S3).

## Antes de publicar en producción

1. Define las variables de entorno (por ejemplo en un `.env` cargado por tu
   servicio o en el panel de tu hosting):

```bash
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=una-clave-larga-y-aleatoria
DJANGO_ALLOWED_HOSTS=tudominio.cl,www.tudominio.cl
DJANGO_CSRF_TRUSTED_ORIGINS=https://tudominio.cl,https://www.tudominio.cl
DJANGO_BEHIND_PROXY=true
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SECURE_COOKIES=true
DJANGO_HSTS_SECONDS=31536000
```

PostgreSQL es obligatorio; define siempre una URL de conexión:

```bash
DATABASE_URL=postgresql://usuario:password@host:5432/modas_laura
```

Instala las dependencias con `pip install -r requirements.txt` antes de
ejecutar las migraciones contra PostgreSQL.

2. Ejecuta migraciones y recolecta estáticos:

```bash
python manage.py migrate
python manage.py collectstatic
```

3. Sirve `/media/` y `/staticfiles/` con Nginx, Apache o el almacenamiento de tu
   hosting. Añade `X-Content-Type-Options: nosniff` a las imágenes servidas.
4. Configura HTTPS. Activa HSTS solo cuando el certificado esté funcionando.
5. Cambia la contraseña del administrador por una larga y única. No compartas el
   archivo de credenciales y mantenlo fuera del repositorio.
6. Si usas varios workers, cambia `CACHES` a Redis o Memcached para que el bloqueo
   de intentos de login sea compartido.
7. Revisa `python manage.py check --deploy` después de configurar el entorno.

## Fotos de productos

- Usa JPG, PNG o WEBP de hasta 6 MB.
- Se recomienda un ancho de 1200 px y proporción vertical (4:5) para que las
  tarjetas se vean uniformes.
- Para la segunda foto usa otra pose o el producto en uso; se muestra al pasar el
  mouse sobre la tarjeta.

## Pruebas

```bash
python manage.py test
```

Incluyen portada, catálogo, paginación, detalle, cabeceras de seguridad,
robots/sitemap, validación de imágenes y bloqueo del login de administración.
