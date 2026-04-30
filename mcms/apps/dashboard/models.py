"""Dashboard models."""
from django.db import models
from mcms.apps.core.models import BaseModel

class Dashboard(BaseModel):
    user_id = models.IntegerField()
    title = models.CharField(max_length=255)
    class Meta:
        ordering = ['-created_at']
