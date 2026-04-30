"""Customer and Consignee models."""

from django.db import models
from mcms.apps.core.models import BaseModel


class Customer(BaseModel):
    """Sender / UK-side customer."""

    class Country(models.TextChoices):
        UK = 'UK', 'United Kingdom'
        OTHER = 'OTHER', 'Other'

    name = models.CharField(max_length=255)
    postcode = models.CharField(max_length=10, blank=True)
    house_no = models.CharField(max_length=50, blank=True)
    street_name = models.CharField(max_length=255, blank=True)
    town = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=10, choices=Country.choices, default=Country.UK)
    mobile = models.CharField(max_length=20, blank=True)
    home_tel = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    last_transaction = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.name

    @property
    def full_address(self):
        parts = [self.house_no, self.street_name, self.town, self.postcode]
        return ', '.join(p for p in parts if p)

    class Meta:
        ordering = ['name']


class Consignee(BaseModel):
    """Receiver / Pakistan-side consignee."""

    class Destination(models.TextChoices):
        PAKISTAN = 'PAKISTAN', 'Pakistan'
        OTHER = 'OTHER', 'Other'

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consignees',
    )
    name = models.CharField(max_length=255)
    state = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    taluka = models.CharField(max_length=100, blank=True)
    town_village = models.CharField(max_length=100, blank=True)
    pin_code = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    destination = models.CharField(
        max_length=20, choices=Destination.choices, default=Destination.PAKISTAN
    )
    mobile = models.CharField(max_length=20, blank=True)
    home_tel = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.destination})"

    class Meta:
        ordering = ['name']
