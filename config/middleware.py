"""Security middleware for Modas Laura.

Two responsibilities:

1. Send defensive HTTP headers (CSP, Referrer-Policy, Permissions-Policy, ...)
   for the public storefront.
2. Slow down brute-force attempts against the Django admin login by locking an
   IP address and/or username after repeated failures.

The login throttle uses Django's cache. The default LocMemCache is enough for a
single-process deployment; configure a shared cache (Redis/Memcached) when the
site runs with several workers (see README.md).
"""

import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

ADMIN_LOGIN_PATH = '/admin/login/'


def _client_ip(request):
    """Return the client IP as seen by the application server.

    We intentionally do not trust X-Forwarded-For here: unless the app is behind
    a proxy that overwrites that header, it can be spoofed by the client.
    """
    return request.META.get('REMOTE_ADDR', 'desconocida')


def _key(kind, value):
    digest = hashlib.sha256(value.encode('utf-8', 'replace')).hexdigest()[:32]
    return f'admin-login:{kind}:{digest}'


class SecurityHeadersMiddleware:
    """Attach modern security headers to every public response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', settings.SECURE_REFERRER_POLICY)
        response.headers.setdefault(
            'Permissions-Policy',
            'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
        )
        response.headers.setdefault('X-Permitted-Cross-Domain-Policies', 'none')
        response.headers.setdefault('Cross-Origin-Opener-Policy', 'same-origin')

        # The Django admin uses inline scripts/styles and third-party tooling,
        # so it is intentionally excluded from the strict storefront CSP.
        if not request.path.startswith('/admin/'):
            response.headers.setdefault(
                'Content-Security-Policy',
                self._content_security_policy(),
            )

        return response

    @staticmethod
    def _content_security_policy():
        directives = [
            "default-src 'self'",
            "img-src 'self' data:",
            "style-src 'self' 'unsafe-inline'",
            "script-src 'self'",
            "font-src 'self'",
            "connect-src 'self'",
            "media-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'none'",
        ]
        if settings.SESSION_COOKIE_SECURE:
            directives.append('upgrade-insecure-requests')
        return '; '.join(directives) + ';'


class AdminLoginThrottleMiddleware:
    """Lock the admin login after N failed attempts per IP and username."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path != ADMIN_LOGIN_PATH or request.method != 'POST':
            return self.get_response(request)

        ip = _client_ip(request)
        username = (request.POST.get('username') or '').strip().casefold()
        ip_key = _key('ip', ip)
        user_key = _key('user', username) if username else None

        if self._is_locked(ip_key) or (user_key and self._is_locked(user_key)):
            return self._locked_response()

        response = self.get_response(request)

        if response.status_code == 302:
            # Successful login: clear failure counters.
            cache.delete(ip_key)
            if user_key:
                cache.delete(user_key)
        elif response.status_code == 200:
            # Django re-renders the form with an error on invalid credentials.
            self._register_failure(ip_key)
            if user_key:
                self._register_failure(user_key)

        return response

    @staticmethod
    def _is_locked(key):
        return cache.get(f'lock:{key}', False)

    def _register_failure(self, key):
        attempts_key = f'attempts:{key}'
        attempts = cache.get(attempts_key, 0) + 1
        cache.set(attempts_key, attempts, settings.ADMIN_LOGIN_WINDOW_SECONDS)

        if attempts >= settings.ADMIN_LOGIN_MAX_ATTEMPTS:
            cache.set(f'lock:{key}', True, settings.ADMIN_LOGIN_LOCKOUT_SECONDS)
            cache.delete(attempts_key)

    @staticmethod
    def _locked_response():
        minutes = max(1, settings.ADMIN_LOGIN_LOCKOUT_SECONDS // 60)
        retry_after = max(60, int(settings.ADMIN_LOGIN_LOCKOUT_SECONDS))
        response = HttpResponse(
            '<!doctype html><html lang="es"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Acceso bloqueado | Modas Laura</title>'
            '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;'
            'background:#20130f;color:#fff8ee;font-family:system-ui,sans-serif;'
            'text-align:center;padding:24px}main{max-width:520px}h1{font-size:1.6rem}'
            'p{color:#d9c7b8;line-height:1.7}a{color:#f5c77d}</style>'
            '<main><h1>Demasiados intentos de acceso</h1>'
            f'<p>Por seguridad, el acceso se bloqueó temporalmente. '
            f'Vuelve a intentarlo en {minutes} minutos.</p>'
            '<p><a href="/">Volver a la tienda</a></p></main></html>',
            status=429,
            content_type='text/html; charset=utf-8',
        )
        response.headers['Retry-After'] = str(retry_after)
        return response
