"""Invoices app."""
from django.apps import AppConfig

class InvoicesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mcms.apps.invoices'
    verbose_name = 'Invoices'
