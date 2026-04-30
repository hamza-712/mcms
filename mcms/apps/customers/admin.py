"""Admin registration for customers app."""

from django.contrib import admin
from .models import Customer, Consignee


class ConsigneeInline(admin.TabularInline):
    model = Consignee
    extra = 0
    fields = ('name', 'destination', 'mobile', 'state', 'district')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'mobile', 'postcode', 'town', 'balance', 'created_at')
    search_fields = ('name', 'mobile', 'email', 'postcode')
    list_filter = ('country', 'created_at')
    inlines = [ConsigneeInline]


@admin.register(Consignee)
class ConsigneeAdmin(admin.ModelAdmin):
    list_display = ('name', 'customer', 'destination', 'state', 'district', 'mobile')
    search_fields = ('name', 'mobile', 'customer__name')
    list_filter = ('destination', 'state')
    raw_id_fields = ('customer',)
