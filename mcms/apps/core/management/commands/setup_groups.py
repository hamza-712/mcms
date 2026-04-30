from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

ROLE_PERMISSIONS = {
    'ADMIN': {
        'core.user': ['view', 'add', 'change', 'delete'],
        'core.branch': ['view', 'add', 'change', 'delete'],
        'core.auditlog': ['view'],
        'customers.customer': ['view', 'add', 'change', 'delete'],
        'quotes.quote': ['view', 'add', 'change', 'delete'],
        'orders.order': ['view', 'add', 'change', 'delete'],
        'invoices.invoice': ['view', 'add', 'change', 'delete'],
        'collections.collection': ['view', 'add', 'change', 'delete'],
        'shipments.shipment': ['view', 'add', 'change', 'delete'],
        'tracking.trackingevent': ['view', 'add', 'change', 'delete'],
        'fleet.vehicle': ['view', 'add', 'change', 'delete'],
        'catalog.item': ['view', 'add', 'change', 'delete'],
        'inquiries.inquiry': ['view', 'add', 'change', 'delete'],
    },
    'STAFF': {
        'customers.customer': ['view', 'add', 'change'],
        'quotes.quote': ['view', 'add', 'change'],
        'orders.order': ['view', 'add', 'change'],
        'invoices.invoice': ['view', 'add', 'change'],
        'collections.collection': ['view', 'add', 'change'],
        'shipments.shipment': ['view', 'add', 'change'],
        'tracking.trackingevent': ['view', 'add'],
        'catalog.item': ['view'],
        'inquiries.inquiry': ['view', 'add', 'change'],
    },
    'AGENT_UK': {
        'customers.customer': ['view', 'add', 'change'],
        'quotes.quote': ['view', 'add', 'change'],
        'orders.order': ['view', 'add'],
        'shipments.shipment': ['view'],
        'tracking.trackingevent': ['view'],
        'inquiries.inquiry': ['view', 'add', 'change'],
        'catalog.item': ['view'],
    },
    'AGENT_PK': {
        'customers.customer': ['view'],
        'quotes.quote': ['view'],
        'orders.order': ['view', 'change'],
        'shipments.shipment': ['view', 'add', 'change'],
        'tracking.trackingevent': ['view', 'add'],
        'collections.collection': ['view', 'change'],
        'catalog.item': ['view'],
    },
    'DRIVER': {
        'collections.collection': ['view', 'change'],
        'tracking.trackingevent': ['view', 'add'],
        'orders.order': ['view'],
    },
    'CUSTOMER': {
        'quotes.quote': ['view', 'add'],
        'orders.order': ['view'],
        'invoices.invoice': ['view'],
        'tracking.trackingevent': ['view'],
        'inquiries.inquiry': ['view', 'add'],
    },
}


def _get_permission(app_label, model_name, action):
    try:
        ct = ContentType.objects.get(app_label=app_label, model=model_name)
        return Permission.objects.get(content_type=ct, codename=f'{action}_{model_name}')
    except (ContentType.DoesNotExist, Permission.DoesNotExist):
        return None


class Command(BaseCommand):
    help = 'Create default groups and assign permissions based on role'

    def handle(self, *args, **options):
        for role_name, model_perms in ROLE_PERMISSIONS.items():
            group, created = Group.objects.get_or_create(name=role_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created group: {role_name}'))
            else:
                self.stdout.write(f'Group exists:  {role_name}')

            assigned = 0
            skipped = 0
            for model_path, actions in model_perms.items():
                app_label, model_name = model_path.split('.')
                for action in actions:
                    perm = _get_permission(app_label, model_name, action)
                    if perm:
                        group.permissions.add(perm)
                        assigned += 1
                    else:
                        skipped += 1

            self.stdout.write(
                f'  -> {assigned} permissions assigned, {skipped} skipped (model not migrated yet)'
            )

        self.stdout.write(self.style.SUCCESS('\nGroup setup complete.'))
