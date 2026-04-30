"""Admin for invoices."""

from django.contrib import admin
from .models import Invoice, InvoiceItem, CustomInvoice, CustomInvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0
    fields = ('description', 'quantity', 'unit_price', 'total_amount')
    readonly_fields = ('total_amount',)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        'invoice_number', 'invoice_date', 'customer', 'consignee',
        'parcel_by', 'total_boxes', 'total_amount', 'paid_by', 'status',
    )
    list_filter = ('parcel_by', 'paid_by', 'status', 'invoice_date')
    search_fields = ('invoice_number', 'customer__name', 'consignee__name', 'reference_no')
    date_hierarchy = 'invoice_date'
    raw_id_fields = ('customer', 'consignee')
    inlines = [InvoiceItemInline]
    readonly_fields = ('invoice_number',)


class CustomInvoiceItemInline(admin.TabularInline):
    model = CustomInvoiceItem
    extra = 0
    fields = ('description', 'quantity', 'unit_price')


@admin.register(CustomInvoice)
class CustomInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'invoice_date', 'from_company_name', 'to_company_name', 'status', 'grand_total')
    list_filter = ('status', 'invoice_date')
    search_fields = ('invoice_number', 'from_company_name', 'to_company_name')
    inlines = [CustomInvoiceItemInline]
    readonly_fields = ('invoice_number',)
