"""Views for contacts directory."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from .models import Contact
from .forms import ContactForm


@login_required
def contact_list(request):
    q = request.GET.get('q', '')
    cat = request.GET.get('category', '')
    fav = request.GET.get('fav', '')

    qs = Contact.objects.all()
    if q:
        qs = qs.filter(
            Q(name__icontains=q) | Q(company__icontains=q) |
            Q(position__icontains=q) | Q(location__icontains=q) |
            Q(phone__icontains=q)
        )
    if cat:
        qs = qs.filter(category=cat)
    if fav:
        qs = qs.filter(is_favourite=True)

    return render(request, 'contacts/list.html', {
        'contacts': qs,
        'q': q,
        'cat_filter': cat,
        'fav_filter': fav,
        'categories': Contact.Category.choices,
    })


@login_required
def contact_create(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.created_by = request.user
            contact.save()
            messages.success(request, f'{contact.name} added to contacts.')
            return redirect('contacts:list')
    else:
        form = ContactForm()
    return render(request, 'contacts/form.html', {'form': form, 'title': 'Add Contact'})


@login_required
def contact_detail(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    return render(request, 'contacts/detail.html', {'contact': contact})


@login_required
def contact_edit(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    if request.method == 'POST':
        form = ContactForm(request.POST, instance=contact)
        if form.is_valid():
            form.save()
            messages.success(request, f'{contact.name} updated.')
            return redirect('contacts:detail', pk=pk)
    else:
        form = ContactForm(instance=contact)
    return render(request, 'contacts/form.html', {
        'form': form, 'contact': contact, 'title': f'Edit — {contact.name}'
    })


@login_required
def contact_delete(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    if request.method == 'POST':
        name = contact.name
        contact.delete()
        messages.success(request, f'{name} removed from contacts.')
        return redirect('contacts:list')
    return render(request, 'contacts/confirm_delete.html', {'contact': contact})


@login_required
def contact_toggle_favourite(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    contact.is_favourite = not contact.is_favourite
    contact.save(update_fields=['is_favourite'])
    return redirect(request.META.get('HTTP_REFERER', 'contacts:list'))
