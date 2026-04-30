"""
operations/views_extra.py
Additional views: payroll, exports, pivot, PDF, trend, availability, service.
Imported by views.py at the bottom.
"""

import csv
import io
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import PayPeriodForm, PayPeriodEntryForm
from .models import (
    Client, ClientPayment, Job, PayPeriod, PayPeriodEntry, VanHirePayment,
)


def _dec(v):
    return v or Decimal('0')


# ── Payroll ────────────────────────────────────────────────────────────────

@login_required
def payroll_list(request):
    periods = PayPeriod.objects.prefetch_related('entries').order_by('-start_date')
    summary = []
    for p in periods:
        entries = p.entries.all()
        total_gross  = entries.aggregate(t=Sum('gross_wage'))['t'] or Decimal('0')
        total_paid   = entries.aggregate(t=Sum('salary_paid'))['t'] or Decimal('0')
        total_balance = total_gross - total_paid
        summary.append({'period': p, 'entries': entries.count(),
                        'total_gross': total_gross, 'total_paid': total_paid,
                        'total_balance': total_balance})
    return render(request, 'operations/payroll_list.html', {
        'summary': summary, 'title': 'Pay Periods',
    })


@login_required
def payroll_create(request):
    if request.method == 'POST':
        form = PayPeriodForm(request.POST)
        if form.is_valid():
            period = form.save()
            period.auto_fill_entries()
            messages.success(request, f'Pay period "{period.label}" created and auto-filled from job records.')
            return redirect('operations:payroll_detail', pk=period.pk)
    else:
        # Suggest: last period's end+1 to today
        last = PayPeriod.objects.order_by('-end_date').first()
        start = (last.end_date + timedelta(days=1)) if last else timezone.localdate().replace(day=1)
        form = PayPeriodForm(initial={
            'start_date': start,
            'end_date': timezone.localdate(),
            'label': f'{start.strftime("%d %b")} – {timezone.localdate().strftime("%d %b %Y")}',
        })
    return render(request, 'operations/payroll_create.html', {'form': form, 'title': 'New Pay Period'})


@login_required
def payroll_detail(request, pk):
    period = get_object_or_404(PayPeriod, pk=pk)
    entries = period.entries.select_related('driver').order_by('driver__first_name')

    totals = entries.aggregate(
        t_gross=Sum('gross_wage'), t_ded=Sum('deductions'),
        t_adv=Sum('advance_paid'), t_paid=Sum('salary_paid'), t_arr=Sum('arrears'),
    )

    # Annotate each entry with its jobs in this period
    jobs_in_period = (
        Job.objects
        .filter(date__range=(period.start_date, period.end_date), status=Job.Status.COMPLETED)
        .select_related('driver', 'sideman', 'vehicle', 'client')
        .order_by('date')
    )

    return render(request, 'operations/payroll_detail.html', {
        'period': period,
        'entries': entries,
        'totals': totals,
        'jobs_in_period': jobs_in_period,
        'title': f'Payroll — {period.label}',
    })


@login_required
@require_POST
def payroll_entry_save(request, pk, entry_pk):
    period = get_object_or_404(PayPeriod, pk=pk)
    if period.status == PayPeriod.Status.CLOSED:
        messages.error(request, 'Period is closed. Reopen to edit.')
        return redirect('operations:payroll_detail', pk=pk)
    entry = get_object_or_404(PayPeriodEntry, pk=entry_pk, period=period)
    form = PayPeriodEntryForm(request.POST, instance=entry)
    if form.is_valid():
        form.save()
        messages.success(request, f'Saved entry for {entry.driver.full_name}.')
    else:
        messages.error(request, f'Error saving entry: {form.errors}')
    return redirect('operations:payroll_detail', pk=pk)


@login_required
@require_POST
def payroll_close(request, pk):
    period = get_object_or_404(PayPeriod, pk=pk)
    period.status = PayPeriod.Status.CLOSED
    period.save(update_fields=['status'])
    messages.success(request, f'Period "{period.label}" closed.')
    return redirect('operations:payroll_detail', pk=pk)


@login_required
@require_POST
def payroll_reopen(request, pk):
    period = get_object_or_404(PayPeriod, pk=pk)
    period.status = PayPeriod.Status.OPEN
    period.save(update_fields=['status'])
    messages.success(request, f'Period "{period.label}" reopened.')
    return redirect('operations:payroll_detail', pk=pk)


@login_required
@require_POST
def payroll_autofill(request, pk):
    period = get_object_or_404(PayPeriod, pk=pk)
    if period.status == PayPeriod.Status.CLOSED:
        messages.error(request, 'Period is closed.')
        return redirect('operations:payroll_detail', pk=pk)
    period.auto_fill_entries()
    messages.success(request, 'Auto-filled entries from job records.')
    return redirect('operations:payroll_detail', pk=pk)


# ── Exports ────────────────────────────────────────────────────────────────

@login_required
def export_jobs_csv(request):
    """Export filtered job list as CSV."""
    qs = _filtered_jobs(request)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="jobs.csv"'
    w = csv.writer(response)
    w.writerow(['Date', 'Client', 'Vehicle', 'Driver', 'Sideman',
                'Job Type', 'Status', 'Invoice (ex-VAT)', 'Invoice VAT',
                'Van Hire Cost', 'Van Hire VAT', 'Net Revenue', 'Notes'])
    for j in qs.select_related('client', 'vehicle', 'driver', 'sideman'):
        w.writerow([
            j.date, j.client.code, j.vehicle.registration,
            j.display_driver, j.display_sideman,
            j.get_job_type_display(), j.get_status_display(),
            j.invoice_amount, j.invoice_vat,
            j.van_hire_cost, j.van_hire_cost_vat,
            j.net_revenue, j.notes,
        ])
    return response


@login_required
def export_jobs_excel(request):
    """Export filtered job list as Excel (.xlsx)."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    qs = _filtered_jobs(request).select_related('client', 'vehicle', 'driver', 'sideman')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Jobs'

    hdr_fill = PatternFill('solid', fgColor='1F4E79')
    hdr_font = Font(color='FFFFFF', bold=True, size=10)
    headers = ['Date', 'Client', 'Vehicle', 'Driver', 'Sideman',
               'Type', 'Status', 'Invoice', 'Inv VAT', 'Van Hire', 'VH VAT', 'Net', 'Notes']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = hdr_font
        cell.fill = hdr_fill
        cell.alignment = Alignment(horizontal='center')

    for row_idx, j in enumerate(qs, 2):
        ws.append([
            j.date, j.client.code, j.vehicle.registration,
            j.display_driver, j.display_sideman,
            j.get_job_type_display(), j.get_status_display(),
            float(j.invoice_amount), float(j.invoice_vat),
            float(j.van_hire_cost), float(j.van_hire_cost_vat),
            float(j.net_revenue), j.notes,
        ])

    # Auto-width
    for col in ws.columns:
        width = max(len(str(c.value or '')) for c in col) + 2
        ws.column_dimensions[col[0].column_letter].width = min(width, 30)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    response = HttpResponse(buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="jobs.xlsx"'
    return response


@login_required
def export_payroll_excel(request, pk):
    """Export a pay period as Excel — one row per driver."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    period = get_object_or_404(PayPeriod, pk=pk)
    entries = period.entries.select_related('driver').order_by('driver__first_name')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = period.label[:30]

    hdr_fill = PatternFill('solid', fgColor='1F4E79')
    hdr_font = Font(color='FFFFFF', bold=True, size=10)
    headers = ['Driver', 'Days (Driver)', 'Days (Sideman)', 'Days (Van)',
               'Gross Wage', 'Deductions', 'Advance Paid', 'Net Payable',
               'Salary Paid', 'Payment Date', 'Balance', 'Arrears', 'Notes']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = hdr_font
        cell.fill = hdr_fill
        cell.alignment = Alignment(horizontal='center')

    for e in entries:
        ws.append([
            e.driver.full_name,
            e.days_as_driver, e.days_as_sideman, e.days_van_booked,
            float(e.gross_wage), float(e.deductions), float(e.advance_paid),
            float(e.net_payable), float(e.salary_paid),
            e.payment_date.strftime('%d/%m/%Y') if e.payment_date else '',
            float(e.balance), float(e.arrears), e.notes,
        ])

    # Totals row
    n = entries.count() + 2
    ws.append(['TOTAL', '', '', '',
               float(entries.aggregate(t=Sum('gross_wage'))['t'] or 0),
               float(entries.aggregate(t=Sum('deductions'))['t'] or 0),
               float(entries.aggregate(t=Sum('advance_paid'))['t'] or 0),
               '', float(entries.aggregate(t=Sum('salary_paid'))['t'] or 0),
               '', '', '', ''])
    for col in ws.columns:
        width = max(len(str(c.value or '')) for c in col) + 2
        ws.column_dimensions[col[0].column_letter].width = min(width, 25)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    fname = f'payroll_{period.start_date}_{period.end_date}.xlsx'
    response = HttpResponse(buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{fname}"'
    return response


def _filtered_jobs(request):
    """Shared job filter logic for exports and pivot."""
    qs = Job.objects.all()
    if request.GET.get('from'):
        qs = qs.filter(date__gte=request.GET['from'])
    if request.GET.get('to'):
        qs = qs.filter(date__lte=request.GET['to'])
    if request.GET.get('client'):
        qs = qs.filter(client_id=request.GET['client'])
    if request.GET.get('vehicle'):
        qs = qs.filter(vehicle_id=request.GET['vehicle'])
    if request.GET.get('driver'):
        qs = qs.filter(Q(driver_id=request.GET['driver']) | Q(sideman_id=request.GET['driver']))
    if request.GET.get('status'):
        qs = qs.filter(status=request.GET['status'])
    return qs.order_by('-date')


# ── Pivot Table ────────────────────────────────────────────────────────────

@login_required
def pivot_table(request):
    """Jobs pivot: rows = vehicle, columns = ISO week, cells = job count + revenue."""
    from mcms.apps.fleet.models import Vehicle, Driver

    today = timezone.localdate()
    date_from = request.GET.get('from') or str((today - timedelta(weeks=8)).replace(day=1))
    date_to   = request.GET.get('to')   or str(today)
    pivot_by   = request.GET.get('by', 'vehicle')   # vehicle | client | driver

    jobs = Job.objects.filter(
        date__range=(date_from, date_to),
        status=Job.Status.COMPLETED,
    ).select_related('vehicle', 'client', 'driver')

    # Build week list
    from datetime import datetime
    d_from = date.fromisoformat(date_from)
    d_to   = date.fromisoformat(date_to)
    weeks = []
    cur = d_from - timedelta(days=d_from.weekday())  # Monday of first week
    while cur <= d_to:
        weeks.append(cur)
        cur += timedelta(weeks=1)

    # Aggregate per (row_key, week_start)
    data = defaultdict(lambda: defaultdict(lambda: {'count': 0, 'revenue': Decimal('0')}))
    row_labels = {}

    for j in jobs:
        week_start = j.date - timedelta(days=j.date.weekday())
        if pivot_by == 'client':
            key = j.client_id
            row_labels[key] = j.client.name
        elif pivot_by == 'driver':
            key = j.driver_id or 0
            row_labels[key] = j.display_driver
        else:
            key = j.vehicle_id
            row_labels[key] = str(j.vehicle)
        data[key][week_start]['count'] += 1
        data[key][week_start]['revenue'] += j.invoice_amount

    # Build table rows
    rows = []
    for key, label in sorted(row_labels.items(), key=lambda x: x[1]):
        cells = []
        row_total_count = 0
        row_total_rev   = Decimal('0')
        for w in weeks:
            cell = data[key][w]
            cells.append(cell)
            row_total_count += cell['count']
            row_total_rev   += cell['revenue']
        rows.append({'label': label, 'cells': cells,
                     'total_count': row_total_count, 'total_revenue': row_total_rev})

    # Column totals
    col_totals = []
    for w in weeks:
        c = sum(data[k][w]['count'] for k in row_labels)
        r = sum(data[k][w]['revenue'] for k in row_labels)
        col_totals.append({'count': c, 'revenue': r})

    return render(request, 'operations/pivot_table.html', {
        'weeks': weeks,
        'rows': rows,
        'col_totals': col_totals,
        'pivot_by': pivot_by,
        'date_from': date_from,
        'date_to': date_to,
        'clients': Client.objects.filter(is_active=True),
        'title': 'Pivot Table',
    })


# ── PDF Client Statement ───────────────────────────────────────────────────

@login_required
def client_statement_pdf(request, pk):
    client = get_object_or_404(Client, pk=pk)
    date_from = request.GET.get('from', str(timezone.localdate().replace(day=1)))
    date_to   = request.GET.get('to',   str(timezone.localdate()))

    jobs = client.jobs.filter(
        date__range=(date_from, date_to)
    ).select_related('vehicle', 'driver', 'sideman').order_by('date')

    job_totals = jobs.aggregate(
        invoiced=Sum('invoice_amount'), vat=Sum('invoice_vat'),
        van_hire=Sum('van_hire_cost'), count=Count('id'),
    )

    payments = client.payments_received.filter(
        date__range=(date_from, date_to)
    ).order_by('date')
    total_received = payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')

    van_hire_payments = client.van_hire_payments.filter(
        date__range=(date_from, date_to)
    ).order_by('date')
    total_hire_paid = van_hire_payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')

    outstanding = _dec(job_totals['invoiced']) - total_received
    hire_balance = _dec(job_totals['van_hire']) - total_hire_paid

    html_content = render(request, 'operations/client_statement_print.html', {
        'client': client,
        'jobs': jobs,
        'job_totals': job_totals,
        'payments': payments,
        'van_hire_payments': van_hire_payments,
        'total_received': total_received,
        'total_hire_paid': total_hire_paid,
        'outstanding': outstanding,
        'hire_balance': hire_balance,
        'date_from': date_from,
        'date_to': date_to,
        'generated': timezone.localdate(),
    }).content

    from weasyprint import HTML
    pdf = HTML(string=html_content, base_url=request.build_absolute_uri('/')).write_pdf()
    fname = f'statement_{client.code}_{date_from}_{date_to}.pdf'
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{fname}"'
    return response


# ── Trend Chart ────────────────────────────────────────────────────────────

@login_required
def accounts_trend(request):
    """
    Month-on-month revenue, van hire cost, net revenue for last 12 months.
    Returns both the chart-data JSON endpoint and the full page.
    """
    today = timezone.localdate()
    months = []
    for i in range(11, -1, -1):
        # Go back i months
        month = today.month - i
        year  = today.year
        while month <= 0:
            month += 12
            year  -= 1
        months.append((year, month))

    labels, revenues, van_hires, nets, job_counts = [], [], [], [], []
    for year, month in months:
        _, last_day = monthrange(year, month)
        d_from = date(year, month, 1)
        d_to   = date(year, month, last_day)
        agg = Job.objects.filter(
            date__range=(d_from, d_to), status=Job.Status.COMPLETED
        ).aggregate(
            rev=Sum('invoice_amount'), vh=Sum('van_hire_cost'), cnt=Count('id')
        )
        rev = float(agg['rev'] or 0)
        vh  = float(agg['vh']  or 0)
        labels.append(f"{date(year, month, 1).strftime('%b %Y')}")
        revenues.append(rev)
        van_hires.append(vh)
        nets.append(round(rev - vh, 2))
        job_counts.append(agg['cnt'] or 0)

    if request.GET.get('json'):
        return JsonResponse({'labels': labels, 'revenues': revenues,
                             'van_hires': van_hires, 'nets': nets, 'job_counts': job_counts})

    return render(request, 'operations/accounts_trend.html', {
        'labels_json': labels,
        'revenues_json': revenues,
        'van_hires_json': van_hires,
        'nets_json': nets,
        'job_counts_json': job_counts,
        'title': 'Revenue Trend',
    })


# ── Van Availability ───────────────────────────────────────────────────────

@login_required
def van_availability(request):
    from mcms.apps.fleet.models import Vehicle, Driver, LeaveRequest
    selected_date_str = request.GET.get('date', str(timezone.localdate()))
    try:
        selected_date = date.fromisoformat(selected_date_str)
    except ValueError:
        selected_date = timezone.localdate()

    all_vehicles = Vehicle.objects.filter(status='active').order_by('name')
    all_drivers  = Driver.objects.filter(status='active').order_by('first_name')

    # Jobs on this date
    day_jobs = Job.objects.filter(
        date=selected_date, status__in=[Job.Status.COMPLETED, Job.Status.SCHEDULED]
    ).select_related('vehicle', 'driver', 'sideman', 'client')

    busy_vehicle_ids = set(day_jobs.values_list('vehicle_id', flat=True))
    busy_driver_ids  = set(
        list(day_jobs.values_list('driver_id', flat=True)) +
        list(day_jobs.values_list('sideman_id', flat=True))
    ) - {None}

    # Drivers on leave today
    on_leave_ids = set(
        LeaveRequest.objects.filter(
            start_date__lte=selected_date, end_date__gte=selected_date,
            status='approved'
        ).values_list('driver_id', flat=True)
    )

    vehicle_status = []
    for v in all_vehicles:
        job = day_jobs.filter(vehicle=v).first()
        vehicle_status.append({
            'vehicle': v,
            'job': job,
            'is_busy': v.id in busy_vehicle_ids,
        })

    driver_status = []
    for d in all_drivers:
        job_as_driver  = day_jobs.filter(driver=d).first()
        job_as_sideman = day_jobs.filter(sideman=d).first()
        driver_status.append({
            'driver': d,
            'job': job_as_driver or job_as_sideman,
            'role': 'Driver' if job_as_driver else ('Sideman' if job_as_sideman else None),
            'is_busy': d.id in busy_driver_ids,
            'on_leave': d.id in on_leave_ids,
        })

    return render(request, 'operations/van_availability.html', {
        'selected_date': selected_date,
        'vehicle_status': vehicle_status,
        'driver_status': driver_status,
        'day_jobs': day_jobs,
        'busy_count': len(busy_vehicle_ids),
        'free_count': all_vehicles.count() - len(busy_vehicle_ids),
        'title': f'Availability — {selected_date.strftime("%d %b %Y")}',
    })


# ── Service Schedule ───────────────────────────────────────────────────────

@login_required
def service_schedule(request):
    """
    Service schedule based on VehicleExpense records (category='service').
    Shows last service date, estimated next service, and overdue flag.
    Allows setting a next_service_date note per vehicle via VehicleExpense.
    """
    from mcms.apps.fleet.models import Vehicle, VehicleExpense

    vehicles = Vehicle.objects.filter(status='active').order_by('name')
    today = timezone.localdate()
    SERVICE_INTERVAL_DAYS = 182  # ~6 months default

    schedule = []
    for v in vehicles:
        last_service = (
            VehicleExpense.objects
            .filter(vehicle=v, category='service')
            .order_by('-date')
            .first()
        )
        last_date = last_service.date if last_service else None
        if last_date:
            next_due = last_date + timedelta(days=SERVICE_INTERVAL_DAYS)
            days_until = (next_due - today).days
            overdue = days_until < 0
            due_soon = 0 <= days_until <= 30
        else:
            next_due = None
            days_until = None
            overdue = False
            due_soon = False

        # Last few expenses for context
        recent_services = (
            VehicleExpense.objects
            .filter(vehicle=v, category='service')
            .order_by('-date')[:3]
        )
        # Job count this month (utilisation)
        month_start = today.replace(day=1)
        job_count = Job.objects.filter(vehicle=v, date__gte=month_start, status=Job.Status.COMPLETED).count()

        schedule.append({
            'vehicle': v,
            'last_service': last_service,
            'last_date': last_date,
            'next_due': next_due,
            'days_until': days_until,
            'overdue': overdue,
            'due_soon': due_soon,
            'recent_services': recent_services,
            'job_count_this_month': job_count,
        })

    # Sort: overdue first, then due_soon, then by days_until
    schedule.sort(key=lambda x: (
        0 if x['overdue'] else (1 if x['due_soon'] else 2),
        x['days_until'] if x['days_until'] is not None else 9999
    ))

    return render(request, 'operations/service_schedule.html', {
        'schedule': schedule,
        'today': today,
        'title': 'Service Schedule',
    })
