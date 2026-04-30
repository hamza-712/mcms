"""Fleet management models."""

from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
from mcms.apps.core.models import BaseModel


# ---------------------------------------------------------------------------
# Alert Configuration
# ---------------------------------------------------------------------------

class AlertConfiguration(models.Model):
    """Configurable alert thresholds per document type."""

    DOC_TYPE_CHOICES = [
        ('mot', 'MOT'),
        ('vehicle_insurance', 'Vehicle Insurance'),
        ('road_tax', 'Road Tax'),
        ('operator_licence', 'Operator Licence'),
        ('company_registration', 'Company Registration'),
        ('council_contract', 'Council Contract'),
        ('company_contract', 'Company Contract'),
        ('employee_contract', 'Employee Contract'),
        ('driver_licence', 'Driver Licence'),
        ('dbs_check', 'DBS Check'),
        ('right_to_work', 'Right to Work'),
        ('vehicle_doc', 'Vehicle Document (Other)'),
        ('company_doc', 'Company Document (Other)'),
    ]

    doc_type = models.CharField(max_length=50, choices=DOC_TYPE_CHOICES, unique=True)
    light_amber_days = models.PositiveIntegerField(default=30, help_text='Days before expiry for light amber alert')
    full_amber_days = models.PositiveIntegerField(default=7, help_text='Days before expiry for full amber alert')
    red_days = models.PositiveIntegerField(default=3, help_text='Days before expiry for red alert')
    email_enabled = models.BooleanField(default=False)
    dashboard_enabled = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Alert Configuration'
        verbose_name_plural = 'Alert Configurations'
        ordering = ['doc_type']

    def __str__(self):
        return self.get_doc_type_display()

    @classmethod
    def get_for(cls, doc_type):
        obj, _ = cls.objects.get_or_create(
            doc_type=doc_type,
            defaults={
                'light_amber_days': _default_amber(doc_type),
                'full_amber_days': 7,
                'red_days': 3,
            }
        )
        return obj


def _default_amber(doc_type):
    defaults = {
        'operator_licence': 90,
        'mot': 60,
        'driver_licence': 60,
        'dbs_check': 60,
        'right_to_work': 60,
        'vehicle_insurance': 30,
        'road_tax': 30,
        'council_contract': 60,
        'company_contract': 60,
        'employee_contract': 60,
        'company_registration': 90,
    }
    return defaults.get(doc_type, 30)


def alert_status(expiry_date, doc_type='vehicle_doc'):
    """Return alert level: 'ok', 'light_amber', 'full_amber', 'red', 'overdue'."""
    if not expiry_date:
        return 'ok'
    cfg = AlertConfiguration.get_for(doc_type)
    today = timezone.now().date()
    days_left = (expiry_date - today).days
    if days_left < 0:
        return 'overdue'
    elif days_left <= cfg.red_days:
        return 'red'
    elif days_left <= cfg.full_amber_days:
        return 'full_amber'
    elif days_left <= cfg.light_amber_days:
        return 'light_amber'
    return 'ok'


# ---------------------------------------------------------------------------
# Vehicle
# ---------------------------------------------------------------------------

class Vehicle(BaseModel):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('maintenance', 'In Maintenance'),
        ('off_road', 'Off Road'),
        ('sold', 'Sold'),
    ]

    EURO_STANDARD_CHOICES = [
        ('pre_euro', 'Pre-Euro (pre-1993)'),
        ('euro1', 'Euro 1'),
        ('euro2', 'Euro 2'),
        ('euro3', 'Euro 3'),
        ('euro4', 'Euro 4'),
        ('euro5', 'Euro 5'),
        ('euro6', 'Euro 6'),
        ('electric', 'Electric / Zero Emission'),
    ]

    FUEL_TYPE_CHOICES = [
        ('diesel', 'Diesel'),
        ('petrol', 'Petrol'),
        ('electric', 'Electric'),
        ('hybrid', 'Hybrid'),
        ('hydrogen', 'Hydrogen'),
    ]

    name = models.CharField(max_length=100, help_text='e.g. Sprinter 1')
    registration = models.CharField(max_length=20, unique=True)
    make = models.CharField(max_length=50, default='Mercedes-Benz')
    model = models.CharField(max_length=50, default='Sprinter')
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    colour = models.CharField(max_length=30, blank=True)
    vin = models.CharField(max_length=50, blank=True, verbose_name='VIN')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    euro_standard = models.CharField(
        max_length=20, choices=EURO_STANDARD_CHOICES, default='euro6', blank=True,
        help_text='Emission standard — affects CAZ / ULEZ charges'
    )
    fuel_type = models.CharField(
        max_length=20, choices=FUEL_TYPE_CHOICES, default='diesel', blank=True
    )
    notes = models.TextField(blank=True)

    # Kept for backward compat — remove old fields
    plate_number = models.CharField(max_length=20, blank=True)
    vehicle_type = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.registration})'

    @property
    def current_driver(self):
        return self.driver_assignments.filter(is_current=True).first()

    def get_alerts(self):
        """Return list of (label, status) tuples for this vehicle's expiring docs."""
        alerts = []
        for doc in self.documents.filter(expiry_date__isnull=False):
            status = doc.alert_status
            if status != 'ok':
                alerts.append({'label': doc.title, 'status': status, 'expiry': doc.expiry_date})
        return alerts


# ---------------------------------------------------------------------------
# Vehicle Documents
# ---------------------------------------------------------------------------

class VehicleDocument(BaseModel):
    DOC_CHOICES = [
        ('mot', 'MOT Certificate'),
        ('insurance', 'Insurance'),
        ('road_tax', 'Road Tax'),
        ('service', 'Service Record'),
        ('other', 'Other'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='documents')
    category = models.CharField(max_length=20, choices=DOC_CHOICES)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='fleet/vehicle_docs/', blank=True, null=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    issued_by = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    _DOC_TYPE_MAP = {
        'mot': 'mot',
        'insurance': 'vehicle_insurance',
        'road_tax': 'road_tax',
        'service': 'vehicle_doc',
        'other': 'vehicle_doc',
    }

    class Meta:
        ordering = ['-expiry_date']

    def __str__(self):
        return f'{self.vehicle} — {self.title}'

    @property
    def alert_status(self):
        return alert_status(self.expiry_date, self._DOC_TYPE_MAP.get(self.category, 'vehicle_doc'))


# ---------------------------------------------------------------------------
# Fuel Log
# ---------------------------------------------------------------------------

class FuelLog(BaseModel):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='fuel_logs')
    driver = models.ForeignKey(
        'Driver', on_delete=models.SET_NULL, null=True, blank=True, related_name='fuel_logs'
    )
    date = models.DateField()
    litres = models.DecimalField(max_digits=8, decimal_places=2)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    vat_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    mileage_at_fill = models.PositiveIntegerField(null=True, blank=True, help_text='Odometer reading at fill-up')
    receipt = models.ImageField(upload_to='fleet/fuel_receipts/', blank=True, null=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'{self.vehicle} fuel {self.date} — {self.litres}L'

    @property
    def total_with_vat(self):
        return self.amount + self.vat_amount


# ---------------------------------------------------------------------------
# Vehicle Expenses
# ---------------------------------------------------------------------------

class VehicleExpense(BaseModel):
    CATEGORY_CHOICES = [
        ('repair', 'Repair'),
        ('tyre', 'Tyres'),
        ('service', 'Service / MOT'),
        ('cleaning', 'Cleaning'),
        ('parts', 'Parts'),
        ('other', 'Other'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    supplier = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    receipt = models.FileField(upload_to='fleet/expense_receipts/', blank=True, null=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'{self.vehicle} — {self.get_category_display()} £{self.amount}'


# ---------------------------------------------------------------------------
# Fines
# ---------------------------------------------------------------------------

class Fine(BaseModel):
    FINE_TYPE_CHOICES = [
        ('pcn', 'PCN (Parking Charge Notice)'),
        ('ulez', 'ULEZ'),
        ('caz', 'CAZ (Clean Air Zone)'),
        ('cc', 'Congestion Charge'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('appealing', 'Appealing'),
        ('cancelled', 'Cancelled'),
        ('written_off', 'Written Off'),
    ]
    DEDUCTION_TYPE_CHOICES = [
        ('one_run', 'Single Pay Run'),
        ('spread', 'Spread Over Multiple Runs'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='fines')
    driver = models.ForeignKey(
        'Driver', on_delete=models.SET_NULL, null=True, blank=True, related_name='fines'
    )
    fine_type = models.CharField(max_length=10, choices=FINE_TYPE_CHOICES)
    reference_number = models.CharField(max_length=100, blank=True, verbose_name='PCN / Reference No.')
    incident_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='unpaid')
    paid_amount = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    paid_date = models.DateField(null=True, blank=True)
    paid_by = models.CharField(max_length=100, blank=True)
    # Driver charge
    charge_to_driver = models.BooleanField(default=False)
    deduction_type = models.CharField(
        max_length=10, choices=DEDUCTION_TYPE_CHOICES, default='one_run', blank=True
    )
    spread_weeks = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text='Number of weeks to spread deduction if type is spread'
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-incident_date']

    def __str__(self):
        return f'{self.get_fine_type_display()} — {self.vehicle} — £{self.amount}'

    @property
    def due_alert_status(self):
        return alert_status(self.due_date, 'vehicle_doc')

    @property
    def remaining_amount(self):
        return self.amount - (self.paid_amount or 0)


# ---------------------------------------------------------------------------
# Daily Vehicle Checks
# ---------------------------------------------------------------------------

DEFAULT_CHECKLIST = [
    'Headlights & brake lights',
    'Indicators & hazard lights',
    'Tyres (pressure, condition, spare)',
    'Oil level',
    'Coolant level',
    'Windscreen (cracks, washer fluid)',
    'Mirrors (condition, adjustment)',
    'Seatbelts',
    'Bodywork (new damage)',
    'Load security',
    'First aid kit present',
    'Fire extinguisher present',
    'Documents in vehicle (licence, insurance)',
    'Brakes',
    'Horn',
]


class DailyCheck(BaseModel):
    RESULT_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail — flagged'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='daily_checks')
    driver = models.ForeignKey(
        'Driver', on_delete=models.SET_NULL, null=True, blank=True, related_name='daily_checks'
    )
    check_date = models.DateField(default=timezone.now)
    odometer = models.PositiveIntegerField(null=True, blank=True, help_text='Odometer reading at check')
    fuel_level = models.CharField(max_length=20, blank=True, help_text='e.g. Full, 3/4, 1/2, 1/4')
    overall_result = models.CharField(max_length=5, choices=RESULT_CHOICES, default='pass')
    notes = models.TextField(blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='submitted_checks'
    )

    class Meta:
        ordering = ['-check_date']

    def __str__(self):
        return f'{self.vehicle} check — {self.check_date}'

    def compute_overall_result(self):
        if self.items.filter(status='fail').exists():  # 'items' is related_name on DailyCheckItem
            self.overall_result = 'fail'
        else:
            self.overall_result = 'pass'


class DailyCheckItem(models.Model):
    STATUS_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail'),
        ('na', 'N/A'),
    ]

    daily_check = models.ForeignKey(DailyCheck, on_delete=models.CASCADE, related_name='items')
    item_name = models.CharField(max_length=200)
    status = models.CharField(max_length=5, choices=STATUS_CHOICES, default='pass')
    notes = models.CharField(max_length=500, blank=True)

    def __str__(self):
        return f'{self.item_name}: {self.status}'


class CheckPhoto(models.Model):
    daily_check = models.ForeignKey(DailyCheck, on_delete=models.CASCADE, related_name='photos')
    check_item = models.ForeignKey(
        DailyCheckItem, on_delete=models.SET_NULL, null=True, blank=True, related_name='photos'
    )
    photo = models.ImageField(upload_to='fleet/check_photos/')
    caption = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Photo for {self.daily_check}'


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

class Driver(BaseModel):
    EMPLOYMENT_TYPE_CHOICES = [
        ('permanent', 'Permanent'),
        ('fixed_term', 'Fixed-Term'),
        ('contractor', 'Contractor'),
        ('agency', 'Agency'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('on_leave', 'On Leave'),
        ('suspended', 'Suspended'),
        ('terminated', 'Terminated'),
    ]
    RATE_TYPE_CHOICES = [
        ('training', 'Training'),
        ('standard', 'Standard'),
        ('senior', 'Senior'),
        ('custom', 'Custom'),
    ]

    # Personal
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    postcode = models.CharField(max_length=10, blank=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to='fleet/drivers/', blank=True, null=True)

    # Employment
    join_date = models.DateField()
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPE_CHOICES, default='permanent')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    probation_end_date = models.DateField(null=True, blank=True)

    # Payroll (data storage for accountant)
    ni_number = models.CharField(max_length=20, blank=True, verbose_name='NI Number')
    tax_code = models.CharField(max_length=20, blank=True)
    bank_sort_code = models.CharField(max_length=10, blank=True)
    bank_account_number = models.CharField(max_length=20, blank=True)
    rate_type = models.CharField(max_length=10, choices=RATE_TYPE_CHOICES, default='standard')
    daily_rate = models.DecimalField(max_digits=8, decimal_places=2, default=100)

    # Compliance
    licence_number = models.CharField(max_length=50, blank=True)
    licence_expiry = models.DateField(null=True, blank=True)
    licence_categories = models.CharField(max_length=50, blank=True, help_text='e.g. B, C1, CE')
    dbs_check_date = models.DateField(null=True, blank=True, verbose_name='DBS Check Date')
    dbs_expiry = models.DateField(null=True, blank=True, verbose_name='DBS Expiry')
    right_to_work_expiry = models.DateField(null=True, blank=True)

    # Linked portal user (optional)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='driver_profile'
    )

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def save(self, *args, **kwargs):
        if not self.employee_id:
            import random
            self.employee_id = f'DRV-{random.randint(1000, 9999)}'
        # Auto-set daily_rate from rate_type
        rate_map = {'training': 80, 'standard': 100, 'senior': 110}
        if self.rate_type != 'custom' and self.rate_type in rate_map:
            self.daily_rate = rate_map[self.rate_type]
        super().save(*args, **kwargs)

    def get_alerts(self):
        alerts = []
        checks = [
            ('licence_expiry', 'driver_licence', 'Driving Licence'),
            ('dbs_expiry', 'dbs_check', 'DBS Check'),
            ('right_to_work_expiry', 'right_to_work', 'Right to Work'),
        ]
        for field, doc_type, label in checks:
            expiry = getattr(self, field)
            status = alert_status(expiry, doc_type)
            if status != 'ok':
                alerts.append({'label': label, 'status': status, 'expiry': expiry})
        return alerts


class DriverVehicleAssignment(models.Model):
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='vehicle_assignments')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='driver_assignments')
    assigned_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=True)
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-assigned_date']

    def __str__(self):
        return f'{self.driver} → {self.vehicle}'


# ---------------------------------------------------------------------------
# Driver Documents
# ---------------------------------------------------------------------------

class DriverDocument(BaseModel):
    DOC_CHOICES = [
        ('licence', 'Driving Licence'),
        ('dbs', 'DBS Certificate'),
        ('right_to_work', 'Right to Work'),
        ('contract', 'Employment Contract'),
        ('other', 'Other'),
    ]

    _DOC_TYPE_MAP = {
        'licence': 'driver_licence',
        'dbs': 'dbs_check',
        'right_to_work': 'right_to_work',
        'contract': 'employee_contract',
        'other': 'vehicle_doc',
    }

    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='documents')
    category = models.CharField(max_length=20, choices=DOC_CHOICES)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='fleet/driver_docs/')
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-expiry_date']

    def __str__(self):
        return f'{self.driver} — {self.title}'

    @property
    def alert_status(self):
        return alert_status(self.expiry_date, self._DOC_TYPE_MAP.get(self.category, 'vehicle_doc'))


# ---------------------------------------------------------------------------
# Leave Management
# ---------------------------------------------------------------------------

class LeaveEntitlement(models.Model):
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='entitlements')
    year = models.PositiveSmallIntegerField()
    annual_days = models.DecimalField(max_digits=5, decimal_places=1, default=28)
    carried_over = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    days_taken = models.DecimalField(max_digits=5, decimal_places=1, default=0)

    class Meta:
        unique_together = ('driver', 'year')
        ordering = ['-year']

    def __str__(self):
        return f'{self.driver} leave {self.year}'

    @property
    def days_remaining(self):
        return self.annual_days + self.carried_over - self.days_taken


class LeaveRequest(BaseModel):
    LEAVE_TYPE_CHOICES = [
        ('annual', 'Annual Leave'),
        ('sick', 'Sick Leave'),
        ('unpaid', 'Unpaid Leave'),
        ('special', 'Special / Bonus Day'),
        ('maternity', 'Maternity/Paternity'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=15, choices=LEAVE_TYPE_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    days = models.DecimalField(max_digits=5, decimal_places=1)
    is_paid = models.BooleanField(default=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    reason = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='approved_leaves'
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.driver} — {self.get_leave_type_display()} {self.start_date}'


# ---------------------------------------------------------------------------
# Wages
# ---------------------------------------------------------------------------

class WageRecord(BaseModel):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('finalised', 'Finalised'),
    ]

    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='wage_records')
    period_start = models.DateField()
    period_end = models.DateField()
    days_as_driver = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    days_as_sideman = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    rate_type = models.CharField(max_length=10, choices=Driver.RATE_TYPE_CHOICES, default='standard')
    daily_rate = models.DecimalField(max_digits=8, decimal_places=2)
    gross_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fine_deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    advance_deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_deductions_note = models.CharField(max_length=200, blank=True)
    net_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-period_end']

    def __str__(self):
        return f'{self.driver} wages {self.period_start} to {self.period_end}'

    def compute(self):
        """Recalculate gross and net amounts."""
        sideman_rate = self.daily_rate * 50 / Decimal('100')  # sideman gets 50% of driver rate
        self.gross_amount = (
            (self.days_as_driver * self.daily_rate) +
            (self.days_as_sideman * sideman_rate)
        ) + self.bonus
        self.net_amount = self.gross_amount - self.fine_deductions - self.advance_deductions - self.other_deductions

    def save(self, *args, **kwargs):
        self.compute()
        super().save(*args, **kwargs)


class FineDeductionInstalment(models.Model):
    """Tracks per-wage-run instalment for a spread fine deduction."""
    wage_record = models.ForeignKey(WageRecord, on_delete=models.CASCADE, related_name='fine_instalments')
    fine = models.ForeignKey(Fine, on_delete=models.CASCADE, related_name='instalments')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    notes = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f'Instalment £{self.amount} for {self.fine}'


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------

class Contract(BaseModel):
    CONTRACT_TYPE_CHOICES = [
        ('employee', 'Employee Contract'),
        ('company', 'Company Contract'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('terminated', 'Terminated'),
        ('pending', 'Pending Signature'),
    ]

    contract_type = models.CharField(max_length=10, choices=CONTRACT_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    counterparty = models.CharField(max_length=200, help_text='Company or person name')
    driver = models.ForeignKey(
        Driver, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='contracts', help_text='Link to driver for employee contracts'
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    renewal_notice_days = models.PositiveIntegerField(
        default=30, help_text='Days before end_date to be notified of renewal'
    )
    contract_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    file = models.FileField(upload_to='fleet/contracts/', blank=True, null=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.title} — {self.counterparty}'

    @property
    def alert_status(self):
        doc_type = 'employee_contract' if self.contract_type == 'employee' else 'company_contract'
        return alert_status(self.end_date, doc_type)


# ---------------------------------------------------------------------------
# Company Documents
# ---------------------------------------------------------------------------

class CompanyDocument(BaseModel):
    CATEGORY_CHOICES = [
        ('operator_licence', 'Operator Licence'),
        ('company_registration', 'Company Registration'),
        ('council_contract', 'Council Contract / Government File'),
        ('insurance', 'Company Insurance'),
        ('other', 'Other'),
    ]

    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='fleet/company_docs/', blank=True, null=True)
    issuing_body = models.CharField(max_length=100, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    renewal_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    _DOC_TYPE_MAP = {
        'operator_licence': 'operator_licence',
        'company_registration': 'company_registration',
        'council_contract': 'council_contract',
        'insurance': 'vehicle_insurance',
        'other': 'company_doc',
    }

    class Meta:
        ordering = ['-expiry_date']

    def __str__(self):
        return f'{self.get_category_display()} — {self.title}'

    @property
    def alert_status(self):
        return alert_status(self.expiry_date, self._DOC_TYPE_MAP.get(self.category, 'company_doc'))


# ---------------------------------------------------------------------------
# Vehicle Routes
# ---------------------------------------------------------------------------

class VehicleRoute(BaseModel):
    """A planned or active vehicle route."""

    class Status(models.TextChoices):
        PLANNING = 'planning', 'Planning'
        ACTIVE = 'active', 'En Route'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='routes')
    driver = models.ForeignKey(
        'Driver', on_delete=models.SET_NULL, null=True, blank=True, related_name='routes'
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNING)

    # Departure
    departure_location = models.CharField(max_length=300, help_text='Start point address or depot name')
    departure_lat = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    departure_lng = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    departure_time = models.DateTimeField(null=True, blank=True)

    # Return
    return_location = models.CharField(max_length=300, blank=True, help_text='Return point (leave blank if same as departure)')
    return_lat = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    return_lng = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    estimated_return_time = models.DateTimeField(null=True, blank=True)
    actual_return_time = models.DateTimeField(null=True, blank=True)

    # Mileage & cost
    planned_miles = models.DecimalField(max_digits=9, decimal_places=1, null=True, blank=True)
    dead_miles = models.DecimalField(max_digits=9, decimal_places=1, default=0,
                                     help_text='Unladen return miles')
    cost_per_mile = models.DecimalField(max_digits=6, decimal_places=3, default=0,
                                        help_text='£ per loaded mile')
    dead_mile_rate = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.70'),
                                         help_text='Fraction of full rate charged for dead miles (e.g. 0.70)')

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-departure_time', '-pk']

    def __str__(self):
        return f'{self.vehicle.registration} — {self.departure_location} ({self.get_status_display()})'

    @property
    def loaded_miles(self):
        if self.planned_miles is None:
            return None
        return max(Decimal('0'), (self.planned_miles or Decimal('0')) - (self.dead_miles or Decimal('0')))

    @property
    def estimated_cost(self):
        if not self.cost_per_mile:
            return Decimal('0')
        loaded = self.loaded_miles or Decimal('0')
        dead = self.dead_miles or Decimal('0')
        return (loaded * self.cost_per_mile + dead * self.cost_per_mile * self.dead_mile_rate).quantize(Decimal('0.01'))

    @property
    def is_ulez_risk(self):
        """True if vehicle is not Euro 6 compliant (relevant for London/CAZ)."""
        v = self.vehicle
        if v.euro_standard == 'electric':
            return False
        if v.fuel_type == 'diesel':
            return v.euro_standard != 'euro6'
        if v.fuel_type == 'petrol':
            return v.euro_standard not in ('euro4', 'euro5', 'euro6')
        return False


class RouteStop(models.Model):
    """An individual stop (pickup or drop-off) on a vehicle route."""

    class StopType(models.TextChoices):
        PICKUP = 'pickup', 'Goods Pickup'
        DROPOFF = 'dropoff', 'Goods Drop-off'
        WAYPOINT = 'waypoint', 'Waypoint'

    route = models.ForeignKey(VehicleRoute, on_delete=models.CASCADE, related_name='stops')
    stop_type = models.CharField(max_length=20, choices=StopType.choices, default=StopType.DROPOFF)
    order = models.PositiveSmallIntegerField(default=0)
    address = models.CharField(max_length=300)
    lat = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    lng = models.DecimalField(max_digits=11, decimal_places=7, null=True, blank=True)
    goods_description = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'Stop {self.order}: {self.address}'


# ─────────────────────────────────────────────────────────────────────────────
# Mind Map Cache
# ─────────────────────────────────────────────────────────────────────────────

class MindMapCache(models.Model):
    """Stores pre-built Markmap markdown so mind map pages load instantly."""

    TYPE_FLEET   = 'fleet'
    TYPE_VEHICLE = 'vehicle'
    TYPE_DRIVER  = 'driver'
    TYPE_CHOICES = [
        (TYPE_FLEET,   'Fleet Overview'),
        (TYPE_VEHICLE, 'Vehicle'),
        (TYPE_DRIVER,  'Driver'),
    ]

    map_type   = models.CharField(max_length=20, choices=TYPE_CHOICES)
    object_id  = models.PositiveIntegerField(null=True, blank=True)   # null = fleet-level
    markdown   = models.TextField(default='')
    last_built = models.DateTimeField(auto_now=True)
    is_stale   = models.BooleanField(default=True)   # True = needs rebuild on next visit

    class Meta:
        unique_together = [('map_type', 'object_id')]
        verbose_name = 'Mind Map Cache'

    def __str__(self):
        if self.object_id:
            return f'{self.get_map_type_display()} #{self.object_id}'
        return 'Fleet Overview'
