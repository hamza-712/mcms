"""
Django production settings for MCMS project.
Hardened settings for secure production deployment on Ubuntu Server 24.04 LTS.
"""

import os
from .base import *

# Security settings - hardened for production
DEBUG = False
SECRET_KEY = os.getenv('SECRET_KEY', 'change-me-in-production')
ALLOWED_HOSTS = [host.strip() for host in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if origin.strip()]

# Database - PostgreSQL required in production
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'mcms_db'),
        'USER': os.getenv('DB_USER', 'mcms_user'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST', 'db'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'CONN_MAX_AGE': 600,  # Connection pooling
        'ATOMIC_REQUESTS': False,
    }
}

# Security headers
# TLS is terminated at nginx; this header lets Django know the original
# request was HTTPS so it does not trigger an infinite redirect loop and so
# that secure cookies are sent. nginx must set: proxy_set_header X-Forwarded-Proto https
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'True') == 'True'

# HSTS defaults OFF. With a self-signed cert (or access by bare IP on a LAN)
# a long HSTS policy can lock browsers out if the cert changes, and browsers
# ignore HSTS for IP hosts anyway. Raise this once a real CA-signed cert with
# a stable hostname is in place (e.g. 31536000 for 1 year).
SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '0'))
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
SECURE_HSTS_PRELOAD = False
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_SECURITY_POLICY = {
    'default-src': ("'self'",),
    'script-src': ("'self'", "cdn.jsdelivr.net"),
    'style-src': ("'self'", "cdn.jsdelivr.net", "'unsafe-inline'"),
    'img-src': ("'self'", "data:", "https:"),
    'font-src': ("'self'", "data:", "cdn.jsdelivr.net"),
    'connect-src': ("'self'",),
    'frame-ancestors': ("'none'",),
}

# CORS - restrict to specific origins
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in os.getenv('CORS_ALLOWED_ORIGINS', '').split(',') if origin.strip()]
CORS_ALLOW_CREDENTIALS = True

# Session security - hardened for production
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
SESSION_COOKIE_AGE = 3600  # 1 hour
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Strict'

# Cache - use Redis for production
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://redis:6379/0'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'CONNECTION_POOL_KWARGS': {
                'max_connections': 50,
                'retry_on_timeout': True,
            },
            'SOCKET_CONNECT_TIMEOUT': 5,
            'SOCKET_TIMEOUT': 5,
        }
    }
}

# Email backend - use SMTP in production
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@example.com')

# Logging - production level
LOGGING['loggers']['django']['level'] = 'WARNING'
LOGGING['loggers']['celery']['level'] = 'WARNING'

# Static files - collected in Docker build
STATIC_URL = '/static/'
STATIC_ROOT = '/app/static'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = '/app/media'

# Remove debug toolbar and extensions
INSTALLED_APPS = [app for app in INSTALLED_APPS if app not in ['debug_toolbar', 'django_extensions']]
MIDDLEWARE = [m for m in MIDDLEWARE if 'debug_toolbar' not in m]

# Celery - normal async execution in production
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = False

# REST Framework - only JSON in production
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (
    'rest_framework.renderers.JSONRenderer',
)

# Celery Broker and Result Backend
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/1')

# Require password reset on first login
REQUIRE_PASSWORD_CHANGE_ON_FIRST_LOGIN = True

# IP whitelist for admin panel (optional, set via environment variable)
ADMIN_IP_WHITELIST = os.getenv('ADMIN_IP_WHITELIST', '').split(',') if os.getenv('ADMIN_IP_WHITELIST') else []

# Feature flags - disable experimental features in production
FEATURE_FLAGS = {
    'GPS_TRACKING': False,  # Enable only when tested thoroughly
    'SMS_NOTIFICATIONS': False,  # Requires Twilio setup
    'WHATSAPP_NOTIFICATIONS': False,  # Requires Twilio setup
}

# Data retention policy
DATA_RETENTION_DAYS = 365  # Keep data for 1 year

# Backup settings
BACKUP_ENABLED = True
BACKUP_DAILY_TIME = os.getenv('BACKUP_DAILY_TIME', '02:00')  # 2 AM

# Cloudflare Tunnel configuration
CLOUDFLARE_TUNNEL_ENABLED = True
CLOUDFLARE_TUNNEL_HOSTNAME = os.getenv('CLOUDFLARE_TUNNEL_HOSTNAME', '')

print("⚠️  Running in PRODUCTION mode. Ensure all environment variables are properly set.")
