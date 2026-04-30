"""
Django development settings for MCMS project.
Overrides base settings for local development environment.
"""

import os
from .base import *

# Security settings - relaxed for development
DEBUG = True
SECRET_KEY = 'django-insecure-dev-key-change-in-production'
ALLOWED_HOSTS = ['*']

# Database - use PostgreSQL if DATABASE_URL is set, else SQLite
if os.getenv('DATABASE_URL'):
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.config(default=os.getenv('DATABASE_URL'), conn_max_age=600)
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# CORS - allow all for development
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://localhost:8000',
    'http://127.0.0.1:3000',
    'http://127.0.0.1:8000',
]

# Email backend for development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Disable security middleware for development
MIDDLEWARE = [m for m in MIDDLEWARE if m != 'django.middleware.security.SecurityMiddleware']

# Session security - relaxed for development
SESSION_COOKIE_SECURE = False
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = False

# Cache - use in-memory cache for development
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}

# Sessions - use database backend so sessions are shared across gunicorn workers
# (LocMemCache is per-process; with 4 workers login would break between requests)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# Logging - more verbose for development
LOGGING['loggers']['django']['level'] = 'DEBUG'
LOGGING['loggers']['celery']['level'] = 'DEBUG'

# Development tools
INSTALLED_APPS += [
    'debug_toolbar',
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware',
]

INTERNAL_IPS = ['127.0.0.1', 'localhost']

# Celery - use eager execution in development (synchronous tasks)
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Feature flags - enable all for development
FEATURE_FLAGS = {
    'GPS_TRACKING': True,
    'SMS_NOTIFICATIONS': True,
    'WHATSAPP_NOTIFICATIONS': True,
}

# Template settings
TEMPLATES[0]['OPTIONS']['context_processors'] += [
    'django.template.context_processors.request',
]

# REST Framework - add browsable API for development
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
)

# Django Extensions
SHELL_PLUS_PRINT_SQL = False

# Static files - must match nginx volume path (/app/static) so collectstatic works
# Inherits STATIC_ROOT = BASE_DIR / 'static' from base.py
