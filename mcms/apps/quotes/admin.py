"""Admin registration for quotes app."""

from django.contrib import admin
from .models import Quote


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ('reference', 'customer_name', 'amount', 'status', 'created_at')
    search_fields = ('reference', 'customer_name')
    list_filter = ('status', 'created_at')
