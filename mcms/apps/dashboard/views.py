"""Dashboard views."""

from datetime import date
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum


@login_required
def dashboard_home(request):
    from mcms.apps.invoices.models import Invoice, CustomInvoice
    from mcms.apps.customers.models import Customer

    today = date.today()

    total_invoices = Invoice.objects.count()
    today_invoices = Invoice.objects.filter(invoice_date=today).count()
    unpaid_invoices = Invoice.objects.filter(paid_by='NOT_PAID').count()
    active_customers = Customer.objects.count()

    recent_invoices = (
        Invoice.objects.select_related('customer', 'consignee')
        .order_by('-invoice_date', '-invoice_number')[:10]
    )
    # Custom invoices are a separate model — surface them on the dashboard too.
    recent_custom_invoices = (
        CustomInvoice.objects.order_by('-invoice_date', '-pk')[:10]
    )

    stats = {
        'total_invoices': total_invoices,
        'today_invoices': today_invoices,
        'unpaid_invoices': unpaid_invoices,
        'active_customers': active_customers,
        'total_custom_invoices': CustomInvoice.objects.count(),
    }

    return render(request, 'dashboard/index.html', {
        'stats': stats,
        'recent_invoices': recent_invoices,
        'recent_custom_invoices': recent_custom_invoices,
    })
