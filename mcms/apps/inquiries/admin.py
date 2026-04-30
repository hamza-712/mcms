"""Admin for inquiries."""
from django.contrib import admin
from .models import Inquiry, BookingRequest


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('subject', 'customer', 'category', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('subject', 'customer__email', 'reference_no')


@admin.register(BookingRequest)
class BookingRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'sender_name', 'receiver_name', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('sender_name', 'receiver_name', 'customer__email')
    readonly_fields = ('created_at', 'updated_at')
