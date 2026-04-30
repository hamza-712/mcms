from django import template

register = template.Library()


@register.filter
def has_role(user, role):
    """Usage: {% if user|has_role:'ADMIN' %}"""
    if not user:
        return False
    if getattr(user, 'is_superuser', False):
        return True
    return getattr(user, 'role', None) == role


@register.filter
def has_any_role(user, roles):
    """Usage: {% if user|has_any_role:'ADMIN,STAFF' %}"""
    if not user:
        return False
    if getattr(user, 'is_superuser', False):
        return True
    role_list = [r.strip() for r in roles.split(',')]
    return getattr(user, 'role', None) in role_list
