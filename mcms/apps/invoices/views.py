"""Views for invoices app."""

from datetime import date, timedelta
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template.loader import render_to_string
from .models import Invoice, InvoiceItem, CustomInvoice, CustomInvoiceItem
from .forms import (
    InvoiceForm, InvoiceItemFormSet, InvoiceItemForm,
    CustomInvoiceForm, CustomInvoiceItemFormSet,
)


@login_required
def invoice_list(request):
    # Default date range: last 30 days
    today = date.today()
    date_from = request.GET.get('date_from') or (today - timedelta(days=30)).isoformat()
    date_to = request.GET.get('date_to') or today.isoformat()

    qs = Invoice.objects.select_related('customer', 'consignee').order_by('-invoice_date', '-invoice_number')

    try:
        qs = qs.filter(invoice_date__gte=date_from, invoice_date__lte=date_to)
    except Exception:
        pass

    return render(request, 'invoices/list.html', {
        'invoices': qs,
        'date_from': date_from,
        'date_to': date_to,
        'total_count': qs.count(),
    })


@login_required
def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save(commit=False)
            invoice.created_by = request.user
            invoice.save()
            formset.instance = invoice
            formset.save()
            messages.success(request, f'Invoice INV-{invoice.invoice_number} created.')
            return redirect('invoices:detail', pk=invoice.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = InvoiceForm(initial={'invoice_date': date.today()})
        formset = InvoiceItemFormSet()

    return render(request, 'invoices/create.html', {
        'form': form,
        'formset': formset,
    })


@login_required
def invoice_detail(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer', 'consignee', 'created_by'),
        pk=pk,
    )
    items = invoice.items.all()
    return render(request, 'invoices/detail.html', {'invoice': invoice, 'items': items})


@login_required
def invoice_edit(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f'Invoice INV-{invoice.invoice_number} updated.')
            return redirect('invoices:detail', pk=invoice.pk)
    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)

    return render(request, 'invoices/create.html', {
        'form': form,
        'formset': formset,
        'invoice': invoice,
        'editing': True,
    })


# ─── HTMX partials ────────────────────────────────────────────────────────────

@login_required
def invoice_item_add(request, pk):
    """HTMX: add item row to invoice."""
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        form = InvoiceItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.invoice = invoice
            item.save()
        return redirect('invoices:detail', pk=pk)
    form = InvoiceItemForm()
    return render(request, 'invoices/_item_form.html', {'form': form, 'invoice': invoice})


@login_required
def invoice_item_delete(request, item_pk):
    """HTMX: delete an invoice item."""
    item = get_object_or_404(InvoiceItem, pk=item_pk)
    invoice_pk = item.invoice_id
    if request.method == 'POST':
        item.delete()
    return redirect('invoices:detail', pk=invoice_pk)


# ---------------------------------------------------------------------------
# Invoice Type Selector
# ---------------------------------------------------------------------------

@login_required
def invoice_select_type(request):
    """Let user choose between Parcel Booking and Custom Invoice."""
    return render(request, 'invoices/select_type.html')


# ---------------------------------------------------------------------------
# Custom Invoice Views
# ---------------------------------------------------------------------------

@login_required
def custom_invoice_list(request):
    qs = CustomInvoice.objects.all()
    status = request.GET.get('status', '')
    if status:
        qs = qs.filter(status=status)
    return render(request, 'invoices/custom_list.html', {
        'invoices': qs,
        'status_filter': status,
        'statuses': CustomInvoice.Status.choices,
    })


@login_required
def custom_invoice_create(request):
    if request.method == 'POST':
        form = CustomInvoiceForm(request.POST)
        formset = CustomInvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            inv = form.save(commit=False)
            inv.created_by = request.user
            inv.save()
            formset.instance = inv
            formset.save()
            messages.success(request, f'Invoice {inv.invoice_number} created.')
            return redirect('invoices:custom_detail', pk=inv.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomInvoiceForm(initial={'invoice_date': date.today(), 'vat_rate': 20})
        formset = CustomInvoiceItemFormSet()
    return render(request, 'invoices/custom_form.html', {
        'form': form, 'formset': formset, 'title': 'New Custom Invoice',
    })


@login_required
def custom_invoice_edit(request, pk):
    inv = get_object_or_404(CustomInvoice, pk=pk)
    if request.method == 'POST':
        form = CustomInvoiceForm(request.POST, instance=inv)
        formset = CustomInvoiceItemFormSet(request.POST, instance=inv)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f'Invoice {inv.invoice_number} updated.')
            return redirect('invoices:custom_detail', pk=inv.pk)
    else:
        form = CustomInvoiceForm(instance=inv)
        formset = CustomInvoiceItemFormSet(instance=inv)
    return render(request, 'invoices/custom_form.html', {
        'form': form, 'formset': formset, 'invoice': inv,
        'title': f'Edit {inv.invoice_number}',
    })


@login_required
def custom_invoice_detail(request, pk):
    inv = get_object_or_404(CustomInvoice, pk=pk)
    return render(request, 'invoices/custom_detail.html', {'invoice': inv})


@login_required
def custom_invoice_pdf(request, pk):
    """Render invoice as PDF using WeasyPrint."""
    import base64
    import os

    inv = get_object_or_404(CustomInvoice, pk=pk)

    # Embed logo images as base64 data URIs so WeasyPrint never needs HTTP
    def _b64_img(path):
        try:
            with open(path, 'rb') as f:
                data = base64.b64encode(f.read()).decode()
            ext = os.path.splitext(path)[1].lstrip('.').lower()
            mime = 'image/png' if ext == 'png' else f'image/{ext}'
            return f'data:{mime};base64,{data}'
        except FileNotFoundError:
            return ''

    base = '/app'  # Docker working dir
    ctx = {
        'invoice': inv,
        'logo_src':   _b64_img(os.path.join(base, '2.png')),
        'footer_src': _b64_img(os.path.join(base, '1.png')),
    }

    html = render_to_string('invoices/custom_pdf.html', ctx)
    try:
        from weasyprint import HTML
        pdf = HTML(string=html).write_pdf()
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'filename="{inv.invoice_number}.pdf"'
        return response
    except Exception as e:
        messages.error(request, f'PDF generation failed: {e}')
        return redirect('invoices:custom_detail', pk=pk)
