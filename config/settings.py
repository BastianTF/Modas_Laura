"""
Django settings for the Modas Laura project.

Values that change between environments are read from environment variables.
For production, see README.md (security checklist).
"""

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

# Paths where Django stores uploaded product photos.
MEDIA_ROOT = BASE_DIR / 'media'
STATIC_ROOT = BASE_DIR / 'staticfiles'


def load_env_file(path):
    """Load simple KEY=value pairs from a local .env file, if it exists.

    Real environment variables always take precedence.
    """
    if not path.exists():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        if key:
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


load_env_file(BASE_DIR / '.env')


def env_bool(name, default=False):
    """Read a boolean environment variable ("1", "true", "yes", "on")."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def env_list(name, default=''):
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


def postgresql_database_from_url(database_url):
    """Build Django PostgreSQL settings from a DATABASE_URL."""
    parsed = urlparse(database_url)
    if parsed.scheme not in {'postgres', 'postgresql'}:
        raise ImproperlyConfigured(
            'DATABASE_URL must use the postgres:// or postgresql:// scheme.',
        )

    database = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': unquote(parsed.path.lstrip('/')),
        'USER': unquote(parsed.username or ''),
        'PASSWORD': unquote(parsed.password or ''),
        'HOST': parsed.hostname or '',
        'PORT': str(parsed.port or ''),
    }

    query = parse_qs(parsed.query)
    if 'sslmode' in query:
        database['OPTIONS'] = {'sslmode': query['sslmode'][0]}

    return database


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------

ON_VERCEL = bool(os.environ.get('VERCEL'))

DEBUG = env_bool('DJANGO_DEBUG', not ON_VERCEL)

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if DEBUG:
        # Development-only key. Never use it with DEBUG=False.
        SECRET_KEY = 'django-insecure-dev-only--f7bf^8p2kp*f4_agdwyy6prz_3)3ag(04%5_(q&#qfbg^)zid'
    else:
        raise ImproperlyConfigured(
            'Define DJANGO_SECRET_KEY before running with DJANGO_DEBUG=false.',
        )

ALLOWED_HOSTS = env_list(
    'DJANGO_ALLOWED_HOSTS',
    'localhost,127.0.0.1,[::1],testserver',
)

CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

if ON_VERCEL:
    # Allow the generated deployment domains (production and previews).
    for host_var in ('VERCEL_URL', 'VERCEL_BRANCH_URL', 'VERCEL_PROJECT_PRODUCTION_URL'):
        host = os.environ.get(host_var, '').strip()
        if host and host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)
        origin = f'https://{host}'
        if host and origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)
    if '.vercel.app' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append('.vercel.app')
    if 'https://*.vercel.app' not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append('https://*.vercel.app')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'catalogo',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'config.middleware.SecurityHeadersMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'config.middleware.AdminLoginThrottleMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# ---------------------------------------------------------------------------
# Database (PostgreSQL)
# ---------------------------------------------------------------------------

DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()

if not DATABASE_URL:
    raise ImproperlyConfigured(
        'Define DATABASE_URL con la conexión a PostgreSQL, por ejemplo: '
        'postgresql://usuario:password@127.0.0.1:5432/modas_laura',
    )

DATABASES = {
    'default': postgresql_database_from_url(DATABASE_URL),
}


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 10},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Brute-force protection for the admin login (see config/middleware.py).
ADMIN_LOGIN_MAX_ATTEMPTS = int(os.environ.get('ADMIN_LOGIN_MAX_ATTEMPTS', '5'))
ADMIN_LOGIN_LOCKOUT_SECONDS = int(os.environ.get('ADMIN_LOGIN_LOCKOUT_SECONDS', '900'))
ADMIN_LOGIN_WINDOW_SECONDS = int(os.environ.get('ADMIN_LOGIN_WINDOW_SECONDS', '900'))


# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Static and media files
# ---------------------------------------------------------------------------

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'

# Product photos: local filesystem by default. On Vercel (read-only filesystem),
# configure an S3-compatible bucket such as Cloudflare R2 or AWS S3 so uploads
# made from the admin persist.
_media_bucket = os.environ.get('AWS_STORAGE_BUCKET_NAME', '').strip()
if _media_bucket:
    _s3_options = {
        'bucket_name': _media_bucket,
        'region_name': os.environ.get('AWS_S3_REGION_NAME', 'auto').strip() or 'auto',
        'endpoint_url': os.environ.get('AWS_S3_ENDPOINT_URL', '').strip() or None,
        'custom_domain': os.environ.get('AWS_S3_CUSTOM_DOMAIN', '').strip() or None,
        'access_key': os.environ.get('AWS_ACCESS_KEY_ID', '').strip() or None,
        'secret_key': os.environ.get('AWS_SECRET_ACCESS_KEY', '').strip() or None,
        'default_acl': None,
        'querystring_auth': False,
        'file_overwrite': False,
    }
    STORAGES = {
        'default': {
            'BACKEND': 'storages.backends.s3.S3Storage',
            'OPTIONS': {key: value for key, value in _s3_options.items() if value is not None},
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

# Vercel (and Nginx/Traefik) act as a trusted reverse proxy setting
# X-Forwarded-Proto. Enable it automatically on Vercel.
if env_bool('DJANGO_BEHIND_PROXY', ON_VERCEL):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', ON_VERCEL)
SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_HSTS_SECONDS', '0'))
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
SECURE_HSTS_PRELOAD = SECURE_HSTS_SECONDS > 0

SESSION_COOKIE_SECURE = env_bool('DJANGO_SECURE_COOKIES', not DEBUG)
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 60 * 60 * 8
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
X_FRAME_OPTIONS = 'DENY'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

# Limit request and upload size to reduce abuse and memory pressure.
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 2000
DATA_UPLOAD_MAX_NUMBER_FILES = 20

# Cache used by the admin login throttle.
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'modas-laura',
    }
}


# ---------------------------------------------------------------------------
# Store information
# ---------------------------------------------------------------------------

TIENDA_NOMBRE = 'Modas Laura'
TIENDA_WHATSAPP = '56940917165'
TIENDA_DIRECCION = 'Calle Concepción 735, Lago Ranco'
TIENDA_MAPS_URL = 'https://maps.app.goo.gl/ArWqAe4dGVA5pk7D8'
TIENDA_HORARIO_SEMANA = 'Lunes a sábado: 09:30 a 19:00 hrs.'
TIENDA_HORARIO_DOMINGO = 'Domingo: 12:00 a 19:00 hrs.'


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

# Django 6.1 uses MAILERS instead of the deprecated EMAIL_* settings.
_email_backend = os.environ.get(
    'DJANGO_EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend'
    if DEBUG
    else 'django.core.mail.backends.smtp.EmailBackend',
)
MAILERS = {
    'default': {
        'BACKEND': _email_backend,
    },
}
if 'smtp' in _email_backend:
    MAILERS['default']['OPTIONS'] = {
        'host': os.environ.get('DJANGO_EMAIL_HOST', 'localhost'),
        'port': int(os.environ.get('DJANGO_EMAIL_PORT', '587')),
        'username': os.environ.get('DJANGO_EMAIL_HOST_USER', ''),
        'password': os.environ.get('DJANGO_EMAIL_HOST_PASSWORD', ''),
        'use_tls': env_bool('DJANGO_EMAIL_USE_TLS', True),
    }

DEFAULT_FROM_EMAIL = os.environ.get(
    'DJANGO_DEFAULT_FROM_EMAIL',
    'Modas Laura <no-reply@localhost>',
)
