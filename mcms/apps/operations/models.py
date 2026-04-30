"""
Operations models — the financial/operational core of Meezan Logistics.

Hierarchy:
  Client → ClientContract → Job
  Job drives payroll (PayPeriod / PayPeriodEntry) and ledger.

Key scenarios handled:
  1. Meezan provides 2-man delivery service → client pays Meezan.
     Van can be Meezan's own or hired from client/third-party.
  2. Client hires Meezan's van → client pays Meezan van hire fee.
     Driver may belong to client; wages NOT paid by Meezan but
     vehicle compliance records (checks, fines, handover) still maintained.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
from mcms.apps.core.models import BaseModel


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class Client(BaseModel):
    """An external company Meezan works with (Express, DX Network, etc.)."""

    name        = models.CharField(max_length=200)
    code        = models.CharField(max_length=30, unique=True,
                                   help_text='Short identifier, e.g. EXPRESS, DX')
    address     = models.TextField(blank=True)
    contact_name  = models.CharField(max_length=100, blank=True)
    contact_phone = models.CharField(max_length=50, blank=True)
    contact_email = models.EmailField(blank=True)
    vat_registered = models.BooleanField(default=True)
    vat_number     = models.CharField(max_length=30, blank=True)
    is_active   = models.BooleanField(default=True)
    notes       = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def active_contract(self):
        return self.contracts.filter(is_active=True).order_by('-start_date').first()

    @property
    def balance(self):
        """Net amount owed by this client (invoiced − received)."""
        from django.db.models import Sum
        invoiced = self.jobs.aggregate(t=Sum('invoice_amount'))['t'] or Decimal('0')
        received = self.payments_received.aggregate(t=Sum('amount'))['t'] or Decimal('0')
        return invoiced - received

    @property
    def van_hire_balance(self):
        """Net van hire owed by Meezan to this client (cost incurred − paid)."""
        from django.db.models import Sum
        owed = self.jobs.aggregate(t=Sum('van_hire_cost'))['t'] or Decimal('0')
        paid = self.van_hire_payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')
        return owed - paid


# ---------------------------------------------------------------------------
# Client Contract
# ---------------------------------------------------------------------------

class ClientContract(BaseModel):
    """
    Rate agreement between Meezan and a Client.
    A client can have multiple contracts over time (only one active at once).
    """

    client      = models.ForeignKey(Client, on_delete=models.PROTECT,
                                    related_name='contracts')
    label       = models.CharField(max_length=150,
                                   help_text='e.g. "Express 2-Man Rate — Aug 2024"')
    start_date  = models.DateField()
    end_date    = models.DateField(null=True, blank=True)
    is_active   = models.BooleanField(default=True)

    # What the client pays Meezan per completed job
    service_rate     = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                           help_text='Invoice amount per job (ex-VAT)')
    service_vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=20,
                                           help_text='VAT % on service invoice')

    # What Meezan pays client per job when using the client's van
    van_hire_rate     = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                            help_text='Van hire cost per job when using client\'s van (ex-VAT)')
    van_hire_vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=20)

    # Internal wage rates (used to auto-suggest payroll amounts)
    driver_day_rate  = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                           help_text='Wage Meezan pays driver per job under this contract')
    sideman_day_rate = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                           help_text='Wage Meezan pays sideman per job under this contract')

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.client.code} — {self.label}'


# ---------------------------------------------------------------------------
# Job  (the central operational record)
# ---------------------------------------------------------------------------

class Job(BaseModel):
    """
    One working day / run for a van+driver(+sideman) for a client.

    job_type = SERVICE  → Meezan provides 2-man delivery.
                          Client pays Meezan (invoice_amount).
                          Van may be Meezan's or client's (then van_hire_cost applies).

    job_type = VAN_HIRE → Client hires Meezan's van.
                          Client pays Meezan (invoice_amount = van hire fee).
                          Driver likely belongs to client (driver_paid_by = CLIENT).
                          Vehicle compliance records (checks, fines) still maintained.
    """

    class JobType(models.TextChoices):
        SERVICE  = 'SERVICE',  '2-Man Delivery Service'
        VAN_HIRE = 'VAN_HIRE', 'Van Hire Out'

    class Status(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class VehicleOwner(models.TextChoices):
        MEEZAN      = 'MEEZAN',      'Meezan Logistics'
        CLIENT      = 'CLIENT',      'Client Company'
        THIRD_PARTY = 'THIRD_PARTY', 'Third Party'

    class PaidBy(models.TextChoices):
        MEEZAN = 'MEEZAN', 'Meezan Logistics'
        CLIENT = 'CLIENT', 'Client Company'

    # Core
    date     = models.DateField(db_index=True)
    job_type = models.CharField(max_length=20, choices=JobType.choices, default=JobType.SERVICE)
    status   = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)

    # Client & Contract
    client   = models.ForeignKey(Client, on_delete=models.PROTECT, related_name='jobs')
    contract = models.ForeignKey(ClientContract, on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='jobs',
                                 help_text='Rate card applied — leave blank to use client\'s active contract')

    # Vehicle
    vehicle       = models.ForeignKey('fleet.Vehicle', on_delete=models.PROTECT,
                                      related_name='jobs')
    vehicle_owner = models.CharField(max_length=20, choices=VehicleOwner.choices,
                                     default=VehicleOwner.MEEZAN)
    # Van hire cost: non-zero when using client's or third-party van
    van_hire_cost     = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                            help_text='Amount Meezan pays for van hire (ex-VAT)')
    van_hire_cost_vat = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    # Driver
    driver      = models.ForeignKey('fleet.Driver', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='jobs_as_driver')
    driver_name = models.CharField(max_length=100, blank=True,
                                   help_text='Free-text name when driver not in system')
    driver_paid_by = models.CharField(max_length=20, choices=PaidBy.choices,
                                      default=PaidBy.MEEZAN)

    # Sideman (optional)
    sideman      = models.ForeignKey('fleet.Driver', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='jobs_as_sideman')
    sideman_name = models.CharField(max_length=100, blank=True,
                                    help_text='Free-text name when sideman not in system')
    sideman_paid_by = models.CharField(max_length=20, choices=PaidBy.choices,
                                       blank=True, default=PaidBy.MEEZAN)

    # Revenue: what client pays Meezan for this job
    invoice_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                         help_text='Amount invoiced to client (ex-VAT)')
    invoice_vat    = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    notes      = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='jobs_created')

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['date', 'client']),
            models.Index(fields=['date', 'vehicle']),
        ]

    def __str__(self):
        return f'{self.date} | {self.client.code} | {self.vehicle}'

    @property
    def display_driver(self):
        if self.driver:
            return self.driver.full_name
        return self.driver_name or '—'

    @property
    def display_sideman(self):
        if self.sideman:
            return self.sideman.full_name
        return self.sideman_name or '—'

    @property
    def net_revenue(self):
        """Invoice amount minus van hire cost for this job."""
        return self.invoice_amount - self.van_hire_cost

    def save(self, *args, **kwargs):
        # Auto-resolve contract if not set
        if not self.contract_id and self.client_id:
            ac = self.client.active_contract
            if ac:
                self.contract = ac
        # Auto-fill rates from contract if amounts are zero
        if self.contract and self.invoice_amount == 0:
            self.invoice_amount = self.contract.service_rate
            self.invoice_vat = (self.contract.service_rate *
                                self.contract.service_vat_rate / 100).quantize(Decimal('0.01'))
        if self.contract and self.vehicle_owner != Job.VehicleOwner.MEEZAN and self.van_hire_cost == 0:
            self.van_hire_cost = self.contract.van_hire_rate
            self.van_hire_cost_vat = (self.contract.van_hire_rate *
                                      self.contract.van_hire_vat_rate / 100).quantize(Decimal('0.01'))
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Ledger: Client Payments (client pays Meezan for jobs)
# ---------------------------------------------------------------------------

class ClientPayment(BaseModel):
    """
    A payment received from a client (bulk / periodic, not per-job).
    Reduces the outstanding balance on the client account.
    """
    client     = models.ForeignKey(Client, on_delete=models.PROTECT,
                                   related_name='payments_received')
    amount     = models.DecimalField(max_digits=10, decimal_places=2)
    date       = models.DateField(default=timezone.localdate)
    reference  = models.CharField(max_length=100, blank=True,
                                  help_text='Bank reference / cheque number')
    # Which jobs this covers (optional annotation for records, not enforced)
    period_from = models.DateField(null=True, blank=True)
    period_to   = models.DateField(null=True, blank=True)
    notes      = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'{self.client.code} payment £{self.amount} on {self.date}'


# ---------------------------------------------------------------------------
# Ledger: Van Hire Payments (Meezan pays client for using their van)
# ---------------------------------------------------------------------------

class VanHirePayment(BaseModel):
    """
    A payment Meezan makes to a client for van hire (when using client's vans).
    Reduces the van_hire_balance on that client account.
    """
    client     = models.ForeignKey(Client, on_delete=models.PROTECT,
                                   related_name='van_hire_payments')
    amount     = models.DecimalField(max_digits=10, decimal_places=2)
    date       = models.DateField(default=timezone.localdate)
    reference  = models.CharField(max_length=100, blank=True)
    period_from = models.DateField(null=True, blank=True)
    period_to   = models.DateField(null=True, blank=True)
    notes      = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'Van hire payment to {self.client.code} £{self.amount} on {self.date}'


# ---------------------------------------------------------------------------
# Payroll: Pay Periods
# ---------------------------------------------------------------------------

class PayPeriod(BaseModel):
    """
    A payroll period (e.g. "16 Aug – 24 Aug 2024").
    Admin closes the period once wages are confirmed and paid.
    """

    class Status(models.TextChoices):
        OPEN   = 'OPEN',   'Open'
        CLOSED = 'CLOSED', 'Closed'

    label      = models.CharField(max_length=100,
                                  help_text='e.g. "16 Aug – 24 Aug 2024"')
    start_date = models.DateField()
    end_date   = models.DateField()
    status     = models.CharField(max_length=10, choices=Status.choices,
                                  default=Status.OPEN)
    notes      = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.label

    def auto_fill_entries(self):
        """
        Create / refresh PayPeriodEntry rows from Job records in this period.
        Called when opening or refreshing a pay period.
        """
        from django.db.models import Count
        jobs = Job.objects.filter(
            date__range=(self.start_date, self.end_date),
            status=Job.Status.COMPLETED,
            driver_paid_by=Job.PaidBy.MEEZAN,
        ).select_related('driver', 'sideman')

        drivers_seen = set()
        sidemen_seen = set()

        for job in jobs:
            if job.driver_id:
                drivers_seen.add(job.driver_id)
            if job.sideman_id:
                sidemen_seen.add(job.sideman_id)

        all_driver_ids = drivers_seen | sidemen_seen

        for driver_id in all_driver_ids:
            entry, _ = PayPeriodEntry.objects.get_or_create(
                period=self, driver_id=driver_id
            )
            # Count days as driver
            entry.days_as_driver = jobs.filter(
                driver_id=driver_id, driver_paid_by=Job.PaidBy.MEEZAN
            ).count()
            # Count days as sideman
            entry.days_as_sideman = jobs.filter(
                sideman_id=driver_id, sideman_paid_by=Job.PaidBy.MEEZAN
            ).count()
            # Auto-suggest gross wage from driver's daily_rate
            from mcms.apps.fleet.models import Driver
            try:
                driver = Driver.objects.get(pk=driver_id)
                entry.gross_wage = (
                    Decimal(entry.days_as_driver) * driver.daily_rate +
                    Decimal(entry.days_as_sideman) * (driver.daily_rate / 2)
                ).quantize(Decimal('0.01'))
            except Driver.DoesNotExist:
                pass
            entry.save()


class PayPeriodEntry(BaseModel):
    """
    One row per driver per pay period.
    Auto-generated from jobs; admin adjusts and confirms.
    """
    period         = models.ForeignKey(PayPeriod, on_delete=models.CASCADE,
                                       related_name='entries')
    driver         = models.ForeignKey('fleet.Driver', on_delete=models.PROTECT,
                                       related_name='pay_entries')
    days_as_driver  = models.PositiveSmallIntegerField(default=0)
    days_as_sideman = models.PositiveSmallIntegerField(default=0)
    days_van_booked = models.PositiveSmallIntegerField(default=0,
                                                       help_text='Days driver booked a van separately')

    gross_wage   = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                       help_text='Calculated or manually overridden')
    deductions   = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                       help_text='Fines or other deductions')
    advance_paid = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                       help_text='Advance already paid during this period')
    salary_paid  = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                       help_text='Final salary payment made')
    payment_date = models.DateField(null=True, blank=True)
    arrears      = models.DecimalField(max_digits=8, decimal_places=2, default=0,
                                       help_text='Carried over from previous periods')
    notes        = models.TextField(blank=True)

    class Meta:
        unique_together = [('period', 'driver')]
        ordering = ['driver__last_name', 'driver__first_name']

    def __str__(self):
        return f'{self.period} — {self.driver.full_name}'

    @property
    def net_payable(self):
        """What Meezan owes this driver this period."""
        return self.gross_wage - self.deductions - self.advance_paid

    @property
    def balance(self):
        """Outstanding after salary_paid."""
        return self.net_payable - self.salary_paid
