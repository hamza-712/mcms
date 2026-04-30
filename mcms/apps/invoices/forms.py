"""Forms for invoices app."""

from django import forms
from django.forms import inlineformset_factory
from .models import Invoice, InvoiceItem, CustomInvoice, CustomInvoiceItem


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = [
            'invoice_date', 'destination', 'parcel_by', 'reference_no',
            'dim_l', 'dim_h', 'dim_w', 'total_boxes',
            'weight_non_elec', 'rate_non_elec',
            'weight_elec', 'rate_elec',
            'box_weight', 'rate_box',
            'box_charge', 'other_charge', 'discount',
            'custom_duty',
            'paid_by', 'paid_amount', 'parcel_value', 'parcel_currency',
            'is_fragile', 'is_online_order',
            'customer', 'consignee',
            'status',
        ]
        widgets = {
            'invoice_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'destination': forms.Select(attrs={'class': 'form-select'}),
            'parcel_by': forms.Select(attrs={'class': 'form-select'}),
            'reference_no': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Reference No.'}),
            'dim_l': forms.NumberInput(attrs={'class': 'form-input dim-field', 'step': '0.01'}),
            'dim_h': forms.NumberInput(attrs={'class': 'form-input dim-field', 'step': '0.01'}),
            'dim_w': forms.NumberInput(attrs={'class': 'form-input dim-field', 'step': '0.01'}),
            'total_boxes': forms.NumberInput(attrs={'class': 'form-input', 'min': '1'}),
            'weight_non_elec': forms.NumberInput(attrs={'class': 'form-input weight-field', 'step': '0.01'}),
            'rate_non_elec': forms.NumberInput(attrs={'class': 'form-input rate-field', 'step': '0.01'}),
            'weight_elec': forms.NumberInput(attrs={'class': 'form-input weight-field', 'step': '0.01'}),
            'rate_elec': forms.NumberInput(attrs={'class': 'form-input rate-field', 'step': '0.01'}),
            'box_weight': forms.NumberInput(attrs={'class': 'form-input weight-field', 'step': '0.01'}),
            'rate_box': forms.NumberInput(attrs={'class': 'form-input rate-field', 'step': '0.01'}),
            'box_charge': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'other_charge': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'discount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'custom_duty': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'paid_by': forms.Select(attrs={'class': 'form-select'}),
            'paid_amount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'parcel_value': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'parcel_currency': forms.Select(attrs={'class': 'form-select'}),
            'is_fragile': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'is_online_order': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'consignee': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['description', 'quantity', 'unit_price']
        widgets = {
            'description': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Item description'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-input', 'min': '1'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
        }


InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    extra=1,
    can_delete=True,
)


# ---------------------------------------------------------------------------
# Custom Invoice Forms
# ---------------------------------------------------------------------------

class CustomInvoiceForm(forms.ModelForm):
    class Meta:
        model = CustomInvoice
        fields = [
            'invoice_date', 'due_date_enabled', 'due_date', 'status',
            'from_company_name', 'from_company_type', 'from_account_no', 'from_sort_code', 'from_address',
            'to_company_name', 'to_company_type', 'to_account_no', 'to_sort_code', 'to_address',
            'description', 'vat_rate', 'notes',
        ]
        widgets = {
            'invoice_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_due_date_enabled'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'from_company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'from_company_type': forms.Select(attrs={'class': 'form-select'}),
            'from_account_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12345678'}),
            'from_sort_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00-00-00'}),
            'from_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'to_company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'to_company_type': forms.Select(attrs={'class': 'form-select'}),
            'to_account_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12345678'}),
            'to_sort_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00-00-00'}),
            'to_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'vat_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class CustomInvoiceItemForm(forms.ModelForm):
    class Meta:
        model = CustomInvoiceItem
        fields = ['description', 'quantity', 'unit_price']
        widgets = {
            'description': forms.TextInput(attrs={'class': 'form-control ci-desc', 'placeholder': 'Description'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control ci-qty', 'step': '0.01', 'min': '0'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control ci-price', 'step': '0.01', 'min': '0'}),
        }


CustomInvoiceItemFormSet = inlineformset_factory(
    CustomInvoice,
    CustomInvoiceItem,
    form=CustomInvoiceItemForm,
    extra=3,
    can_delete=True,
    min_num=1,
)
