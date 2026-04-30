"""Fleet app."""
from django.apps import AppConfig

class FleetConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mcms.apps.fleet'

    def ready(self):
        import mcms.apps.fleet.signals  # noqa: F401 — registers all signal handlers
