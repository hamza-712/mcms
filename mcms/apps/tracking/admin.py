"""Admin for tracking."""
from django.contrib import admin
from .models import TrackingEvent

@admin.register(TrackingEvent)
class TrackingEventAdmin(admin.ModelAdmin):
    list_display = ('shipment_id', 'event_type', 'location', 'created_at')
