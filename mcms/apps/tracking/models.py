"""Tracking models."""
from django.db import models
from mcms.apps.core.models import BaseModel

class TrackingEvent(BaseModel):
    shipment_id = models.CharField(max_length=100)
    event_type = models.CharField(max_length=50)
    location = models.CharField(max_length=255)
    class Meta:
        ordering = ['-created_at']
