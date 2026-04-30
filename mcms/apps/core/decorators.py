from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            if getattr(request.user, 'role', None) in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard')
        return wrapper
    return decorator


def admin_required(view_func):
    return role_required('ADMIN')(view_func)


def staff_required(view_func):
    return role_required('ADMIN', 'STAFF')(view_func)


def agent_or_staff_required(view_func):
    return role_required('ADMIN', 'STAFF', 'AGENT_UK', 'AGENT_PK')(view_func)
