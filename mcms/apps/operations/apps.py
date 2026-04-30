"""Operations app — jobs, clients, contracts, payroll, financial ledger."""
from django.apps import AppConfig


class OperationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mcms.apps.operations'
    verbose_name = 'Operations'
