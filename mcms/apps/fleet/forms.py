"""Forms for fleet management."""

from django import forms
from .models import (
    Vehicle, VehicleDocument, FuelLog, VehicleExpense,
    Fine, Driver, DriverDocument, DriverVehicleAssignment,
    LeaveRequest, LeaveEntitlement, WageRecord,
    Contract, CompanyDocument, AlertConfiguration,
    DailyCheck, DailyCheckItem, CheckPhoto, DEFAULT_CHECKLIST,
)


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['name', 'registration', 'make', 'model', 'year', 'colour', 'vin', 'status', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'registration': forms.TextInput(attrs={'style': 'text-transform:uppercase'}),
        }


class VehicleDocumentForm(forms.ModelForm):
    class Meta:
        model = VehicleDocument
        fields = ['category', 'title', 'file', 'issue_date', 'expiry_date', 'issued_by', 'notes']
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class FuelLogForm(forms.ModelForm):
    class Meta:
        model = FuelLog
        fields = ['vehicle', 'driver', 'date', 'litres', 'amount', 'vat_amount', 'mileage_at_fill', 'receipt', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class VehicleExpenseForm(forms.ModelForm):
    class Meta:
        model = VehicleExpense
        fields = ['vehicle', 'category', 'date', 'amount', 'supplier', 'description', 'receipt']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 2}),
        }


class FineForm(forms.ModelForm):
    class Meta:
        model = Fine
        fields = [
            'vehicle', 'driver', 'fine_type', 'reference_number',
            'incident_date', 'due_date', 'amount', 'status',
            'paid_amount', 'paid_date', 'paid_by',
            'charge_to_driver', 'deduction_type', 'spread_weeks', 'notes',
        ]
        widgets = {
            'incident_date': forms.DateInput(attrs={'type': 'date'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'paid_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class DriverForm(forms.ModelForm):
    class Meta:
        model = Driver
        fields = [
            'first_name', 'last_name', 'date_of_birth', 'photo',
            'phone', 'email', 'address', 'postcode',
            'emergency_contact_name', 'emergency_contact_phone',
            'join_date', 'employment_type', 'probation_end_date', 'status',
            'rate_type', 'daily_rate',
            'ni_number', 'tax_code', 'bank_sort_code', 'bank_account_number',
            'licence_number', 'licence_expiry', 'licence_categories',
            'dbs_check_date', 'dbs_expiry', 'right_to_work_expiry',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'join_date': forms.DateInput(attrs={'type': 'date'}),
            'probation_end_date': forms.DateInput(attrs={'type': 'date'}),
            'licence_expiry': forms.DateInput(attrs={'type': 'date'}),
            'dbs_check_date': forms.DateInput(attrs={'type': 'date'}),
            'dbs_expiry': forms.DateInput(attrs={'type': 'date'}),
            'right_to_work_expiry': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }


class DriverDocumentForm(forms.ModelForm):
    class Meta:
        model = DriverDocument
        fields = ['category', 'title', 'file', 'issue_date', 'expiry_date', 'notes']
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class DriverVehicleAssignmentForm(forms.ModelForm):
    class Meta:
        model = DriverVehicleAssignment
        fields = ['vehicle', 'assigned_date', 'end_date', 'is_current', 'notes']
        widgets = {
            'assigned_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['driver', 'leave_type', 'start_date', 'end_date', 'days', 'is_paid', 'reason', 'notes']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'reason': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class LeaveEntitlementForm(forms.ModelForm):
    class Meta:
        model = LeaveEntitlement
        fields = ['driver', 'year', 'annual_days', 'carried_over', 'days_taken']


class WageRecordForm(forms.ModelForm):
    class Meta:
        model = WageRecord
        fields = [
            'driver', 'period_start', 'period_end',
            'days_as_driver', 'days_as_sideman',
            'rate_type', 'daily_rate',
            'bonus', 'advance_deductions',
            'other_deductions', 'other_deductions_note',
            'status', 'notes',
        ]
        widgets = {
            'period_start': forms.DateInput(attrs={'type': 'date'}),
            'period_end': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Fine deductions are computed separately from linked fines
        self.fields['fine_deductions_display'] = forms.DecimalField(
            required=False, label='Fine Deductions (auto)',
            widget=forms.TextInput(attrs={'readonly': True}),
        )


class ContractForm(forms.ModelForm):
    class Meta:
        model = Contract
        fields = [
            'contract_type', 'title', 'counterparty', 'driver',
            'start_date', 'end_date', 'renewal_notice_days',
            'contract_value', 'file', 'status', 'notes',
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class CompanyDocumentForm(forms.ModelForm):
    class Meta:
        model = CompanyDocument
        fields = ['category', 'title', 'file', 'issuing_body', 'issue_date', 'expiry_date', 'renewal_date', 'notes']
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'renewal_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class AlertConfigurationForm(forms.ModelForm):
    class Meta:
        model = AlertConfiguration
        fields = ['doc_type', 'light_amber_days', 'full_amber_days', 'red_days', 'email_enabled', 'dashboard_enabled']


class DailyCheckForm(forms.ModelForm):
    class Meta:
        model = DailyCheck
        fields = ['vehicle', 'driver', 'check_date', 'odometer', 'fuel_level', 'notes']
        widgets = {
            'check_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }
