"""Contacts Directory models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Contact(BaseModel):
    """External contact — supplier, authority, partner, etc."""

    class Category(models.TextChoices):
        SUPPLIER = 'supplier', 'Supplier'
        AUTHORITY = 'authority', 'Government / Authority'
        PARTNER = 'partner', 'Business Partner'
        COUNCIL = 'council', 'Council / Local Authority'
        INSURANCE = 'insurance', 'Insurance'
        MAINTENANCE = 'maintenance', 'Vehicle Maintenance'
        SOLICITOR = 'solicitor', 'Solicitor / Legal'
        ACCOUNTANT = 'accountant', 'Accountant'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    position = models.CharField(max_length=100, blank=True)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER
    )
    location = models.CharField(max_length=200, blank=True, help_text='City or area')
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    phone_alt = models.CharField(max_length=30, blank=True, verbose_name='Alt. Phone')
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    is_favourite = models.BooleanField(default=False, verbose_name='Favourite')

    class Meta:
        ordering = ['name']
        verbose_name = 'Contact'
        verbose_name_plural = 'Contacts'

    def __str__(self):
        parts = [self.name]
        if self.company:
            parts.append(self.company)
        return ' — '.join(parts)
