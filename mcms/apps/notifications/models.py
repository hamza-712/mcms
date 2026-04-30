"""Notifications models."""
from django.db import models
from mcms.apps.core.models import BaseModel

class Notification(BaseModel):
    user_id = models.IntegerField()
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    class Meta:
        ordering = ['-created_at']
