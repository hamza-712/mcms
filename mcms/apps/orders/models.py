"""Orders models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Order(BaseModel):
    """Order entity."""
    order_number = models.CharField(max_length=100, unique=True)
    customer_name = models.CharField(max_length=255)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=[('pending', 'Pending'), ('confirmed', 'Confirmed'), ('shipped', 'Shipped'), ('delivered', 'Delivered'), ('cancelled', 'Cancelled')])

    def __str__(self):
        return self.order_number

    class Meta:
        ordering = ['-created_at']
