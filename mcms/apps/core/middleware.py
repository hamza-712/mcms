"""
Middleware for the core app.
Includes audit logging, request tracking, and login-required middleware.
"""

import logging

logger = logging.getLogger('mcms.audit')


class AuditLoggingMiddleware:
    """
    Middleware to log audit trail for user actions.
    Tracks important operations for compliance and debugging.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log request
        try:
            if request.user.is_authenticated:
                logger.info(
                    f"User action: {request.method} {request.path}",
                    extra={
                        'user_id': getattr(request.user, 'id', None),
                        'username': getattr(request.user, 'email', None),
                        'method': request.method,
                        'path': request.path,
                    }
                )
        except Exception:
            logger.exception('Error in AuditLoggingMiddleware')

        response = self.get_response(request)
        return response


class LoginRequiredMiddleware:
    """Require login for all views except whitelisted paths."""

    EXEMPT_URLS = [
        '/login/',
        '/password-reset/',
        '/admin/',
        '/api/tracking/',
        '/health/',
        '/static/',
        '/media/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            if not request.user.is_authenticated:
                path = request.path
                if not any(path.startswith(url) for url in self.EXEMPT_URLS):
                    from django.shortcuts import redirect
                    return redirect(f'/login/?next={path}')
        except Exception:
            # If anything goes wrong, do not block the request
            logger.exception('Error in LoginRequiredMiddleware')
        return self.get_response(request)
