from django import forms
from .models import Contact

_INPUT = 'form-control'
_SELECT = 'form-select'


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = [
            'name', 'company', 'position', 'category',
            'location', 'address', 'phone', 'phone_alt',
            'email', 'website', 'notes', 'is_favourite',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': _INPUT}),
            'company': forms.TextInput(attrs={'class': _INPUT}),
            'position': forms.TextInput(attrs={'class': _INPUT}),
            'category': forms.Select(attrs={'class': _SELECT}),
            'location': forms.TextInput(attrs={'class': _INPUT, 'placeholder': 'e.g. Birmingham'}),
            'address': forms.Textarea(attrs={'class': _INPUT, 'rows': 3}),
            'phone': forms.TextInput(attrs={'class': _INPUT, 'placeholder': '+44 ...'}),
            'phone_alt': forms.TextInput(attrs={'class': _INPUT}),
            'email': forms.EmailInput(attrs={'class': _INPUT}),
            'website': forms.URLInput(attrs={'class': _INPUT}),
            'notes': forms.Textarea(attrs={'class': _INPUT, 'rows': 3}),
            'is_favourite': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
