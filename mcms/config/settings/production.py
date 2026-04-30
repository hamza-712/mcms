"""
Django production settings for MCMS project.
Hardened settings for secure production deployment on Ubuntu Server 24.04 LTS.
"""

import os
from .base import *

# Security settings - hardened for production
DEBUG = False
SECRET_KEY = os.getenv('SECRET_KEY', 'change-me-in-production')
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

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
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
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
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', '').split(',') if os.getenv('CORS_ALLOWED_ORIGINS') else []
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
