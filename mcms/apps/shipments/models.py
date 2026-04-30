"""Shipments models."""
from django.db import models
from mcms.apps.core.models import BaseModel

class Shipment(BaseModel):
    reference = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, default='pending')
    class Meta:
        ordering = ['-created_at']
