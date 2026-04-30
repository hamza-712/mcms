"""Forms for customers app."""

from django import forms
from .models import Customer, Consignee


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = [
            'name', 'postcode', 'house_no', 'street_name', 'town',
            'country', 'mobile', 'home_tel', 'email',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full name'}),
            'postcode': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Postcode'}),
            'house_no': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'House No.'}),
            'street_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Street name'}),
            'town': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Town / City'}),
            'country': forms.Select(attrs={'class': 'form-select'}),
            'mobile': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mobile'}),
            'home_tel': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Home telephone'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Email'}),
        }


class ConsigneeForm(forms.ModelForm):
    class Meta:
        model = Consignee
        fields = [
            'customer', 'name', 'state', 'district', 'taluka',
            'town_village', 'pin_code', 'address', 'destination',
            'mobile', 'home_tel', 'email',
        ]
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full name'}),
            'state': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'State / Province'}),
            'district': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'District'}),
            'taluka': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Taluka'}),
            'town_village': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Town / Village'}),
            'pin_code': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Pin / Zip Code'}),
            'address': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Full address'}),
            'destination': forms.Select(attrs={'class': 'form-select'}),
            'mobile': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mobile'}),
            'home_tel': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Home telephone'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Email'}),
        }
