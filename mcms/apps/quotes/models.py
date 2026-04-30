"""Quotes models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Quote(BaseModel):
    """Quote entity."""
    reference = models.CharField(max_length=100, unique=True)
    customer_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=[('draft', 'Draft'), ('sent', 'Sent'), ('accepted', 'Accepted'), ('rejected', 'Rejected')])

    def __str__(self):
        return self.reference

    class Meta:
        ordering = ['-created_at']
