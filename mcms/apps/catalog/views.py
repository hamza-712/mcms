"""Views for catalog app."""

import json
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from .models import Item
from .forms import ItemForm


@login_required
def item_list(request):
    q = request.GET.get('q', '').strip()
    items = Item.objects.all()
    if q:
        items = items.filter(name__icontains=q)
    return render(request, 'catalog/list.html', {'items': items, 'q': q})


@login_required
def item_create(request):
    if request.method == 'POST':
        form = ItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.created_by = request.user
            item.save()
            messages.success(request, f'Item "{item.name}" added.')
            return redirect('catalog:list')
    else:
        form = ItemForm()
    return render(request, 'catalog/form.html', {'form': form, 'title': 'Add Item'})


@login_required
def item_edit(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if request.method == 'POST':
        form = ItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f'Item "{item.name}" updated.')
            return redirect('catalog:list')
    else:
        form = ItemForm(instance=item)
    return render(request, 'catalog/form.html', {'form': form, 'title': 'Edit Item', 'item': item})


@login_required
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if request.method == 'POST':
        name = item.name
        item.delete()
        messages.success(request, f'Item "{name}" deleted.')
    return redirect('catalog:list')


def item_autocomplete(request):
    """JSON endpoint for item name autocomplete."""
    q = request.GET.get('q', '').strip()
    results = []
    if q:
        items = Item.objects.filter(name__icontains=q).values('id', 'name', 'default_unit_price')[:20]
        results = list(items)
    return JsonResponse({'results': results})
