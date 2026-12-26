"""Configuración de Gunicorn para Modas Laura en producción."""

import os

bind = os.environ.get('GUNICORN_BIND', '127.0.0.1:8000')
workers = int(os.environ.get('GUNICORN_WORKERS', '2'))
threads = int(os.environ.get('GUNICORN_THREADS', '2'))
worker_class = 'gthread'
timeout = int(os.environ.get('GUNICORN_TIMEOUT', '30'))
graceful_timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 100

# Gunicorn solo debe confiar en cabeceras del proxy local (Nginx).
forwarded_allow_ips = '127.0.0.1'

accesslog = '-'
errorlog = '-'
capture_output = True
