from django import forms
from django.utils import timezone
from .models import Job, Client, ClientContract, ClientPayment, VanHirePayment, PayPeriod, PayPeriodEntry


class JobQuickForm(forms.ModelForm):
    """
    Fast single-job entry form.
    Designed for speed: client drives contract auto-load via JS,
    contract drives rate pre-fill.
    """

    class Meta:
        model = Job
        fields = [
            'date', 'job_type', 'status',
            'client', 'contract',
            'vehicle', 'vehicle_owner', 'van_hire_cost', 'van_hire_cost_vat',
            'driver', 'driver_name', 'driver_paid_by',
            'sideman', 'sideman_name', 'sideman_paid_by',
            'invoice_amount', 'invoice_vat',
            'notes',
        ]
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date', 'class': 'form-control form-control-sm'
            }),
            'job_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'status':   forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'client':   forms.Select(attrs={
                'class': 'form-select form-select-sm', 'id': 'id_client'
            }),
            'contract': forms.Select(attrs={
                'class': 'form-select form-select-sm', 'id': 'id_contract'
            }),
            'vehicle':       forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'vehicle_owner': forms.Select(attrs={
                'class': 'form-select form-select-sm', 'id': 'id_vehicle_owner'
            }),
            'van_hire_cost':     forms.NumberInput(attrs={
                'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'
            }),
            'van_hire_cost_vat': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'
            }),
            'driver':        forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'driver_name':   forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 'placeholder': 'External driver name'
            }),
            'driver_paid_by': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'sideman':       forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'sideman_name':  forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 'placeholder': 'External sideman name'
            }),
            'sideman_paid_by': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'invoice_amount': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0',
                'id': 'id_invoice_amount'
            }),
            'invoice_vat': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0',
                'id': 'id_invoice_vat'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control form-control-sm', 'rows': 2
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only active clients and active vehicles
        self.fields['client'].queryset = Client.objects.filter(is_active=True)
        from mcms.apps.fleet.models import Vehicle, Driver
        self.fields['vehicle'].queryset = Vehicle.objects.filter(
            status='active'
        ).order_by('name')
        active_drivers = Driver.objects.filter(status='active').order_by('first_name', 'last_name')
        self.fields['driver'].queryset = active_drivers
        self.fields['sideman'].queryset = active_drivers
        # Contract choices filtered by client (JS handles dynamic update; start with all)
        self.fields['contract'].queryset = ClientContract.objects.filter(
            is_active=True
        ).select_related('client').order_by('client__name', '-start_date')
        self.fields['contract'].required = False
        self.fields['driver'].required = False
        self.fields['sideman'].required = False
        # Default date to today
        if not self.initial.get('date'):
            self.initial['date'] = timezone.localdate()


class ClientPaymentForm(forms.ModelForm):
    class Meta:
        model = ClientPayment
        fields = ['client', 'amount', 'date', 'reference', 'period_from', 'period_to', 'notes']
        widgets = {
            'client':      forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'amount':      forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}),
            'date':        forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'reference':   forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'period_from': forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'period_to':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'notes':       forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].queryset = Client.objects.filter(is_active=True)
        self.fields['period_from'].required = False
        self.fields['period_to'].required = False


class VanHirePaymentForm(forms.ModelForm):
    class Meta:
        model = VanHirePayment
        fields = ['client', 'amount', 'date', 'reference', 'period_from', 'period_to', 'notes']
        widgets = {
            'client':      forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'amount':      forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}),
            'date':        forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'reference':   forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'period_from': forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'period_to':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'notes':       forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].queryset = Client.objects.filter(is_active=True)
        self.fields['period_from'].required = False
        self.fields['period_to'].required = False


class PayPeriodForm(forms.ModelForm):
    class Meta:
        model = PayPeriod
        fields = ['label', 'start_date', 'end_date', 'notes']
        widgets = {
            'label':      forms.TextInput(attrs={'class': 'form-control form-control-sm',
                                                  'placeholder': 'e.g. 16 Aug – 24 Aug 2024'}),
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'end_date':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'notes':      forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
        }


class PayPeriodEntryForm(forms.ModelForm):
    class Meta:
        model = PayPeriodEntry
        fields = ['days_as_driver', 'days_as_sideman', 'days_van_booked',
                  'gross_wage', 'deductions', 'advance_paid',
                  'salary_paid', 'payment_date', 'arrears', 'notes']
        widgets = {
            'days_as_driver':  forms.NumberInput(attrs={'class': 'form-control form-control-sm text-center', 'min': '0'}),
            'days_as_sideman': forms.NumberInput(attrs={'class': 'form-control form-control-sm text-center', 'min': '0'}),
            'days_van_booked': forms.NumberInput(attrs={'class': 'form-control form-control-sm text-center', 'min': '0'}),
            'gross_wage':      forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'}),
            'deductions':      forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'}),
            'advance_paid':    forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'}),
            'salary_paid':     forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01', 'min': '0'}),
            'payment_date':    forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
            'arrears':         forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}),
            'notes':           forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['payment_date'].required = False
        self.fields['notes'].required = False
