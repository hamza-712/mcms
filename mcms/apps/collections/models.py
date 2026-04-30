"""Collections models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Collection(BaseModel):
    """Collection entity."""
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, default='active')

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']
