"""Catalog models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Item(BaseModel):
    """Catalog item — used for courier item descriptions."""

    name = models.CharField(max_length=255, unique=True)
    default_unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
