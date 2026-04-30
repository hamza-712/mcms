"""Operations views — jobs, clients, accounts, ledger."""

import json
from decimal import Decimal
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    Client, ClientContract, Job,
    ClientPayment, VanHirePayment,
    PayPeriod, PayPeriodEntry,
)
from .forms import JobQuickForm, ClientPaymentForm, VanHirePaymentForm


# ── Helpers ────────────────────────────────────────────────────────────────

def _dec(val):
    return val or Decimal('0')


# ── Job entry (fast daily entry) ───────────────────────────────────────────

@login_required
def job_entry(request):
    """
    Fast daily job entry page.
    GET:  show form + today's jobs.
    POST: save job, redirect back (form resets, preserves date/client/vehicle).
    """
    date_str = request.GET.get('date') or str(timezone.localdate())
    try:
        selected_date = date.fromisoformat(date_str)
    except ValueError:
        selected_date = timezone.localdate()

    if request.method == 'POST':
        form = JobQuickForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.created_by = request.user
            job.save()
            messages.success(request, f'Job saved: {job}')
            # Redirect to same date/client/vehicle so next entry is pre-seeded
            params = f'?date={job.date}'
            if job.client_id:
                params += f'&client={job.client_id}'
            if job.vehicle_id:
                params += f'&vehicle={job.vehicle_id}'
            return redirect(f'/operations/jobs/entry/{params}')
        # If invalid, fall through and re-render with errors
    else:
        # Pre-fill from query params (for sticky client/vehicle after save)
        initial = {'date': selected_date}
        if request.GET.get('client'):
            initial['client'] = request.GET['client']
        if request.GET.get('vehicle'):
            initial['vehicle'] = request.GET['vehicle']
        form = JobQuickForm(initial=initial)

    # Jobs already entered for selected date
    day_jobs = (
        Job.objects
        .filter(date=selected_date)
        .select_related('client', 'vehicle', 'driver', 'sideman')
        .order_by('created_at')
    )

    # Totals for the day
    day_totals = day_jobs.aggregate(
        revenue=Sum('invoice_amount'),
        van_hire=Sum('van_hire_cost'),
    )

    # Contract data as JSON for JS auto-fill
    contracts_data = {}
    for c in ClientContract.objects.filter(is_active=True).select_related('client'):
        contracts_data.setdefault(str(c.client_id), []).append({
            'id': c.id,
            'label': c.label,
            'service_rate': float(c.service_rate),
            'service_vat_rate': float(c.service_vat_rate),
            'van_hire_rate': float(c.van_hire_rate),
            'van_hire_vat_rate': float(c.van_hire_vat_rate),
            'driver_day_rate': float(c.driver_day_rate),
            'sideman_day_rate': float(c.sideman_day_rate),
        })

    return render(request, 'operations/job_entry.html', {
        'form': form,
        'selected_date': selected_date,
        'day_jobs': day_jobs,
        'day_totals': day_totals,
        'contracts_json': json.dumps(contracts_data),
        'title': f'Job Entry — {selected_date.strftime("%d %b %Y")}',
    })


@login_required
@require_POST
def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    d = job.date
    job.delete()
    messages.success(request, 'Job deleted.')
    return redirect(f'/operations/jobs/entry/?date={d}')


# ── Job list (search + filter) ─────────────────────────────────────────────

@login_required
def job_list(request):
    qs = Job.objects.select_related('client', 'vehicle', 'driver', 'sideman', 'contract')

    # Filters
    date_from = request.GET.get('from')
    date_to   = request.GET.get('to')
    client_id = request.GET.get('client')
    vehicle_id = request.GET.get('vehicle')
    driver_id  = request.GET.get('driver')
    job_type   = request.GET.get('job_type')
    status     = request.GET.get('status')
    q          = request.GET.get('q', '').strip()

    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if client_id:
        qs = qs.filter(client_id=client_id)
    if vehicle_id:
        qs = qs.filter(vehicle_id=vehicle_id)
    if driver_id:
        qs = qs.filter(Q(driver_id=driver_id) | Q(sideman_id=driver_id))
    if job_type:
        qs = qs.filter(job_type=job_type)
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(driver__first_name__icontains=q) |
            Q(driver__last_name__icontains=q) |
            Q(driver_name__icontains=q) |
            Q(vehicle__registration__icontains=q) |
            Q(vehicle__name__icontains=q) |
            Q(notes__icontains=q)
        )

    qs = qs.order_by('-date', '-created_at')

    # Aggregates for filtered set
    totals = qs.aggregate(
        total_revenue=Sum('invoice_amount'),
        total_van_hire=Sum('van_hire_cost'),
        job_count=Count('id'),
    )
    totals['net_revenue'] = (
        _dec(totals['total_revenue']) - _dec(totals['total_van_hire'])
    )

    from mcms.apps.fleet.models import Vehicle, Driver
    return render(request, 'operations/job_list.html', {
        'jobs': qs[:500],  # cap at 500 rows for performance
        'totals': totals,
        'clients': Client.objects.filter(is_active=True),
        'vehicles': Vehicle.objects.filter(status='active').order_by('name'),
        'drivers': Driver.objects.filter(status='active').order_by('first_name'),
        'job_type_choices': Job.JobType.choices,
        'status_choices': Job.Status.choices,
        'filters': {
            'from': date_from or '',
            'to': date_to or '',
            'client': client_id or '',
            'vehicle': vehicle_id or '',
            'driver': driver_id or '',
            'job_type': job_type or '',
            'status': status or '',
            'q': q,
        },
        'title': 'Job Records',
    })


@login_required
def job_edit(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        form = JobQuickForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, 'Job updated.')
            return redirect('operations:job_list')
    else:
        form = JobQuickForm(instance=job)

    contracts_data = {}
    for c in ClientContract.objects.filter(is_active=True).select_related('client'):
        contracts_data.setdefault(str(c.client_id), []).append({
            'id': c.id,
            'label': c.label,
            'service_rate': float(c.service_rate),
            'service_vat_rate': float(c.service_vat_rate),
            'van_hire_rate': float(c.van_hire_rate),
            'van_hire_vat_rate': float(c.van_hire_vat_rate),
        })

    return render(request, 'operations/job_edit.html', {
        'form': form,
        'job': job,
        'contracts_json': json.dumps(contracts_data),
        'title': f'Edit Job — {job}',
    })


# ── Clients ────────────────────────────────────────────────────────────────

@login_required
def client_list(request):
    clients = Client.objects.filter(is_active=True).prefetch_related('contracts', 'jobs')

    # Build ledger summary per client
    summary = []
    for c in clients:
        invoiced  = c.jobs.aggregate(t=Sum('invoice_amount'))['t'] or Decimal('0')
        received  = c.payments_received.aggregate(t=Sum('amount'))['t'] or Decimal('0')
        hire_owed = c.jobs.aggregate(t=Sum('van_hire_cost'))['t'] or Decimal('0')
        hire_paid = c.van_hire_payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')
        summary.append({
            'client': c,
            'invoiced': invoiced,
            'received': received,
            'outstanding': invoiced - received,
            'hire_owed': hire_owed,
            'hire_paid': hire_paid,
            'hire_balance': hire_owed - hire_paid,
            'net': (invoiced - received) - (hire_owed - hire_paid),
        })

    return render(request, 'operations/client_list.html', {
        'summary': summary,
        'title': 'Client Accounts',
    })


@login_required
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)

    # Date range filter
    date_from = request.GET.get('from')
    date_to   = request.GET.get('to')
    jobs = client.jobs.select_related('vehicle', 'driver', 'sideman', 'contract')
    if date_from:
        jobs = jobs.filter(date__gte=date_from)
    if date_to:
        jobs = jobs.filter(date__lte=date_to)
    jobs = jobs.order_by('-date')

    job_totals = jobs.aggregate(
        invoiced=Sum('invoice_amount'),
        van_hire=Sum('van_hire_cost'),
        count=Count('id'),
    )

    payments_received = client.payments_received.order_by('-date')
    van_hire_payments = client.van_hire_payments.order_by('-date')

    total_received = payments_received.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_hire_paid = van_hire_payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')

    # Payment forms
    cp_form  = ClientPaymentForm(initial={'client': client})
    vhp_form = VanHirePaymentForm(initial={'client': client})

    if request.method == 'POST':
        ptype = request.POST.get('payment_type')
        if ptype == 'client_payment':
            cp_form = ClientPaymentForm(request.POST)
            if cp_form.is_valid():
                p = cp_form.save(commit=False)
                p.recorded_by = request.user
                p.save()
                messages.success(request, f'Payment of £{p.amount} recorded.')
                return redirect('operations:client_detail', pk=pk)
        elif ptype == 'van_hire_payment':
            vhp_form = VanHirePaymentForm(request.POST)
            if vhp_form.is_valid():
                p = vhp_form.save(commit=False)
                p.recorded_by = request.user
                p.save()
                messages.success(request, f'Van hire payment of £{p.amount} recorded.')
                return redirect('operations:client_detail', pk=pk)

    return render(request, 'operations/client_detail.html', {
        'client': client,
        'jobs': jobs,
        'job_totals': job_totals,
        'payments_received': payments_received,
        'van_hire_payments': van_hire_payments,
        'total_received': total_received,
        'total_hire_paid': total_hire_paid,
        'outstanding': (_dec(job_totals['invoiced']) - total_received),
        'hire_balance': (_dec(job_totals['van_hire']) - total_hire_paid),
        'cp_form': cp_form,
        'vhp_form': vhp_form,
        'filters': {'from': date_from or '', 'to': date_to or ''},
        'title': f'{client.name} — Account',
    })


# ── Accounts summary (P&L) ─────────────────────────────────────────────────

@login_required
def accounts_summary(request):
    """
    High-level financial summary: revenue, costs, profit/loss.
    Filterable by date range.
    """
    today = timezone.localdate()
    date_from = request.GET.get('from') or str(today.replace(day=1))
    date_to   = request.GET.get('to')   or str(today)

    jobs = Job.objects.filter(
        date__range=(date_from, date_to),
        status=Job.Status.COMPLETED,
    )

    # Revenue
    revenue = jobs.aggregate(
        total_invoiced=Sum('invoice_amount'),
        total_invoice_vat=Sum('invoice_vat'),
        job_count=Count('id'),
    )

    # Van hire cost (we pay out)
    van_hire_cost = jobs.aggregate(
        total=Sum('van_hire_cost'),
        total_vat=Sum('van_hire_cost_vat'),
    )

    # Fuel + maintenance + fines (from fleet)
    from mcms.apps.fleet.models import FuelLog, VehicleExpense, Fine
    fuel_cost = FuelLog.objects.filter(
        date__range=(date_from, date_to)
    ).aggregate(t=Sum('amount'))['t'] or Decimal('0')

    maintenance_cost = VehicleExpense.objects.filter(
        date__range=(date_from, date_to)
    ).aggregate(t=Sum('amount'))['t'] or Decimal('0')

    fines_cost = Fine.objects.filter(
        incident_date__range=(date_from, date_to)
    ).aggregate(t=Sum('amount'))['t'] or Decimal('0')

    # Wages paid this period
    wages_paid = PayPeriodEntry.objects.filter(
        period__start_date__gte=date_from,
        period__end_date__lte=date_to,
    ).aggregate(t=Sum('salary_paid'))['t'] or Decimal('0')

    total_revenue  = _dec(revenue['total_invoiced'])
    total_van_hire = _dec(van_hire_cost['total'])
    total_costs    = total_van_hire + fuel_cost + maintenance_cost + fines_cost + wages_paid
    gross_profit   = total_revenue - total_costs

    # Per-client breakdown
    per_client = (
        jobs
        .values('client__name', 'client__code')
        .annotate(
            invoiced=Sum('invoice_amount'),
            van_hire=Sum('van_hire_cost'),
            count=Count('id'),
        )
        .order_by('-invoiced')
    )

    # Per-vehicle breakdown
    per_vehicle = (
        jobs
        .values('vehicle__name', 'vehicle__registration')
        .annotate(
            invoiced=Sum('invoice_amount'),
            van_hire=Sum('van_hire_cost'),
            count=Count('id'),
        )
        .order_by('-invoiced')
    )

    return render(request, 'operations/accounts_summary.html', {
        'date_from': date_from,
        'date_to': date_to,
        'revenue': revenue,
        'total_revenue': total_revenue,
        'total_van_hire': total_van_hire,
        'fuel_cost': fuel_cost,
        'maintenance_cost': maintenance_cost,
        'fines_cost': fines_cost,
        'wages_paid': wages_paid,
        'total_costs': total_costs,
        'gross_profit': gross_profit,
        'per_client': per_client,
        'per_vehicle': per_vehicle,
        'title': 'Accounts Summary',
    })


# ── API: contracts for a client (JS auto-fill) ─────────────────────────────

@login_required
def api_client_contracts(request, client_id):
    contracts = ClientContract.objects.filter(
        client_id=client_id, is_active=True
    ).order_by('-start_date')
    data = [{
        'id': c.id,
        'label': c.label,
        'service_rate': float(c.service_rate),
        'service_vat_rate': float(c.service_vat_rate),
        'van_hire_rate': float(c.van_hire_rate),
        'van_hire_vat_rate': float(c.van_hire_vat_rate),
        'driver_day_rate': float(c.driver_day_rate),
        'sideman_day_rate': float(c.sideman_day_rate),
    } for c in contracts]
    return JsonResponse({'contracts': data})

# Import all additional views
from .views_extra import (
    payroll_list, payroll_create, payroll_detail, payroll_entry_save,
    payroll_close, payroll_reopen, payroll_autofill,
    export_jobs_csv, export_jobs_excel, export_payroll_excel,
    pivot_table, client_statement_pdf, accounts_trend,
    van_availability, service_schedule,
)
