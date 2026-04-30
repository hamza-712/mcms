from django.contrib import admin
from .models import Contact


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'position', 'category', 'location', 'phone', 'email']
    list_filter = ['category', 'is_favourite']
    search_fields = ['name', 'company', 'position', 'location', 'phone', 'email']
