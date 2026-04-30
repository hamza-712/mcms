"""Forms for catalog app."""

from django import forms
from .models import Item


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['name', 'default_unit_price']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Item name (e.g. CLOTHES, ELECTRONICS)',
                'style': 'text-transform: uppercase;',
            }),
            'default_unit_price': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': '0.00',
                'step': '0.01',
            }),
        }

    def clean_name(self):
        return self.cleaned_data['name'].upper().strip()
