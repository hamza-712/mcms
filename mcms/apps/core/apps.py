"""
Core app configuration.
Houses core functionality, base models, and utilities for the MCMS project.
"""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mcms.apps.core'
    verbose_name = 'Core'
