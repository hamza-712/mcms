"""Admin for dashboard."""
from django.contrib import admin
from .models import Dashboard

@admin.register(Dashboard)
class DashboardAdmin(admin.ModelAdmin):
    list_display = ('user_id', 'title', 'created_at')
