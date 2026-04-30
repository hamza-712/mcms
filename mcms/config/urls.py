"""
URL Configuration for MCMS project.
"""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include

urlpatterns = [
    # Core (health, auth, profile)
    path('', include('mcms.apps.core.urls', namespace='core')),

    # Admin panel
    path('admin/', admin.site.urls),

    # Dashboard
    path('dashboard/', include('mcms.apps.dashboard.urls', namespace='dashboard')),

    # Main business apps (template views)
    path('invoices/', include('mcms.apps.invoices.urls', namespace='invoices')),
    path('customers/', include('mcms.apps.customers.urls', namespace='customers')),
    path('catalog/', include('mcms.apps.catalog.urls', namespace='catalog')),

    # REST Framework auth
    path('api/v1/auth/', include('rest_framework.urls')),

    # JSON API endpoints (autocomplete etc.)
    path('api/v1/catalog/', include('mcms.apps.catalog.api_urls')),
    path('api/v1/customers/', include('mcms.apps.customers.api_urls')),

    # Stub apps (not yet implemented as template views)
    path('api/v1/quotes/', include('mcms.apps.quotes.urls', namespace='quotes')),
    path('api/v1/orders/', include('mcms.apps.orders.urls', namespace='orders')),
    path('api/v1/collections/', include('mcms.apps.collections.urls', namespace='collections')),
    path('api/v1/shipments/', include('mcms.apps.shipments.urls', namespace='shipments')),
    path('api/v1/tracking/', include('mcms.apps.tracking.urls', namespace='tracking')),
    path('api/v1/inquiries/', include('mcms.apps.inquiries.urls', namespace='inquiries')),
    path('api/v1/reports/', include('mcms.apps.reports.urls', namespace='reports')),
    path('fleet/', include('mcms.apps.fleet.urls', namespace='fleet')),
    path('operations/', include('mcms.apps.operations.urls', namespace='operations')),
    path('contacts/', include('mcms.apps.contacts.urls', namespace='contacts')),
    path('api/v1/notifications/', include('mcms.apps.notifications.urls', namespace='notifications')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass

# Custom admin site configuration
admin.site.site_header = "Cargo Management System"
admin.site.site_title = "MCMS Admin"
admin.site.index_title = "Welcome to MCMS Administration"
