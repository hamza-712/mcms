"""Fleet management views."""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.conf import settings

import json
from decimal import Decimal
from .models import (
    Vehicle, VehicleDocument, FuelLog, VehicleExpense,
    Fine, Driver, DriverDocument, DriverVehicleAssignment,
    LeaveRequest, LeaveEntitlement, WageRecord,
    Contract, CompanyDocument, AlertConfiguration,
    DailyCheck, DailyCheckItem, CheckPhoto, DEFAULT_CHECKLIST, alert_status,
    VehicleRoute, RouteStop, MindMapCache,
)
from .forms import (
    VehicleForm, VehicleDocumentForm, FuelLogForm, VehicleExpenseForm,
    FineForm, DriverForm, DriverDocumentForm, DriverVehicleAssignmentForm,
    LeaveRequestForm, LeaveEntitlementForm, WageRecordForm,
    ContractForm, CompanyDocumentForm, AlertConfigurationForm, DailyCheckForm,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fleet Dashboard
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def fleet_dashboard(request):
    vehicles = Vehicle.objects.exclude(status='sold')
    drivers = Driver.objects.filter(status='active')
    today = timezone.now().date()

    # Aggregate alerts across all vehicles and drivers
    all_alerts = []
    for v in vehicles:
        all_alerts.extend(v.get_alerts())
    for d in drivers:
        all_alerts.extend(d.get_alerts())
    for doc in CompanyDocument.objects.filter(expiry_date__isnull=False):
        s = doc.alert_status
        if s != 'ok':
            all_alerts.append({'label': str(doc), 'status': s, 'expiry': doc.expiry_date})
    for c in Contract.objects.filter(status='active', end_date__isnull=False):
        s = c.alert_status
        if s != 'ok':
            all_alerts.append({'label': str(c), 'status': s, 'expiry': c.end_date})

    # Sort by urgency
    urgency = {'overdue': 0, 'red': 1, 'full_amber': 2, 'light_amber': 3}
    all_alerts.sort(key=lambda a: urgency.get(a['status'], 9))

    # Unpaid fines total
    unpaid_fines = Fine.objects.filter(status='unpaid').aggregate(total=Sum('amount'))['total'] or 0

    # Recent daily checks with fails
    recent_fails = DailyCheck.objects.filter(overall_result='fail').select_related('vehicle', 'driver')[:5]

    context = {
        'vehicles': vehicles,
        'drivers': drivers,
        'all_alerts': all_alerts,
        'unpaid_fines': unpaid_fines,
        'recent_fails': recent_fails,
        'vehicle_count': vehicles.count(),
        'driver_count': drivers.count(),
        'alert_count': len(all_alerts),
    }
    return render(request, 'fleet/dashboard.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# Vehicles
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def vehicle_list(request):
    vehicles = Vehicle.objects.all()
    return render(request, 'fleet/vehicle_list.html', {'vehicles': vehicles})


@login_required
def vehicle_detail(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    context = {
        'vehicle': vehicle,
        'documents': vehicle.documents.all(),
        'fines': vehicle.fines.all().select_related('driver'),
        'fuel_logs': vehicle.fuel_logs.all().select_related('driver')[:20],
        'expenses': vehicle.expenses.all()[:20],
        'daily_checks': vehicle.daily_checks.all().select_related('driver')[:10],
        'alerts': vehicle.get_alerts(),
        'total_fuel_cost': vehicle.fuel_logs.aggregate(t=Sum('amount'))['t'] or 0,
        'total_expenses': vehicle.expenses.aggregate(t=Sum('amount'))['t'] or 0,
        'total_fines': vehicle.fines.aggregate(t=Sum('amount'))['t'] or 0,
        'unpaid_fines': vehicle.fines.filter(status='unpaid').aggregate(t=Sum('amount'))['t'] or 0,
    }
    return render(request, 'fleet/vehicle_detail.html', context)


@login_required
def vehicle_create(request):
    form = VehicleForm(request.POST or None)
    if form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.created_by = request.user
        vehicle.save()
        messages.success(request, f'Vehicle {vehicle.name} added.')
        return redirect('fleet:vehicle_detail', pk=vehicle.pk)
    return render(request, 'fleet/vehicle_form.html', {'form': form, 'title': 'Add Vehicle'})


@login_required
def vehicle_edit(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    form = VehicleForm(request.POST or None, instance=vehicle)
    if form.is_valid():
        form.save()
        messages.success(request, 'Vehicle updated.')
        return redirect('fleet:vehicle_detail', pk=vehicle.pk)
    return render(request, 'fleet/vehicle_form.html', {'form': form, 'title': f'Edit {vehicle.name}', 'vehicle': vehicle})


# ─────────────────────────────────────────────────────────────────────────────
# Vehicle Documents
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def vehicle_doc_add(request, vehicle_pk):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_pk)
    form = VehicleDocumentForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        doc = form.save(commit=False)
        doc.vehicle = vehicle
        doc.created_by = request.user
        doc.save()
        messages.success(request, 'Document added.')
        return redirect('fleet:vehicle_detail', pk=vehicle.pk)
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': f'Add Document — {vehicle.name}', 'back_url': f'/fleet/vehicles/{vehicle.pk}/'})


@login_required
def vehicle_doc_delete(request, pk):
    doc = get_object_or_404(VehicleDocument, pk=pk)
    vehicle_pk = doc.vehicle_id
    if request.method == 'POST':
        doc.delete()
        messages.success(request, 'Document deleted.')
    return redirect('fleet:vehicle_detail', pk=vehicle_pk)


# ─────────────────────────────────────────────────────────────────────────────
# Fuel Logs
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def fuel_log_add(request, vehicle_pk):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_pk)
    initial = {'vehicle': vehicle, 'date': timezone.now().date()}
    form = FuelLogForm(request.POST or None, request.FILES or None, initial=initial)
    if form.is_valid():
        log = form.save(commit=False)
        log.created_by = request.user
        log.save()
        messages.success(request, 'Fuel log added.')
        return redirect('fleet:vehicle_detail', pk=vehicle.pk)
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': f'Add Fuel Log — {vehicle.name}', 'back_url': f'/fleet/vehicles/{vehicle.pk}/'})


# ─────────────────────────────────────────────────────────────────────────────
# Expenses
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def expense_add(request, vehicle_pk):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_pk)
    initial = {'vehicle': vehicle, 'date': timezone.now().date()}
    form = VehicleExpenseForm(request.POST or None, request.FILES or None, initial=initial)
    if form.is_valid():
        exp = form.save(commit=False)
        exp.created_by = request.user
        exp.save()
        messages.success(request, 'Expense added.')
        return redirect('fleet:vehicle_detail', pk=vehicle.pk)
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': f'Add Expense — {vehicle.name}', 'back_url': f'/fleet/vehicles/{vehicle.pk}/'})


# ─────────────────────────────────────────────────────────────────────────────
# Fines
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def fine_list(request):
    fines = Fine.objects.select_related('vehicle', 'driver').all()
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')
    if status_filter:
        fines = fines.filter(status=status_filter)
    if type_filter:
        fines = fines.filter(fine_type=type_filter)
    totals = fines.aggregate(total=Sum('amount'), paid=Sum('paid_amount'))
    return render(request, 'fleet/fine_list.html', {
        'fines': fines, 'totals': totals,
        'status_filter': status_filter, 'type_filter': type_filter,
    })


@login_required
def fine_add(request, vehicle_pk=None):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_pk) if vehicle_pk else None
    initial = {'vehicle': vehicle, 'incident_date': timezone.now().date()} if vehicle else {'incident_date': timezone.now().date()}
    form = FineForm(request.POST or None, initial=initial)
    if form.is_valid():
        fine = form.save(commit=False)
        fine.created_by = request.user
        fine.save()
        messages.success(request, 'Fine recorded.')
        if vehicle:
            return redirect('fleet:vehicle_detail', pk=vehicle.pk)
        return redirect('fleet:fine_list')
    back_url = f'/fleet/vehicles/{vehicle_pk}/' if vehicle_pk else '/fleet/fines/'
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Record Fine', 'back_url': back_url})


@login_required
def fine_edit(request, pk):
    fine = get_object_or_404(Fine, pk=pk)
    form = FineForm(request.POST or None, instance=fine)
    if form.is_valid():
        form.save()
        messages.success(request, 'Fine updated.')
        return redirect('fleet:fine_list')
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Edit Fine', 'back_url': '/fleet/fines/'})


# ─────────────────────────────────────────────────────────────────────────────
# Daily Checks
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def daily_check_create(request, vehicle_pk=None):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_pk) if vehicle_pk else None
    if request.method == 'POST':
        form = DailyCheckForm(request.POST)
        if form.is_valid():
            check = form.save(commit=False)
            check.submitted_by = request.user
            check.created_by = request.user
            check.save()
            # Save checklist items
            for item_name in DEFAULT_CHECKLIST:
                key = f'item_{item_name[:20].replace(" ", "_")}'
                status = request.POST.get(key, 'pass')
                note = request.POST.get(f'{key}_note', '')
                DailyCheckItem.objects.create(daily_check=check, item_name=item_name, status=status, notes=note)
            # Save photos
            for photo_file in request.FILES.getlist('photos'):
                CheckPhoto.objects.create(daily_check=check, photo=photo_file)
            check.compute_overall_result()
            check.save()
            messages.success(request, f'Daily check submitted — {check.get_overall_result_display()}.')
            if vehicle:
                return redirect('fleet:vehicle_detail', pk=vehicle.pk)
            return redirect('fleet:vehicle_list')
    else:
        initial = {'vehicle': vehicle, 'check_date': timezone.now().date()} if vehicle else {'check_date': timezone.now().date()}
        form = DailyCheckForm(initial=initial)
    return render(request, 'fleet/daily_check_form.html', {
        'form': form, 'vehicle': vehicle, 'checklist': DEFAULT_CHECKLIST,
    })


@login_required
def daily_check_detail(request, pk):
    check = get_object_or_404(DailyCheck, pk=pk)
    return render(request, 'fleet/daily_check_detail.html', {'check': check})


# ─────────────────────────────────────────────────────────────────────────────
# Drivers
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def driver_list(request):
    drivers = Driver.objects.all()
    status_filter = request.GET.get('status', 'active')
    if status_filter:
        drivers = drivers.filter(status=status_filter)
    return render(request, 'fleet/driver_list.html', {'drivers': drivers, 'status_filter': status_filter})


@login_required
def driver_detail(request, pk):
    driver = get_object_or_404(Driver, pk=pk)
    today = timezone.now().year
    try:
        entitlement = driver.entitlements.get(year=today)
    except LeaveEntitlement.DoesNotExist:
        entitlement = None
    context = {
        'driver': driver,
        'alerts': driver.get_alerts(),
        'documents': driver.documents.all(),
        'wage_records': driver.wage_records.all()[:10],
        'leave_requests': driver.leave_requests.order_by('-start_date')[:10],
        'entitlement': entitlement,
        'contracts': driver.contracts.all(),
        'fines': driver.fines.all(),
        'assignments': driver.vehicle_assignments.all().select_related('vehicle'),
    }
    return render(request, 'fleet/driver_detail.html', context)


@login_required
def driver_create(request):
    form = DriverForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        driver = form.save(commit=False)
        driver.created_by = request.user
        driver.save()
        messages.success(request, f'Driver {driver.full_name} added.')
        return redirect('fleet:driver_detail', pk=driver.pk)
    return render(request, 'fleet/driver_form.html', {'form': form, 'title': 'Add Driver'})


@login_required
def driver_edit(request, pk):
    driver = get_object_or_404(Driver, pk=pk)
    form = DriverForm(request.POST or None, request.FILES or None, instance=driver)
    if form.is_valid():
        form.save()
        messages.success(request, 'Driver updated.')
        return redirect('fleet:driver_detail', pk=driver.pk)
    return render(request, 'fleet/driver_form.html', {'form': form, 'title': f'Edit {driver.full_name}', 'driver': driver})


@login_required
def driver_doc_add(request, driver_pk):
    driver = get_object_or_404(Driver, pk=driver_pk)
    form = DriverDocumentForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        doc = form.save(commit=False)
        doc.driver = driver
        doc.created_by = request.user
        doc.save()
        messages.success(request, 'Document added.')
        return redirect('fleet:driver_detail', pk=driver.pk)
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': f'Add Document — {driver.full_name}', 'back_url': f'/fleet/drivers/{driver.pk}/'})


@login_required
def driver_assign_vehicle(request, driver_pk):
    driver = get_object_or_404(Driver, pk=driver_pk)
    form = DriverVehicleAssignmentForm(request.POST or None, initial={'assigned_date': timezone.now().date()})
    if form.is_valid():
        assignment = form.save(commit=False)
        assignment.driver = driver
        if assignment.is_current:
            DriverVehicleAssignment.objects.filter(driver=driver, is_current=True).update(is_current=False)
        assignment.save()
        messages.success(request, f'Assigned to {assignment.vehicle}.')
        return redirect('fleet:driver_detail', pk=driver.pk)
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': f'Assign Vehicle — {driver.full_name}', 'back_url': f'/fleet/drivers/{driver.pk}/'})


# ─────────────────────────────────────────────────────────────────────────────
# Leave
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def leave_list(request):
    leaves = LeaveRequest.objects.select_related('driver').all()
    status_filter = request.GET.get('status', '')
    if status_filter:
        leaves = leaves.filter(status=status_filter)
    return render(request, 'fleet/leave_list.html', {'leaves': leaves, 'status_filter': status_filter})


@login_required
def leave_add(request, driver_pk=None):
    driver = get_object_or_404(Driver, pk=driver_pk) if driver_pk else None
    initial = {'driver': driver} if driver else {}
    form = LeaveRequestForm(request.POST or None, initial=initial)
    if form.is_valid():
        leave = form.save(commit=False)
        leave.created_by = request.user
        leave.save()
        messages.success(request, 'Leave request recorded.')
        if driver:
            return redirect('fleet:driver_detail', pk=driver.pk)
        return redirect('fleet:leave_list')
    back_url = f'/fleet/drivers/{driver_pk}/' if driver_pk else '/fleet/leave/'
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Record Leave', 'back_url': back_url})


@login_required
def leave_approve(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            leave.status = 'approved'
            leave.approved_by = request.user
            # Update entitlement
            if leave.leave_type == 'annual':
                ent, _ = LeaveEntitlement.objects.get_or_create(
                    driver=leave.driver, year=leave.start_date.year,
                    defaults={'annual_days': 28}
                )
                ent.days_taken += leave.days
                ent.save()
            messages.success(request, 'Leave approved.')
        elif action == 'reject':
            leave.status = 'rejected'
            messages.warning(request, 'Leave rejected.')
        leave.save()
    return redirect('fleet:leave_list')


# ─────────────────────────────────────────────────────────────────────────────
# Wages
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def wage_list(request):
    records = WageRecord.objects.select_related('driver').all()
    driver_filter = request.GET.get('driver', '')
    if driver_filter:
        records = records.filter(driver_id=driver_filter)
    drivers = Driver.objects.filter(status='active')
    return render(request, 'fleet/wage_list.html', {'records': records, 'drivers': drivers, 'driver_filter': driver_filter})


@login_required
def wage_add(request, driver_pk=None):
    driver = get_object_or_404(Driver, pk=driver_pk) if driver_pk else None
    initial = {
        'driver': driver,
        'rate_type': driver.rate_type if driver else 'standard',
        'daily_rate': driver.daily_rate if driver else 100,
    } if driver else {}
    form = WageRecordForm(request.POST or None, initial=initial)
    if form.is_valid():
        record = form.save(commit=False)
        record.created_by = request.user
        record.save()
        messages.success(request, 'Wage record saved.')
        if driver:
            return redirect('fleet:driver_detail', pk=driver.pk)
        return redirect('fleet:wage_list')
    back_url = f'/fleet/drivers/{driver_pk}/' if driver_pk else '/fleet/wages/'
    return render(request, 'fleet/wage_form.html', {'form': form, 'title': 'Add Wage Record', 'back_url': back_url, 'driver': driver})


@login_required
def wage_detail(request, pk):
    record = get_object_or_404(WageRecord, pk=pk)
    linked_fines = Fine.objects.filter(
        driver=record.driver, charge_to_driver=True,
        incident_date__range=[record.period_start, record.period_end]
    )
    return render(request, 'fleet/wage_detail.html', {'record': record, 'linked_fines': linked_fines})


# ─────────────────────────────────────────────────────────────────────────────
# Contracts
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def contract_list(request):
    contracts = Contract.objects.select_related('driver').all()
    type_filter = request.GET.get('type', '')
    if type_filter:
        contracts = contracts.filter(contract_type=type_filter)
    return render(request, 'fleet/contract_list.html', {'contracts': contracts, 'type_filter': type_filter})


@login_required
def contract_add(request):
    form = ContractForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        c = form.save(commit=False)
        c.created_by = request.user
        c.save()
        messages.success(request, 'Contract added.')
        return redirect('fleet:contract_list')
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Add Contract', 'back_url': '/fleet/contracts/'})


@login_required
def contract_edit(request, pk):
    contract = get_object_or_404(Contract, pk=pk)
    form = ContractForm(request.POST or None, request.FILES or None, instance=contract)
    if form.is_valid():
        form.save()
        messages.success(request, 'Contract updated.')
        return redirect('fleet:contract_list')
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Edit Contract', 'back_url': '/fleet/contracts/'})


# ─────────────────────────────────────────────────────────────────────────────
# Company Documents
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def company_doc_list(request):
    docs = CompanyDocument.objects.all()
    cat_filter = request.GET.get('category', '')
    if cat_filter:
        docs = docs.filter(category=cat_filter)
    return render(request, 'fleet/company_doc_list.html', {'docs': docs, 'cat_filter': cat_filter})


@login_required
def company_doc_add(request):
    form = CompanyDocumentForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        doc = form.save(commit=False)
        doc.created_by = request.user
        doc.save()
        messages.success(request, 'Document added.')
        return redirect('fleet:company_doc_list')
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Add Company Document', 'back_url': '/fleet/documents/'})


@login_required
def company_doc_edit(request, pk):
    doc = get_object_or_404(CompanyDocument, pk=pk)
    form = CompanyDocumentForm(request.POST or None, request.FILES or None, instance=doc)
    if form.is_valid():
        form.save()
        messages.success(request, 'Document updated.')
        return redirect('fleet:company_doc_list')
    return render(request, 'fleet/generic_form.html', {'form': form, 'title': 'Edit Document', 'back_url': '/fleet/documents/'})


@login_required
def company_doc_delete(request, pk):
    doc = get_object_or_404(CompanyDocument, pk=pk)
    if request.method == 'POST':
        doc.delete()
        messages.success(request, 'Document deleted.')
    return redirect('fleet:company_doc_list')


# ─────────────────────────────────────────────────────────────────────────────
# Alert Settings
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def alert_settings(request):
    # Ensure all doc types have a config row
    for doc_type, _ in AlertConfiguration.DOC_TYPE_CHOICES:
        AlertConfiguration.get_for(doc_type)

    configs = AlertConfiguration.objects.all()
    if request.method == 'POST':
        for cfg in configs:
            prefix = f'cfg_{cfg.pk}'
            cfg.light_amber_days = int(request.POST.get(f'{prefix}_light', cfg.light_amber_days))
            cfg.full_amber_days = int(request.POST.get(f'{prefix}_full', cfg.full_amber_days))
            cfg.red_days = int(request.POST.get(f'{prefix}_red', cfg.red_days))
            cfg.email_enabled = bool(request.POST.get(f'{prefix}_email'))
            cfg.dashboard_enabled = bool(request.POST.get(f'{prefix}_dashboard', True))
            cfg.save()
        messages.success(request, 'Alert settings saved.')
        return redirect('fleet:alert_settings')
    return render(request, 'fleet/alert_settings.html', {'configs': configs})


# ---------------------------------------------------------------------------
# Route Map — Active Routes
# ---------------------------------------------------------------------------

@login_required
def route_map(request):
    """Interactive UK map showing active and planned routes."""
    all_live = VehicleRoute.objects.filter(
        status__in=['active', 'planning']
    ).select_related('vehicle', 'driver').prefetch_related('stops').order_by('-departure_time')
    active_routes = [r for r in all_live if r.status == 'active']
    planning_routes = [r for r in all_live if r.status == 'planning']

    # Build JSON payload for Leaflet
    routes_data = []
    for r in all_live:
        stops = [
            {
                'type': s.stop_type,
                'type_label': s.get_stop_type_display(),
                'address': s.address,
                'lat': float(s.lat) if s.lat else None,
                'lng': float(s.lng) if s.lng else None,
                'goods': s.goods_description,
            }
            for s in r.stops.all()
        ]
        routes_data.append({
            'id': r.pk,
            'vehicle': str(r.vehicle),
            'registration': r.vehicle.registration,
            'euro_standard': r.vehicle.euro_standard,
            'fuel_type': r.vehicle.fuel_type,
            'is_ulez_risk': r.is_ulez_risk,
            'driver': r.driver.full_name if r.driver else '—',
            'status': r.status,
            'status_label': r.get_status_display(),
            'departure_location': r.departure_location,
            'lat': float(r.departure_lat) if r.departure_lat else None,
            'lng': float(r.departure_lng) if r.departure_lng else None,
            'departure_time': r.departure_time.strftime('%H:%M %d/%m/%Y') if r.departure_time else None,
            'return_time': r.estimated_return_time.strftime('%H:%M %d/%m/%Y') if r.estimated_return_time else None,
            'planned_miles': float(r.planned_miles) if r.planned_miles else None,
            'stops': stops,
        })

    return render(request, 'fleet/route_map.html', {
        'active_routes': active_routes,
        'planning_routes': planning_routes,
        'routes_json': json.dumps(routes_data),
    })


@login_required
def route_create(request):
    """Create a new vehicle route."""
    vehicles = Vehicle.objects.filter(status='active')
    drivers = Driver.objects.filter(status='active')

    if request.method == 'POST':
        try:
            # Accept JSON payload (from route planner JS) or form POST
            if request.content_type and 'application/json' in request.content_type:
                import json as _json
                data = _json.loads(request.body)
                vehicle_id = data.get('vehicle_id')
                vehicle = get_object_or_404(Vehicle, pk=vehicle_id)
                route = VehicleRoute.objects.create(
                    vehicle=vehicle,
                    status='planning',
                    departure_location=data.get('departure_location', ''),
                    departure_lat=data.get('departure_lat') or None,
                    departure_lng=data.get('departure_lng') or None,
                    departure_time=data.get('departure_time') or None,
                    planned_miles=data.get('planned_miles') or None,
                    dead_miles=data.get('dead_miles') or 0,
                    cost_per_mile=data.get('cost_per_mile') or 0,
                    dead_mile_rate=data.get('dead_mile_rate') or Decimal('0.70'),
                    notes=data.get('notes', ''),
                    created_by=request.user,
                )
                for stop in data.get('stops', []):
                    RouteStop.objects.create(
                        route=route,
                        order=stop.get('order', 0),
                        stop_type=stop.get('stop_type', 'waypoint'),
                        address=stop.get('address', ''),
                        lat=stop.get('lat') or None,
                        lng=stop.get('lng') or None,
                    )
                from django.http import JsonResponse
                from django.urls import reverse
                return JsonResponse({'ok': True, 'map_url': reverse('fleet:route_map')})

            vehicle_id = request.POST.get('vehicle')
            driver_id = request.POST.get('driver') or None
            vehicle = get_object_or_404(Vehicle, pk=vehicle_id)

            route = VehicleRoute.objects.create(
                vehicle=vehicle,
                driver_id=driver_id,
                status=request.POST.get('status', 'planning'),
                departure_location=request.POST.get('departure_location', ''),
                departure_lat=request.POST.get('departure_lat') or None,
                departure_lng=request.POST.get('departure_lng') or None,
                departure_time=request.POST.get('departure_time') or None,
                return_location=request.POST.get('return_location', ''),
                return_lat=request.POST.get('return_lat') or None,
                return_lng=request.POST.get('return_lng') or None,
                estimated_return_time=request.POST.get('estimated_return_time') or None,
                planned_miles=request.POST.get('planned_miles') or None,
                dead_miles=request.POST.get('dead_miles') or 0,
                cost_per_mile=request.POST.get('cost_per_mile') or 0,
                dead_mile_rate=request.POST.get('dead_mile_rate') or Decimal('0.70'),
                notes=request.POST.get('notes', ''),
                created_by=request.user,
            )

            # Stops
            stop_addresses = request.POST.getlist('stop_address[]')
            stop_types = request.POST.getlist('stop_type[]')
            stop_goods = request.POST.getlist('stop_goods[]')
            stop_lats = request.POST.getlist('stop_lat[]')
            stop_lngs = request.POST.getlist('stop_lng[]')
            for i, addr in enumerate(stop_addresses):
                if addr.strip():
                    RouteStop.objects.create(
                        route=route,
                        order=i + 1,
                        stop_type=stop_types[i] if i < len(stop_types) else 'dropoff',
                        address=addr,
                        lat=stop_lats[i] if i < len(stop_lats) and stop_lats[i] else None,
                        lng=stop_lngs[i] if i < len(stop_lngs) and stop_lngs[i] else None,
                        goods_description=stop_goods[i] if i < len(stop_goods) else '',
                    )

            messages.success(request, f'Route created for {vehicle.registration}.')
            return redirect('fleet:route_map')
        except Exception as e:
            messages.error(request, f'Error creating route: {e}')

    return render(request, 'fleet/route_form.html', {
        'vehicles': vehicles,
        'drivers': drivers,
        'title': 'New Route',
    })


@login_required
def route_update_status(request, pk):
    """Quick status update for a route (AJAX or form POST)."""
    route = get_object_or_404(VehicleRoute, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(VehicleRoute.Status.choices):
            route.status = new_status
            if new_status == 'completed' and not route.actual_return_time:
                route.actual_return_time = timezone.now()
            route.save()
            messages.success(request, f'Route status updated to {route.get_status_display()}.')
    return redirect('fleet:route_map')


@login_required
def route_plan(request):
    """Interactive route planner — calculate miles and cost via OSRM."""
    vehicles = Vehicle.objects.filter(status='active').select_related()
    return render(request, 'fleet/route_plan.html', {
        'vehicles': vehicles,
        'vehicles_json': json.dumps([
            {
                'id': v.pk,
                'name': str(v),
                'registration': v.registration,
                'euro_standard': v.euro_standard,
                'euro_display': v.get_euro_standard_display(),
                'fuel_type': v.fuel_type,
            }
            for v in vehicles
        ]),
        'GOOGLE_MAPS_API_KEY': getattr(settings, 'GOOGLE_MAPS_API_KEY', ''),
    })


# ─────────────────────────────────────────────────────────────────────────────
# Mind Map helpers
# ─────────────────────────────────────────────────────────────────────────────

def _md_e(s):
    """Escape values so they don't break markmap markdown."""
    if s is None:
        return '—'
    s = str(s).strip()
    return s.replace('`', "'").replace('[', '(').replace(']', ')').replace('#', '№') or '—'


def _fmt_date(d):
    if not d:
        return '—'
    if hasattr(d, 'date'):
        d = d.date()
    return d.strftime('%d %b %Y')


def _expiry_icon(expiry_date):
    if not expiry_date:
        return '❓'
    today = timezone.now().date()
    if hasattr(expiry_date, 'date'):
        expiry_date = expiry_date.date()
    days = (expiry_date - today).days
    if days < 0:
        return '🔴'
    elif days <= 30:
        return '🟠'
    elif days <= 90:
        return '🟡'
    return '🟢'


def _build_vehicle_markdown(vehicle):
    e = _md_e
    fd = _fmt_date
    xi = _expiry_icon
    lines = [
        '---',
        'colorFreezeLevel: 2',
        'initialExpandLevel: 2',
        '---',
        f'# 🚛 {e(vehicle.registration)} — {e(vehicle.make)} {e(vehicle.model)}',
        '',
        '## 📋 Vehicle Info',
        f'- **Status:** {vehicle.get_status_display()}',
        f'- **Type:** {e(getattr(vehicle, "vehicle_type", None) or "—")}',
        f'- **Year:** {vehicle.year or "—"}',
        f'- **Colour:** {e(vehicle.colour) or "—"}',
        f'- **Fuel:** {vehicle.get_fuel_type_display()}',
        f'- **Euro Standard:** {vehicle.get_euro_standard_display()}',
    ]
    if vehicle.vin:
        lines.append(f'- **VIN:** {e(vehicle.vin)}')
    if vehicle.plate_number:
        lines.append(f'- **Plate:** {e(vehicle.plate_number)}')

    # Current driver
    assignment = vehicle.driver_assignments.filter(is_current=True).select_related('driver').first()
    lines.append('')
    lines.append('## 👤 Current Driver')
    if assignment:
        drv = assignment.driver
        lines.append(f'- **Name:** {e(drv.first_name)} {e(drv.last_name)}')
        lines.append(f'- **ID:** {e(drv.employee_id)}')
        if drv.phone:
            lines.append(f'- **Phone:** {e(drv.phone)}')
        lines.append(f'- **Since:** {fd(assignment.assigned_date)}')
    else:
        lines.append('- *(Unassigned)*')

    # Documents
    docs = list(vehicle.documents.order_by('expiry_date'))
    lines.append('')
    lines.append(f'## 📄 Documents ({len(docs)})')
    if docs:
        for doc in docs:
            icon = xi(doc.expiry_date)
            lines.append(f'### {icon} {e(doc.title)}')
            lines.append(f'- **Category:** {doc.get_category_display()}')
            if doc.issue_date:
                lines.append(f'- **Issued:** {fd(doc.issue_date)}')
            if doc.expiry_date:
                lines.append(f'- **Expires:** {fd(doc.expiry_date)}')
            if doc.issued_by:
                lines.append(f'- **Issued by:** {e(doc.issued_by)}')
    else:
        lines.append('- *(No documents)*')

    # Fines
    fines = list(vehicle.fines.order_by('-incident_date')[:10])
    fine_count = vehicle.fines.count()
    lines.append('')
    lines.append(f'## ⚠️ Fines ({fine_count})')
    if fines:
        for fine in fines:
            lines.append(f'### {e(fine.get_fine_type_display())} · £{fine.amount}')
            lines.append(f'- **Date:** {fd(fine.incident_date)}')
            lines.append(f'- **Status:** {fine.get_status_display()}')
            if fine.reference_number:
                lines.append(f'- **Ref:** {e(fine.reference_number)}')
            if fine.due_date:
                lines.append(f'- **Due:** {fd(fine.due_date)}')
    else:
        lines.append('- *(No fines)*')

    # Fuel logs
    fuel_logs = list(vehicle.fuel_logs.order_by('-date')[:6])
    lines.append('')
    lines.append(f'## ⛽ Recent Fuel Logs')
    if fuel_logs:
        for fl in fuel_logs:
            lines.append(f'### {fd(fl.date)}')
            lines.append(f'- **Litres:** {fl.litres}')
            lines.append(f'- **Cost:** £{fl.amount}')
            if fl.mileage_at_fill:
                lines.append(f'- **Mileage:** {fl.mileage_at_fill:,}')
    else:
        lines.append('- *(No fuel logs)*')

    # Expenses
    expenses = list(vehicle.expenses.order_by('-date')[:6])
    lines.append('')
    lines.append(f'## 💸 Recent Expenses')
    if expenses:
        for exp in expenses:
            lines.append(f'### {e(exp.get_category_display())} · £{exp.amount}')
            lines.append(f'- **Date:** {fd(exp.date)}')
            if exp.supplier:
                lines.append(f'- **Supplier:** {e(exp.supplier)}')
            if exp.description:
                lines.append(f'- **Note:** {e(exp.description)[:60]}')
    else:
        lines.append('- *(No expenses)*')

    # Daily checks
    checks = list(vehicle.daily_checks.order_by('-check_date')[:5])
    lines.append('')
    lines.append(f'## ✅ Daily Checks')
    if checks:
        for chk in checks:
            r = chk.overall_result
            icon = '✅' if r == 'pass' else '❌' if r == 'fail' else '⚠️'
            lines.append(f'### {icon} {fd(chk.check_date)}')
            lines.append(f'- **Result:** {chk.get_overall_result_display()}')
            if chk.odometer:
                lines.append(f'- **Odometer:** {chk.odometer:,}')
    else:
        lines.append('- *(No checks recorded)*')

    # Routes
    routes = list(vehicle.routes.order_by('-departure_time')[:5])
    lines.append('')
    lines.append(f'## 🛣️ Recent Routes')
    if routes:
        for route in routes:
            label = e(route.departure_location) or 'Route'
            lines.append(f'### {label}')
            lines.append(f'- **Status:** {route.get_status_display()}')
            if route.departure_time:
                lines.append(f'- **Departed:** {route.departure_time.strftime("%d %b %Y %H:%M")}')
            if route.planned_miles:
                lines.append(f'- **Miles:** {route.planned_miles}')
            if route.driver:
                lines.append(f'- **Driver:** {e(route.driver.first_name)} {e(route.driver.last_name)}')
    else:
        lines.append('- *(No routes)*')

    return '\n'.join(lines)


def _build_driver_markdown(driver):
    e = _md_e
    fd = _fmt_date
    xi = _expiry_icon
    full_name = f'{driver.first_name} {driver.last_name}'
    lines = [
        '---',
        'colorFreezeLevel: 2',
        'initialExpandLevel: 2',
        '---',
        f'# 👤 {e(full_name)} — {e(driver.employee_id)}',
        '',
        '## 📋 Personal Info',
        f'- **Status:** {driver.get_status_display()}',
        f'- **Employment:** {driver.get_employment_type_display()}',
        f'- **Joined:** {fd(driver.join_date)}',
    ]
    if driver.phone:
        lines.append(f'- **Phone:** {e(driver.phone)}')
    if driver.email:
        lines.append(f'- **Email:** {e(driver.email)}')
    if driver.address:
        lines.append(f'- **Address:** {e(driver.address)[:80]}')

    # Current vehicle
    assignment = driver.vehicle_assignments.filter(is_current=True).select_related('vehicle').first()
    lines.append('')
    lines.append('## 🚛 Assigned Vehicle')
    if assignment:
        v = assignment.vehicle
        lines.append(f'- **Vehicle:** {e(v.registration)} — {e(v.make)} {e(v.model)}')
        lines.append(f'- **Since:** {fd(assignment.assigned_date)}')
        lines.append(f'- **Status:** {v.get_status_display()}')
    else:
        lines.append('- *(No vehicle assigned)*')

    # Licence
    lines.append('')
    lines.append('## 🪪 Licence & Compliance')
    if driver.licence_number:
        lines.append(f'- **Licence №:** {e(driver.licence_number)}')
    if driver.licence_categories:
        lines.append(f'- **Categories:** {e(driver.licence_categories)}')
    if driver.licence_expiry:
        lines.append(f'- **Licence Expires:** {fd(driver.licence_expiry)} {xi(driver.licence_expiry)}')
    if driver.dbs_expiry:
        lines.append(f'- **DBS Expires:** {fd(driver.dbs_expiry)} {xi(driver.dbs_expiry)}')
    if driver.right_to_work_expiry:
        lines.append(f'- **Right to Work Expires:** {fd(driver.right_to_work_expiry)} {xi(driver.right_to_work_expiry)}')

    # Documents
    docs = list(driver.documents.order_by('expiry_date'))
    lines.append('')
    lines.append(f'## 📄 Documents ({len(docs)})')
    if docs:
        for doc in docs:
            icon = xi(doc.expiry_date)
            lines.append(f'### {icon} {e(doc.title)}')
            lines.append(f'- **Category:** {doc.get_category_display()}')
            if doc.expiry_date:
                lines.append(f'- **Expires:** {fd(doc.expiry_date)}')
    else:
        lines.append('- *(No documents)*')

    # Leave
    leaves = list(driver.leave_requests.order_by('-start_date')[:8])
    lines.append('')
    lines.append(f'## 🏖️ Leave')
    if leaves:
        for lr in leaves:
            status_icon = '✅' if lr.status == 'approved' else '⏳' if lr.status == 'pending' else '❌'
            lines.append(f'### {status_icon} {e(lr.get_leave_type_display())}')
            lines.append(f'- **Period:** {fd(lr.start_date)} → {fd(lr.end_date)}')
            lines.append(f'- **Days:** {lr.days}')
            lines.append(f'- **Status:** {lr.get_status_display()}')
    else:
        lines.append('- *(No leave records)*')

    # Wages
    wages = list(driver.wage_records.order_by('-period_start')[:6])
    lines.append('')
    lines.append(f'## 💷 Wages')
    if wages:
        for w in wages:
            lines.append(f'### {fd(w.period_start)} → {fd(w.period_end)}')
            lines.append(f'- **Net Pay:** £{w.net_amount}')
            lines.append(f'- **Status:** {w.get_status_display()}')
            if w.fine_deductions:
                lines.append(f'- **Fine Deductions:** £{w.fine_deductions}')
    else:
        lines.append('- *(No wage records)*')

    # Fines
    fines = list(driver.fines.order_by('-incident_date')[:6])
    lines.append('')
    lines.append(f'## ⚠️ Fines ({driver.fines.count()})')
    if fines:
        for fine in fines:
            lines.append(f'### {e(fine.get_fine_type_display())} · £{fine.amount}')
            lines.append(f'- **Date:** {fd(fine.incident_date)}')
            lines.append(f'- **Status:** {fine.get_status_display()}')
    else:
        lines.append('- *(No fines)*')

    # Contracts
    contracts = list(driver.contracts.order_by('-start_date')[:4])
    lines.append('')
    lines.append(f'## 📝 Contracts')
    if contracts:
        for c in contracts:
            lines.append(f'### {e(c.title)}')
            lines.append(f'- **Type:** {c.get_contract_type_display()}')
            lines.append(f'- **Period:** {fd(c.start_date)} → {fd(c.end_date)}')
            lines.append(f'- **Status:** {c.get_status_display()}')
    else:
        lines.append('- *(No contracts)*')

    # Routes
    routes = list(driver.routes.order_by('-departure_time')[:5])
    lines.append('')
    lines.append(f'## 🛣️ Recent Routes')
    if routes:
        for route in routes:
            label = e(route.departure_location) or 'Route'
            lines.append(f'### {label}')
            lines.append(f'- **Status:** {route.get_status_display()}')
            if route.departure_time:
                lines.append(f'- **Departed:** {route.departure_time.strftime("%d %b %Y %H:%M")}')
            if route.planned_miles:
                lines.append(f'- **Miles:** {route.planned_miles}')
    else:
        lines.append('- *(No routes)*')

    return '\n'.join(lines)


def _build_fleet_markdown():
    e = _md_e
    fd = _fmt_date
    xi = _expiry_icon
    today = timezone.now().date()

    vehicles = Vehicle.objects.prefetch_related(
        'documents', 'fines', 'driver_assignments__driver'
    ).order_by('status', 'registration')

    drivers = Driver.objects.prefetch_related(
        'vehicle_assignments__vehicle', 'documents', 'leave_requests'
    ).order_by('status', 'last_name')

    company_docs = CompanyDocument.objects.order_by('category', 'expiry_date')

    lines = [
        '---',
        'colorFreezeLevel: 2',
        'initialExpandLevel: 2',
        '---',
        '# 🚛 Fleet Overview',
        '',
    ]

    # ── Vehicles ──────────────────────────────────────────────────────────────
    active_v = [v for v in vehicles if v.status == 'active']
    other_v  = [v for v in vehicles if v.status != 'active']

    lines.append(f'## 🚗 Active Vehicles ({len(active_v)})')
    for v in active_v:
        assignment = next(
            (a for a in v.driver_assignments.all() if a.is_current), None
        )
        driver_name = (
            f'{assignment.driver.first_name} {assignment.driver.last_name}'
            if assignment else 'Unassigned'
        )
        expired_docs = sum(
            1 for d in v.documents.all()
            if d.expiry_date and (d.expiry_date - today).days < 0
        )
        warning_docs = sum(
            1 for d in v.documents.all()
            if d.expiry_date and 0 <= (d.expiry_date - today).days <= 90
        )
        unpaid_fines = sum(1 for f in v.fines.all() if f.status == 'unpaid')

        lines.append(f'### 🟢 {e(v.registration)} — {e(v.make)} {e(v.model)}')
        lines.append(f'- **Driver:** {e(driver_name)}')
        lines.append(f'- **Fuel:** {v.get_fuel_type_display()} · {v.get_euro_standard_display()}')
        if expired_docs:
            lines.append(f'- **🔴 Expired Docs:** {expired_docs}')
        if warning_docs:
            lines.append(f'- **🟡 Docs Expiring Soon:** {warning_docs}')
        if unpaid_fines:
            lines.append(f'- **⚠️ Unpaid Fines:** {unpaid_fines}')

    if other_v:
        lines.append('')
        lines.append(f'## 🔴 Other Vehicles ({len(other_v)})')
        for v in other_v:
            lines.append(f'### {e(v.registration)} — {e(v.make)} {e(v.model)}')
            lines.append(f'- **Status:** {v.get_status_display()}')

    # ── Drivers ───────────────────────────────────────────────────────────────
    active_d = [d for d in drivers if d.status == 'active']
    other_d  = [d for d in drivers if d.status != 'active']

    lines.append('')
    lines.append(f'## 👥 Active Drivers ({len(active_d)})')
    for d in active_d:
        full_name = f'{d.first_name} {d.last_name}'
        assignment = next(
            (a for a in d.vehicle_assignments.all() if a.is_current), None
        )
        vehicle_reg = e(assignment.vehicle.registration) if assignment else 'No vehicle'
        expired_docs = sum(
            1 for doc in d.documents.all()
            if doc.expiry_date and (doc.expiry_date - today).days < 0
        )
        lines.append(f'### {e(full_name)} ({e(d.employee_id)})')
        lines.append(f'- **Vehicle:** {vehicle_reg}')
        lines.append(f'- **Type:** {d.get_employment_type_display()}')
        if d.licence_expiry:
            lines.append(f'- **Licence:** {fd(d.licence_expiry)} {xi(d.licence_expiry)}')
        if expired_docs:
            lines.append(f'- **🔴 Expired Docs:** {expired_docs}')

    if other_d:
        lines.append('')
        lines.append(f'## 👤 Inactive Drivers ({len(other_d)})')
        for d in other_d:
            lines.append(f'### {e(d.first_name)} {e(d.last_name)}')
            lines.append(f'- **Status:** {d.get_status_display()}')

    # ── Company Documents ─────────────────────────────────────────────────────
    lines.append('')
    lines.append(f'## 📁 Company Documents ({company_docs.count()})')
    by_cat = {}
    for doc in company_docs:
        cat = doc.get_category_display()
        by_cat.setdefault(cat, []).append(doc)
    for cat, docs in by_cat.items():
        lines.append(f'### 📂 {e(cat)}')
        for doc in docs:
            icon = xi(doc.expiry_date)
            lines.append(f'#### {icon} {e(doc.title)}')
            if doc.expiry_date:
                lines.append(f'- **Expires:** {fd(doc.expiry_date)}')
            if doc.issuing_body:
                lines.append(f'- **Issuer:** {e(doc.issuing_body)}')

    return '\n'.join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Mind Map views
# ─────────────────────────────────────────────────────────────────────────────

def _get_or_build_cache(map_type, object_id, build_fn):
    """
    Fetch markdown from MindMapCache.
    - If no row exists → build, save, return.
    - If stale=True    → rebuild, save, return.
    - Otherwise        → return cached markdown immediately (zero heavy queries).
    """
    from .models import MindMapCache
    try:
        cache = MindMapCache.objects.get(map_type=map_type, object_id=object_id)
        if cache.is_stale:
            cache.markdown  = build_fn()
            cache.is_stale  = False
            cache.save(update_fields=['markdown', 'is_stale', 'last_built'])
    except MindMapCache.DoesNotExist:
        cache = MindMapCache.objects.create(
            map_type=map_type,
            object_id=object_id,
            markdown=build_fn(),
            is_stale=False,
        )
    return cache


@never_cache
@login_required
def fleet_mindmap(request):
    from django.urls import reverse
    cache = _get_or_build_cache(
        map_type='fleet',
        object_id=None,
        build_fn=_build_fleet_markdown,
    )
    return render(request, 'fleet/mindmap.html', {
        'title': 'Fleet Overview',
        'subtitle': 'Vehicles · Drivers · Company Documents',
        'markdown': cache.markdown,
        'markdown_json': json.dumps(cache.markdown),
        'last_built': cache.last_built,
        'rebuild_url': reverse('fleet:mindmap_rebuild'),
        'rebuild_data': 'fleet',
        'back_url': reverse('fleet:dashboard'),
        'back_label': 'Fleet Dashboard',
    })


@login_required
@never_cache
@login_required
def vehicle_mindmap(request, pk):
    from django.urls import reverse
    vehicle = get_object_or_404(Vehicle, pk=pk)
    cache = _get_or_build_cache(
        map_type='vehicle',
        object_id=pk,
        build_fn=lambda: _build_vehicle_markdown(vehicle),
    )
    return render(request, 'fleet/mindmap.html', {
        'title': f'{vehicle.registration} Mind Map',
        'subtitle': f'{vehicle.make} {vehicle.model} — Full Overview',
        'markdown': cache.markdown,
        'markdown_json': json.dumps(cache.markdown),
        'last_built': cache.last_built,
        'rebuild_url': reverse('fleet:mindmap_rebuild'),
        'rebuild_data': f'vehicle:{pk}',
        'back_url': reverse('fleet:vehicle_detail', kwargs={'pk': vehicle.pk}),
        'back_label': 'Vehicle Detail',
    })


@never_cache
@login_required
def driver_mindmap(request, pk):
    from django.urls import reverse
    driver = get_object_or_404(Driver, pk=pk)
    full_name = f'{driver.first_name} {driver.last_name}'
    cache = _get_or_build_cache(
        map_type='driver',
        object_id=pk,
        build_fn=lambda: _build_driver_markdown(driver),
    )
    return render(request, 'fleet/mindmap.html', {
        'title': f'{full_name} Mind Map',
        'subtitle': f'{driver.employee_id} — Full Profile',
        'markdown': cache.markdown,
        'markdown_json': json.dumps(cache.markdown),
        'last_built': cache.last_built,
        'rebuild_url': reverse('fleet:mindmap_rebuild'),
        'rebuild_data': f'driver:{pk}',
        'back_url': reverse('fleet:driver_detail', kwargs={'pk': driver.pk}),
        'back_label': 'Driver Detail',
    })


@login_required
def mindmap_rebuild(request):
    """Force-rebuild a mind map cache entry. POST only."""
    from django.urls import reverse
    from .models import MindMapCache
    if request.method != 'POST':
        return redirect('fleet:fleet_mindmap')

    target = request.POST.get('target', 'fleet')   # e.g. 'fleet', 'vehicle:3', 'driver:7'

    if target == 'fleet':
        cache = _get_or_build_cache('fleet', None, _build_fleet_markdown)
        # Force rebuild even if not stale
        cache.markdown = _build_fleet_markdown()
        cache.is_stale = False
        cache.save(update_fields=['markdown', 'is_stale', 'last_built'])
        messages.success(request, 'Fleet mind map rebuilt.')
        return redirect('fleet:fleet_mindmap')

    kind, _, oid = target.partition(':')
    oid = int(oid)

    if kind == 'vehicle':
        vehicle = get_object_or_404(Vehicle, pk=oid)
        md = _build_vehicle_markdown(vehicle)
        MindMapCache.objects.update_or_create(
            map_type='vehicle', object_id=oid,
            defaults={'markdown': md, 'is_stale': False},
        )
        messages.success(request, f'Mind map for {vehicle.registration} rebuilt.')
        return redirect('fleet:vehicle_mindmap', pk=oid)

    if kind == 'driver':
        driver = get_object_or_404(Driver, pk=oid)
        md = _build_driver_markdown(driver)
        MindMapCache.objects.update_or_create(
            map_type='driver', object_id=oid,
            defaults={'markdown': md, 'is_stale': False},
        )
        messages.success(request, f'Mind map for {driver.first_name} {driver.last_name} rebuilt.')
        return redirect('fleet:driver_mindmap', pk=oid)

    return redirect('fleet:fleet_mindmap')
