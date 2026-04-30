"""Invoice models."""

from decimal import Decimal
from django.db import models
from django.db.models import Sum
from django.conf import settings
from mcms.apps.core.models import BaseModel


class Invoice(BaseModel):
    """Courier invoice / booking record."""

    class ParcelBy(models.TextChoices):
        SEA = 'SEA', 'Sea'
        AIR = 'AIR', 'Air'

    class PaidBy(models.TextChoices):
        NOT_PAID = 'NOT_PAID', 'Not Paid'
        CASH = 'CASH', 'Cash'
        CARD = 'CARD', 'Card'
        BANK = 'BANK', 'Bank Transfer'

    class Destination(models.TextChoices):
        PAKISTAN = 'PAKISTAN', 'Pakistan'
        OTHER = 'OTHER', 'Other'

    class Currency(models.TextChoices):
        GBP = 'GBP', '£ GBP'
        USD = 'USD', '$ USD'
        PKR = 'PKR', '₨ PKR'

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ISSUED = 'ISSUED', 'Issued'
        CANCELLED = 'CANCELLED', 'Cancelled'

    # Identity
    invoice_number = models.PositiveIntegerField(unique=True, editable=False)
    invoice_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ISSUED)

    # Routing
    destination = models.CharField(
        max_length=20, choices=Destination.choices, default=Destination.PAKISTAN
    )
    parcel_by = models.CharField(max_length=10, choices=ParcelBy.choices, default=ParcelBy.SEA)
    reference_no = models.CharField(max_length=100, blank=True)

    # Dimensions & boxes
    dim_l = models.DecimalField(max_digits=7, decimal_places=2, default=35)
    dim_h = models.DecimalField(max_digits=7, decimal_places=2, default=35)
    dim_w = models.DecimalField(max_digits=7, decimal_places=2, default=35)
    total_boxes = models.PositiveIntegerField(default=1)

    # Weight & rates
    weight_non_elec = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    rate_non_elec = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    weight_elec = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    rate_elec = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    box_weight = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    rate_box = models.DecimalField(max_digits=7, decimal_places=2, default=0)

    # Charges
    box_charge = models.DecimalField(max_digits=8, decimal_places=2, default=3)
    other_charge = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    custom_duty = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    # Payment
    paid_by = models.CharField(max_length=20, choices=PaidBy.choices, default=PaidBy.NOT_PAID)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    parcel_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    parcel_currency = models.CharField(max_length=5, choices=Currency.choices, default=Currency.GBP)

    # Flags
    is_fragile = models.BooleanField(default=False)
    is_online_order = models.BooleanField(default=False)

    # Relationships
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.PROTECT,
        related_name='invoices',
    )
    consignee = models.ForeignKey(
        'customers.Consignee',
        on_delete=models.PROTECT,
        related_name='invoices',
    )

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            last = Invoice.objects.order_by('-invoice_number').first()
            self.invoice_number = (last.invoice_number + 1) if last else 1000
        super().save(*args, **kwargs)

    @property
    def total_kgs(self):
        return (self.weight_non_elec or 0) + (self.weight_elec or 0) + (self.box_weight or 0)

    @property
    def total_amount(self):
        non_elec_amt = (self.weight_non_elec or 0) * (self.rate_non_elec or 0)
        elec_amt = (self.weight_elec or 0) * (self.rate_elec or 0)
        box_wgt_amt = (self.box_weight or 0) * (self.rate_box or 0)
        return (
            non_elec_amt + elec_amt + box_wgt_amt
            + (self.box_charge or 0)
            + (self.other_charge or 0)
            - (self.discount or 0)
        )

    def __str__(self):
        return f"INV-{self.invoice_number}"

    class Meta:
        ordering = ['-invoice_date', '-invoice_number']


class InvoiceItem(models.Model):
    """Individual item line within an invoice."""

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        self.total_amount = (self.quantity or 0) * (self.unit_price or 0)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.description} x{self.quantity}"

    class Meta:
        ordering = ['id']


# ---------------------------------------------------------------------------
# Custom Invoice
# ---------------------------------------------------------------------------

class CustomInvoice(BaseModel):
    """General-purpose invoice with from/to banking details and line items."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SENT = 'sent', 'Sent'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'

    class CompanyType(models.TextChoices):
        BUSINESS = 'business', 'Business'
        INDIVIDUAL = 'individual', 'Individual'
        SOLE_TRADER = 'sole_trader', 'Sole Trader'

    # Identity
    invoice_number = models.CharField(max_length=20, unique=True, editable=False)
    invoice_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    due_date_enabled = models.BooleanField(default=False, verbose_name='Enable Due Date')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    # FROM (sender / our company)
    from_company_name = models.CharField(max_length=200, verbose_name='From: Company Name')
    from_company_type = models.CharField(
        max_length=20, choices=CompanyType.choices, default=CompanyType.BUSINESS,
        verbose_name='From: Company Type'
    )
    from_account_no = models.CharField(max_length=20, blank=True, verbose_name='From: Account No.')
    from_sort_code = models.CharField(max_length=10, blank=True, verbose_name='From: Sort Code')
    from_address = models.TextField(blank=True, verbose_name='From: Address')

    # TO (recipient / client)
    to_company_name = models.CharField(max_length=200, verbose_name='To: Company / Name')
    to_company_type = models.CharField(
        max_length=20, choices=CompanyType.choices, default=CompanyType.BUSINESS,
        verbose_name='To: Company Type'
    )
    to_account_no = models.CharField(max_length=20, blank=True, verbose_name='To: Account No.')
    to_sort_code = models.CharField(max_length=10, blank=True, verbose_name='To: Sort Code')
    to_address = models.TextField(blank=True, verbose_name='To: Address')

    # Content
    description = models.TextField(blank=True, help_text='General description / reference for this invoice')
    vat_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('20.00'),
        help_text='VAT percentage (0 for no VAT)'
    )
    notes = models.TextField(blank=True, help_text='Payment terms, bank details, or any other notes')

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            last = CustomInvoice.objects.order_by('-pk').first()
            seq = (last.pk + 1) if last else 1
            self.invoice_number = f'CINV-{seq:04d}'
        super().save(*args, **kwargs)

    @property
    def subtotal(self):
        return sum(
            (item.quantity * item.unit_price for item in self.items.all()),
            Decimal('0')
        )

    @property
    def vat_amount(self):
        return (self.subtotal * self.vat_rate / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def grand_total(self):
        return self.subtotal + self.vat_amount

    def __str__(self):
        return self.invoice_number

    class Meta:
        ordering = ['-invoice_date', '-pk']
        verbose_name = 'Custom Invoice'


class CustomInvoiceItem(models.Model):
    """Line item within a custom invoice."""

    invoice = models.ForeignKey(CustomInvoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    @property
    def line_total(self):
        return (self.quantity * self.unit_price).quantize(Decimal('0.01'))

    def __str__(self):
        return self.description

    class Meta:
        ordering = ['id']
