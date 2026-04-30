from .models import AuditLog


def log_action(user, action, instance, changes=None, ip_address=None):
    """Create an audit log entry. Call this from views/signals when data changes."""
    AuditLog.objects.create(
        user=user,
        action=action,
        model_name=instance.__class__.__name__,
        object_id=str(getattr(instance, 'pk', '')),
        object_repr=str(instance)[:200],
        changes=changes or {},
        ip_address=ip_address,
    )
