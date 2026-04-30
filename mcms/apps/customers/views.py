"""Views for customers app."""

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from .models import Customer, Consignee
from .forms import CustomerForm, ConsigneeForm


# ─── Template Views ──────────────────────────────────────────────────────────

@login_required
def customer_list(request):
    q = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if q:
        customers = customers.filter(name__icontains=q)
    return render(request, 'customers/list.html', {'customers': customers, 'q': q})


@login_required
def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.created_by = request.user
            customer.save()
            messages.success(request, f'Customer "{customer.name}" created.')
            return redirect('customers:detail', pk=customer.pk)
    else:
        form = CustomerForm()
    return render(request, 'customers/form.html', {'form': form, 'title': 'New Customer'})


@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    consignees = customer.consignees.all()
    invoices = customer.invoices.select_related('consignee').order_by('-invoice_date')[:20]
    return render(request, 'customers/detail.html', {
        'customer': customer,
        'consignees': consignees,
        'invoices': invoices,
    })


@login_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, f'Customer "{customer.name}" updated.')
            return redirect('customers:detail', pk=customer.pk)
    else:
        form = CustomerForm(instance=customer)
    return render(request, 'customers/form.html', {
        'form': form,
        'title': f'Edit — {customer.name}',
        'customer': customer,
    })


@login_required
def consignee_create(request):
    customer_id = request.GET.get('customer') or request.POST.get('customer')
    initial = {}
    if customer_id:
        initial['customer'] = customer_id
    if request.method == 'POST':
        form = ConsigneeForm(request.POST)
        if form.is_valid():
            consignee = form.save(commit=False)
            consignee.created_by = request.user
            consignee.save()
            messages.success(request, f'Consignee "{consignee.name}" created.')
            if consignee.customer_id:
                return redirect('customers:detail', pk=consignee.customer_id)
            return redirect('customers:list')
    else:
        form = ConsigneeForm(initial=initial)
    return render(request, 'customers/consignee_form.html', {'form': form, 'title': 'New Consignee'})


@login_required
def consignee_edit(request, pk):
    consignee = get_object_or_404(Consignee, pk=pk)
    if request.method == 'POST':
        form = ConsigneeForm(request.POST, instance=consignee)
        if form.is_valid():
            form.save()
            messages.success(request, f'Consignee "{consignee.name}" updated.')
            if consignee.customer_id:
                return redirect('customers:detail', pk=consignee.customer_id)
            return redirect('customers:list')
    else:
        form = ConsigneeForm(instance=consignee)
    return render(request, 'customers/consignee_form.html', {
        'form': form,
        'title': f'Edit Consignee — {consignee.name}',
        'consignee': consignee,
    })


# ─── JSON API Views ───────────────────────────────────────────────────────────

def customer_create_api(request):
    """JSON: quick-create a customer from the invoice form inline panel."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    import json
    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST
    name = (data.get('name') or '').strip()
    if not name:
        return JsonResponse({'error': 'Name is required'}, status=400)
    customer = Customer.objects.create(
        name=name,
        mobile=data.get('mobile', ''),
        home_tel=data.get('home_tel', ''),
        email=data.get('email', ''),
        postcode=data.get('postcode', ''),
        house_no=data.get('house_no', ''),
        street_name=data.get('street_name', ''),
        town=data.get('town', ''),
        created_by=request.user if request.user.is_authenticated else None,
    )
    return JsonResponse({'id': customer.id, 'name': customer.name})


def consignee_create_api(request, pk):
    """JSON: quick-create a consignee from the invoice form inline panel."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    import json
    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST
    name = (data.get('name') or '').strip()
    if not name:
        return JsonResponse({'error': 'Name is required'}, status=400)
    customer = Customer.objects.filter(pk=pk).first()
    consignee = Consignee.objects.create(
        customer=customer,
        name=name,
        mobile=data.get('mobile', ''),
        state=data.get('state', ''),
        district=data.get('district', ''),
        taluka=data.get('taluka', ''),
        town_village=data.get('town_village', ''),
        pin_code=data.get('pin_code', ''),
        address=data.get('address', ''),
        destination=data.get('destination', 'PAKISTAN'),
        created_by=request.user if request.user.is_authenticated else None,
    )
    return JsonResponse({'id': consignee.id, 'name': consignee.name, 'destination': consignee.destination})


def customer_search_api(request):
    """JSON: search customers by name for invoice form autocomplete."""
    q = request.GET.get('q', '').strip()
    results = []
    if q:
        customers = Customer.objects.filter(name__icontains=q).values(
            'id', 'name', 'postcode', 'mobile', 'balance'
        )[:15]
        results = [
            {
                'id': c['id'],
                'name': c['name'],
                'postcode': c['postcode'],
                'mobile': c['mobile'],
                'balance': str(c['balance']),
            }
            for c in customers
        ]
    return JsonResponse({'results': results})


def consignee_list_api(request, pk):
    """JSON: list consignees for a given customer (for invoice form)."""
    consignees = Consignee.objects.filter(customer_id=pk).values(
        'id', 'name', 'destination', 'state', 'district', 'mobile'
    )
    return JsonResponse({'results': list(consignees)})
