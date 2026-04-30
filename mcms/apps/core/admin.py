"""Admin registration for core app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django import forms
from django.utils.translation import gettext_lazy as _

from .models import User, Branch, AuditLog


class UserCreationForm(forms.ModelForm):
	password1 = forms.CharField(label=_('Password'), widget=forms.PasswordInput)
	password2 = forms.CharField(label=_('Password confirmation'), widget=forms.PasswordInput)

	class Meta:
		model = User
		fields = ('email', 'first_name', 'last_name', 'role', 'branch')

	def clean_password2(self):
		p1 = self.cleaned_data.get('password1')
		p2 = self.cleaned_data.get('password2')
		if p1 and p2 and p1 != p2:
			raise forms.ValidationError('Passwords do not match')
		return p2

	def save(self, commit=True):
		user = super().save(commit=False)
		user.set_password(self.cleaned_data['password1'])
		if commit:
			user.save()
		return user


class UserAdmin(DjangoUserAdmin):
	add_form = UserCreationForm
	model = User
	list_display = ('email', 'first_name', 'last_name', 'role', 'branch', 'is_active')
	list_filter = ('role', 'is_active')
	fieldsets = (
		(None, {'fields': ('email', 'password')}),
		(_('Personal info'), {'fields': ('first_name', 'last_name', 'phone', 'avatar', 'branch')}),
		(_('Permissions'), {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
		(_('Important dates'), {'fields': ('last_login', 'date_joined')}),
	)
	add_fieldsets = (
		(None, {'classes': ('wide',), 'fields': ('email', 'first_name', 'last_name', 'password1', 'password2', 'role', 'branch')}),
	)
	search_fields = ('email', 'first_name', 'last_name')
	ordering = ('email',)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
	list_display = ('name', 'city', 'postcode', 'is_active')
	search_fields = ('name', 'city')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
	list_display = ('timestamp', 'user', 'action', 'model_name', 'object_id')
	list_filter = ('action', 'model_name')
	search_fields = ('object_repr', 'user__email')
	readonly_fields = [f.name for f in AuditLog._meta.fields]


admin.site.register(User, UserAdmin)
