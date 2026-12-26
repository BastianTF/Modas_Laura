# Despliegue en producción

Guía para publicar Modas Laura con un dominio propio. El proyecto incluye los
archivos necesarios en `deploy/`:

```text
deploy/gunicorn.conf.py              Configuración de Gunicorn
deploy/modas-laura.service           Servicio systemd
deploy/nginx-modas-laura.conf        Nginx con dominio propio + HTTPS
deploy/nginx-modas-laura-tunnel.conf Nginx local para Cloudflare Tunnel
deploy/cloudflared-config.yml        Plantilla de Cloudflare Tunnel
```

Hay dos caminos:

- **Opción A (recomendada):** VPS con Nginx + Let's Encrypt. El sitio queda
  siempre disponible.
- **Opción B:** este mismo PC con Cloudflare Tunnel. Sirve si el PC permanece
  encendido y con internet.

En ambos casos el proyecto se instala en `/srv/modas-laura`. Si usas otra ruta,
ajusta las rutas en los archivos de `deploy/`.

## Preparar el proyecto (aplica a ambas opciones)

### 1. DNS

En el proveedor donde compraste el dominio crea los registros apuntando al
servidor:

```text
A     @     IP_PUBLICA_DEL_SERVIDOR
A     www   IP_PUBLICA_DEL_SERVIDOR
```

Si usas Cloudflare Tunnel (Opción B), en su lugar añade el dominio a Cloudflare
y cambia los nameservers en el registrador; los registros DNS del túnel se
crean con `cloudflared`.

### 2. Crear usuario y copiar el proyecto

En un VPS con Ubuntu/Debian:

```bash
sudo adduser --system --group --home /srv/modas-laura modaslaura
sudo mkdir -p /srv/modas-laura
sudo chown modaslaura:modaslaura /srv/modas-laura
sudo -u modaslaura git clone <URL_DE_TU_REPOSITORIO> /srv/modas-laura
```

Si el proyecto no está en un repositorio, cópialo desde tu PC (sin `.venv`,
`node_modules`, `staticfiles` ni `.env`):

```bash
rsync -av --exclude .venv --exclude node_modules --exclude staticfiles \
  --exclude .env --exclude media ./ bastian@IP_DEL_SERVIDOR:/srv/modas-laura/
```

En Arch/CachyOS instala los paquetes base con:

```bash
sudo pacman -S python postgresql nginx certbot certbot-nginx
sudo systemctl enable --now postgresql
```

### 3. Entorno virtual y dependencias

```bash
cd /srv/modas-laura
sudo -u modaslaura python -m venv .venv
sudo -u modaslaura .venv/bin/pip install -r requirements.txt
```

### 4. Base de datos PostgreSQL

Crea el usuario y la base en el servidor:

```bash
sudo -u postgres psql -c "CREATE ROLE modas_laura LOGIN PASSWORD 'CONTRASENA_SEGURA' CREATEDB;"
sudo -u postgres createdb -O modas_laura modas_laura
```

### 5. Archivo `.env`

Genera una clave secreta:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Crea `/srv/modas-laura/.env` con permisos `600`:

```bash
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=LA_CLAVE_GENERADA
DJANGO_ALLOWED_HOSTS=tudominio.cl,www.tudominio.cl
DJANGO_CSRF_TRUSTED_ORIGINS=https://tudominio.cl,https://www.tudominio.cl
DJANGO_BEHIND_PROXY=true
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SECURE_COOKIES=true
DJANGO_HSTS_SECONDS=0
DATABASE_URL=postgresql://modas_laura:CONTRASENA_SEGURA@127.0.0.1:5432/modas_laura
```

Deja `DJANGO_HSTS_SECONDS=0` hasta confirmar que HTTPS funciona. Después cámbialo
a `31536000`. Si necesitas probar sin redirección HTTPS, usa
`DJANGO_SECURE_SSL_REDIRECT=false` temporalmente.

```bash
sudo chown modaslaura:modaslaura /srv/modas-laura/.env
sudo chmod 600 /srv/modas-laura/.env
```

### 6. Migraciones y estáticos

```bash
cd /srv/modas-laura
sudo -u modaslaura .venv/bin/python manage.py migrate --noinput
sudo -u modaslaura .venv/bin/python manage.py collectstatic --noinput
sudo -u modaslaura .venv/bin/python manage.py check --deploy
```

### 7. Pasar los datos desde tu PC actual

En tu PC (origen):

```bash
pg_dump -Fc -h 127.0.0.1 -U modas_laura modas_laura > /tmp/modas_laura.dump
rsync -av --delete media/ bastian@IP_DEL_SERVIDOR:/srv/modas-laura/media/
scp /tmp/modas_laura.dump bastian@IP_DEL_SERVIDOR:/tmp/
```

En el servidor (destino), después de crear la base vacía:

```bash
sudo -u postgres dropdb modas_laura
sudo -u postgres createdb -O modas_laura modas_laura
sudo -u postgres pg_restore --no-owner -d modas_laura /tmp/modas_laura.dump
sudo -u modaslaura /srv/modas-laura/.venv/bin/python /srv/modas-laura/manage.py migrate --noinput
sudo chown -R modaslaura:modaslaura /srv/modas-laura/media
```

Si prefieres empezar con una base limpia, ejecuta solo las migraciones del
paso 6 y crea un superusuario:

```bash
sudo -u modaslaura .venv/bin/python manage.py createsuperuser
```

### 8. Gunicorn como servicio systemd

```bash
sudo cp /srv/modas-laura/deploy/modas-laura.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now modas-laura
sudo systemctl status modas-laura --no-pager
```

Ver logs:

```bash
sudo journalctl -u modas-laura -f
```

Gunicorn escucha en `127.0.0.1:8000`; solo Nginx debe ser accesible desde
internet.

---

## Opción A: VPS con Nginx + HTTPS

### 1. Instalar Nginx y Certbot

Ubuntu/Debian:

```bash
sudo apt update
sudo apt install nginx certbot python3-certbot-nginx
```

### 2. Obtener el certificado antes de activar HTTPS

Crea la carpeta para validaciones de Let's Encrypt y un Nginx temporal por
HTTP:

```bash
sudo mkdir -p /var/www/letsencrypt
sudo tee /etc/nginx/sites-available/modas-laura > /dev/null <<'EOF'
server {
    listen 80;
    listen [::]:80;
    server_name tudominio.cl www.tudominio.cl;

    location /.well-known/acme-challenge/ {
        root /var/www/letsencrypt;
    }

    location / {
        return 404;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/modas-laura /etc/nginx/sites-enabled/modas-laura
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

Pide el certificado (reemplaza dominio y correo):

```bash
sudo certbot certonly --webroot -w /var/www/letsencrypt \
  -d tudominio.cl -d www.tudominio.cl \
  --email tu-correo@ejemplo.cl --agree-tos --no-eff-email
```

### 3. Activar la configuración final

Edita `deploy/nginx-modas-laura.conf` y reemplaza `tudominio.cl` por tu dominio
en `server_name` y en las rutas de los certificados. Luego:

```bash
sudo cp /srv/modas-laura/deploy/nginx-modas-laura.conf /etc/nginx/sites-available/modas-laura
sudo ln -sf /etc/nginx/sites-available/modas-laura /etc/nginx/sites-enabled/modas-laura
sudo nginx -t && sudo systemctl reload nginx
```

Comprueba que `certbot renew --dry-run` funcione. Después activa HSTS en
`/srv/modas-laura/.env`:

```bash
DJANGO_HSTS_SECONDS=31536000
```

y reinicia:

```bash
sudo systemctl restart modas-laura
```

### 4. Firewall

Abre solo los puertos 80 y 443:

```bash
sudo ufw allow 'Nginx Full'
sudo ufw allow OpenSSH
sudo ufw enable
```

---

## Opción B: este PC con Cloudflare Tunnel

Requisitos: PC encendido y con internet; dominio agregado a Cloudflare
(nameservers cambiados en el registrador). No hace falta abrir puertos ni
Certbot.

### 1. Instalar Nginx y cloudflared

Arch/CachyOS:

```bash
sudo pacman -S nginx cloudflared
```

Ubuntu/Debian:

```bash
sudo apt install nginx
# Instala cloudflared desde https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
```

### 2. Nginx local

```bash
sudo cp /srv/modas-laura/deploy/nginx-modas-laura-tunnel.conf /etc/nginx/conf.d/modas-laura.conf
sudo nginx -t && sudo systemctl enable --now nginx
sudo systemctl reload nginx
```

Nginx escucha en `127.0.0.1:8080`, sirve `/static/` y `/media/`, y pasa el
resto a Gunicorn. Envía `X-Forwarded-Proto: https` porque Cloudflare termina el
HTTPS.

### 3. Crear el túnel

```bash
cloudflared tunnel login
cloudflared tunnel create modas-laura
```

Anota el **Tunnel ID** que muestra el comando y crea los registros DNS:

```bash
cloudflared tunnel route dns modas-laura tudominio.cl
cloudflared tunnel route dns modas-laura www.tudominio.cl
```

Copia las credenciales y la configuración:

```bash
sudo mkdir -p /etc/cloudflared
sudo cp ~/.cloudflared/TUNNEL_ID.json /etc/cloudflared/TUNNEL_ID.json
sudo cp /srv/modas-laura/deploy/cloudflared-config.yml /etc/cloudflared/config.yml
```

Edita `/etc/cloudflared/config.yml` y reemplaza `REEMPLAZA-CON-TU-TUNNEL-ID` y
`tudominio.cl` por los valores reales. Luego instala el servicio:

```bash
sudo cloudflared --config /etc/cloudflared/config.yml service install
sudo systemctl enable --now cloudflared
sudo systemctl status cloudflared --no-pager
```

Verifica que `https://tudominio.cl` cargue el sitio. En `.env` confirma:

```bash
DJANGO_ALLOWED_HOSTS=tudominio.cl,www.tudominio.cl
DJANGO_CSRF_TRUSTED_ORIGINS=https://tudominio.cl,https://www.tudominio.cl
DJANGO_BEHIND_PROXY=true
DJANGO_SECURE_SSL_REDIRECT=true
```

y reinicia `sudo systemctl restart modas-laura`.

> Con esta opción el sitio solo está disponible mientras el PC esté encendido.
> Si el PC se apaga o cambia de red, el dominio deja de responder.

---

## Verificación final

```bash
sudo systemctl status modas-laura postgresql nginx
curl -I https://tudominio.cl/
curl -I https://tudominio.cl/static/css/estilos.css
curl -I https://tudominio.cl/media/
curl -s https://tudominio.cl/robots.txt
curl -s https://tudominio.cl/sitemap.xml | head
```

Deben responder `200` (o redirección correcta a HTTPS) y el sitemap debe usar
`https://tudominio.cl`.

## Google Search Console

1. Verifica el dominio en <https://search.google.com/search-console> con un
   registro DNS TXT.
2. En **Sitemaps**, envía `https://tudominio.cl/sitemap.xml`.
3. En **Inspección de URL**, solicita la indexación de `/`, `/catalogo/` y
   `/nuestra-tienda/`.
4. Crea o reclama la ficha de **Modas Laura** en Google Business Profile con la
   dirección, horarios, teléfono y enlace al nuevo dominio.

## Copias de seguridad

Base de datos:

```bash
pg_dump -Fc -h 127.0.0.1 -U modas_laura modas_laura > /var/backups/modas_laura_$(date +%F).dump
```

Fotos:

```bash
tar -czf /var/backups/modas_laura_media_$(date +%F).tar.gz -C /srv/modas-laura media
```

Guarda los respaldos fuera del servidor y programa una tarea periódica (cron o
systemd timer). Cambia la contraseña del administrador antes de publicar.
