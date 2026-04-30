"""Inquiries and customer booking request models."""

from django.db import models
from django.conf import settings
from mcms.apps.core.models import BaseModel


class Inquiry(BaseModel):
    """Inquiry or complaint submitted by a customer."""

    class Category(models.TextChoices):
        INQUIRY = 'INQUIRY', 'General Inquiry'
        COMPLAINT = 'COMPLAINT', 'Complaint'
        OTHER = 'OTHER', 'Other'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'

    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='inquiries',
    )
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.INQUIRY)
    subject = models.CharField(max_length=255)
    message = models.TextField()
    reference_no = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    staff_notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.get_category_display()} — {self.subject}"

    class Meta:
        ordering = ['-created_at']


class BookingRequest(BaseModel):
    """Customer-submitted order booking request (digitized physical form)."""

    ITEM_CHOICES = [
        ('clothes', 'Clothes / Garments'),
        ('shoes', 'Shoes / Footwear'),
        ('toys', 'Toys / Games'),
        ('electronics', 'Electronics'),
        ('perfume', 'Perfume / Fragrance'),
        ('eatables', 'Eatables / Food'),
        ('books', 'Books / Documents'),
        ('household', 'Household Items'),
        ('other', 'Other'),
    ]

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        PROCESSING = 'PROCESSING', 'Processing'
        CONVERTED = 'CONVERTED', 'Converted to Invoice'
        REJECTED = 'REJECTED', 'Rejected'

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='booking_requests',
    )

    # Sender
    sender_name = models.CharField(max_length=255)
    sender_mobile = models.CharField(max_length=20, blank=True)
    sender_email = models.EmailField(blank=True)
    sender_address = models.TextField(blank=True)
    sender_postcode = models.CharField(max_length=10, blank=True)

    # Receiver
    receiver_name = models.CharField(max_length=255)
    receiver_company = models.CharField(max_length=255, blank=True)
    receiver_mobile = models.CharField(max_length=20, blank=True)
    receiver_email = models.EmailField(blank=True)
    receiver_country = models.CharField(max_length=100, default='Pakistan')
    receiver_city = models.CharField(max_length=100, blank=True)
    receiver_address = models.TextField(blank=True)
    receiver_postcode = models.CharField(max_length=20, blank=True)

    # Items (comma-separated selected categories)
    item_types = models.CharField(max_length=500, blank=True)
    item_description = models.TextField(blank=True)
    item_quantity = models.PositiveIntegerField(default=1)
    item_weight = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    dim_l = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    dim_w = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    dim_h = models.DecimalField(max_digits=7, decimal_places=2, default=0)

    marketing_consent = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    staff_notes = models.TextField(blank=True)
    invoice = models.ForeignKey(
        'invoices.Invoice',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='booking_requests',
    )

    def get_item_types_list(self):
        return [t.strip() for t in self.item_types.split(',') if t.strip()]

    def __str__(self):
        return f"Booking #{self.pk} — {self.sender_name} → {self.receiver_name}"

    class Meta:
        ordering = ['-created_at']
