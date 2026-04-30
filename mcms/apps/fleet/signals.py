"""
Fleet signals — mark MindMapCache rows as stale whenever fleet data changes.
The next page visit detects stale=True and rebuilds synchronously, then saves.
Subsequent visits read the fresh cached markdown instantly.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


def _stale_fleet():
    """Mark the fleet-level cache stale."""
    from .models import MindMapCache
    MindMapCache.objects.filter(
        map_type=MindMapCache.TYPE_FLEET, object_id__isnull=True
    ).update(is_stale=True)


def _stale_vehicle(vehicle_id):
    """Mark a specific vehicle cache + fleet cache stale."""
    from .models import MindMapCache
    MindMapCache.objects.filter(
        map_type=MindMapCache.TYPE_VEHICLE, object_id=vehicle_id
    ).update(is_stale=True)
    _stale_fleet()


def _stale_driver(driver_id):
    """Mark a specific driver cache + fleet cache stale."""
    from .models import MindMapCache
    MindMapCache.objects.filter(
        map_type=MindMapCache.TYPE_DRIVER, object_id=driver_id
    ).update(is_stale=True)
    _stale_fleet()


# ── Vehicle & its direct children ────────────────────────────────────────────

@receiver([post_save, post_delete], sender='fleet.Vehicle')
def on_vehicle_change(sender, instance, **kwargs):
    _stale_vehicle(instance.pk)


@receiver([post_save, post_delete], sender='fleet.VehicleDocument')
def on_vehicle_doc_change(sender, instance, **kwargs):
    _stale_vehicle(instance.vehicle_id)


@receiver([post_save, post_delete], sender='fleet.FuelLog')
def on_fuel_log_change(sender, instance, **kwargs):
    _stale_vehicle(instance.vehicle_id)


@receiver([post_save, post_delete], sender='fleet.VehicleExpense')
def on_expense_change(sender, instance, **kwargs):
    _stale_vehicle(instance.vehicle_id)


@receiver([post_save, post_delete], sender='fleet.DailyCheck')
def on_daily_check_change(sender, instance, **kwargs):
    _stale_vehicle(instance.vehicle_id)
    if instance.driver_id:
        _stale_driver(instance.driver_id)


@receiver([post_save, post_delete], sender='fleet.VehicleRoute')
def on_route_change(sender, instance, **kwargs):
    _stale_vehicle(instance.vehicle_id)
    if instance.driver_id:
        _stale_driver(instance.driver_id)


# ── Fine (linked to both vehicle and driver) ──────────────────────────────────

@receiver([post_save, post_delete], sender='fleet.Fine')
def on_fine_change(sender, instance, **kwargs):
    if instance.vehicle_id:
        _stale_vehicle(instance.vehicle_id)
    if instance.driver_id:
        _stale_driver(instance.driver_id)


# ── Driver & its direct children ─────────────────────────────────────────────

@receiver([post_save, post_delete], sender='fleet.Driver')
def on_driver_change(sender, instance, **kwargs):
    _stale_driver(instance.pk)


@receiver([post_save, post_delete], sender='fleet.DriverDocument')
def on_driver_doc_change(sender, instance, **kwargs):
    _stale_driver(instance.driver_id)


@receiver([post_save, post_delete], sender='fleet.DriverVehicleAssignment')
def on_assignment_change(sender, instance, **kwargs):
    _stale_driver(instance.driver_id)
    _stale_vehicle(instance.vehicle_id)


@receiver([post_save, post_delete], sender='fleet.LeaveRequest')
def on_leave_change(sender, instance, **kwargs):
    _stale_driver(instance.driver_id)


@receiver([post_save, post_delete], sender='fleet.WageRecord')
def on_wage_change(sender, instance, **kwargs):
    _stale_driver(instance.driver_id)


@receiver([post_save, post_delete], sender='fleet.Contract')
def on_contract_change(sender, instance, **kwargs):
    _stale_driver(instance.driver_id)


# ── Company documents (fleet-level only) ─────────────────────────────────────

@receiver([post_save, post_delete], sender='fleet.CompanyDocument')
def on_company_doc_change(sender, instance, **kwargs):
    _stale_fleet()
