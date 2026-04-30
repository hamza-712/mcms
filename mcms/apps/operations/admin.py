from django.contrib import admin
from .models import (
    Client, ClientContract, Job,
    ClientPayment, VanHirePayment,
    PayPeriod, PayPeriodEntry,
)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'contact_name', 'contact_phone', 'is_active']
    list_filter  = ['is_active']
    search_fields = ['name', 'code']


class ClientContractInline(admin.TabularInline):
    model = ClientContract
    extra = 0
    fields = ['label', 'start_date', 'end_date', 'is_active',
              'service_rate', 'van_hire_rate', 'driver_day_rate', 'sideman_day_rate']


@admin.register(ClientContract)
class ClientContractAdmin(admin.ModelAdmin):
    list_display = ['label', 'client', 'start_date', 'end_date', 'is_active',
                    'service_rate', 'van_hire_rate']
    list_filter  = ['client', 'is_active']


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display  = ['date', 'client', 'vehicle', 'display_driver', 'display_sideman',
                     'invoice_amount', 'van_hire_cost', 'status', 'job_type']
    list_filter   = ['date', 'client', 'status', 'job_type', 'vehicle_owner']
    search_fields = ['driver__first_name', 'driver__last_name', 'driver_name',
                     'vehicle__registration', 'client__name']
    date_hierarchy = 'date'
    raw_id_fields  = ['driver', 'sideman', 'vehicle', 'contract']


@admin.register(ClientPayment)
class ClientPaymentAdmin(admin.ModelAdmin):
    list_display = ['client', 'amount', 'date', 'reference', 'period_from', 'period_to']
    list_filter  = ['client']
    date_hierarchy = 'date'


@admin.register(VanHirePayment)
class VanHirePaymentAdmin(admin.ModelAdmin):
    list_display = ['client', 'amount', 'date', 'reference', 'period_from', 'period_to']
    list_filter  = ['client']
    date_hierarchy = 'date'


class PayPeriodEntryInline(admin.TabularInline):
    model = PayPeriodEntry
    extra = 0
    fields = ['driver', 'days_as_driver', 'days_as_sideman', 'gross_wage',
              'deductions', 'advance_paid', 'salary_paid', 'payment_date', 'balance_display']
    readonly_fields = ['balance_display']

    def balance_display(self, obj):
        return f'£{obj.balance:.2f}'
    balance_display.short_description = 'Balance'


@admin.register(PayPeriod)
class PayPeriodAdmin(admin.ModelAdmin):
    list_display = ['label', 'start_date', 'end_date', 'status']
    list_filter  = ['status']
    inlines      = [PayPeriodEntryInline]
