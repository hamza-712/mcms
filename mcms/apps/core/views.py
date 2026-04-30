"""Views for core app."""

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import views as auth_views, login
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from rest_framework import viewsets

from .models import *
from .forms import ProfileForm


class CoreViewSet(viewsets.ViewSet):
    """Base viewset for core app."""
    pass


def health_check(request):
    """Health check endpoint - returns application status."""
    return JsonResponse({
        'status': 'healthy',
        'service': 'MCMS - Cargo Management System',
        'version': '1.0.0',
        'message': 'Application is running'
    })


class LoginView(auth_views.LoginView):
    template_name = 'core/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        user = self.request.user
        role = getattr(user, 'role', None)
        if role == User.Role.CUSTOMER:
            return reverse_lazy('core:portal_home')
        if role in (User.Role.ADMIN, User.Role.STAFF, User.Role.AGENT_UK, User.Role.AGENT_PK):
            return reverse_lazy('dashboard:dashboard')
        return reverse_lazy('dashboard:dashboard')


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy('core:login')


class PasswordResetView(auth_views.PasswordResetView):
    template_name = 'core/password_reset.html'
    email_template_name = 'core/password_reset_email.html'
    success_url = reverse_lazy('core:password_reset_done')


class PasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = 'core/password_reset_done.html'


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = 'core/password_reset_confirm.html'
    success_url = reverse_lazy('core:password_reset_complete')


class PasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = 'core/password_reset_complete.html'


@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            return redirect('core:profile')
    else:
        form = ProfileForm(instance=user)
    return render(request, 'core/profile.html', {'form': form})


# ─── Customer Portal Views ────────────────────────────────────────────────────

@login_required
def portal_home(request):
    from mcms.apps.inquiries.models import BookingRequest
    my_bookings = BookingRequest.objects.filter(customer=request.user).order_by('-created_at')[:5]
    return render(request, 'portal/home.html', {'my_bookings': my_bookings})


@login_required
def portal_book(request):
    from mcms.apps.inquiries.models import BookingRequest
    submitted = False
    booking_id = None

    if request.method == 'POST':
        # Collect checkbox item_types (multiple values)
        item_types_list = request.POST.getlist('item_types')
        item_types_str = ', '.join(item_types_list)

        booking = BookingRequest(
            customer=request.user,
            sender_name=request.POST.get('sender_name', ''),
            sender_mobile=request.POST.get('sender_mobile', ''),
            sender_email=request.POST.get('sender_email', ''),
            sender_address=request.POST.get('sender_address', ''),
            sender_postcode=request.POST.get('sender_postcode', ''),
            receiver_name=request.POST.get('receiver_name', ''),
            receiver_company=request.POST.get('receiver_company', ''),
            receiver_mobile=request.POST.get('receiver_mobile', ''),
            receiver_email=request.POST.get('receiver_email', ''),
            receiver_country=request.POST.get('receiver_country', 'Pakistan'),
            receiver_city=request.POST.get('receiver_city', ''),
            receiver_address=request.POST.get('receiver_address', ''),
            receiver_postcode=request.POST.get('receiver_postcode', ''),
            item_types=item_types_str,
            item_description=request.POST.get('item_description', ''),
            item_quantity=int(request.POST.get('item_quantity', 1) or 1),
            item_weight=float(request.POST.get('item_weight', 0) or 0),
            dim_l=float(request.POST.get('dim_l', 0) or 0),
            dim_w=float(request.POST.get('dim_w', 0) or 0),
            dim_h=float(request.POST.get('dim_h', 0) or 0),
            marketing_consent=bool(request.POST.get('marketing_consent')),
            created_by=request.user,
        )
        if not booking.receiver_name or not booking.sender_name:
            messages.error(request, 'Sender and receiver names are required.')
        else:
            booking.save()
            submitted = True
            booking_id = booking.id

    return render(request, 'portal/booking.html', {
        'submitted': submitted,
        'booking_id': booking_id,
    })


@login_required
def portal_track(request):
    from mcms.apps.invoices.models import Invoice
    from mcms.apps.inquiries.models import BookingRequest

    ref = request.GET.get('ref', '').strip()
    searched = bool(ref)
    invoice = None
    booking = None

    if ref:
        # Try invoice number
        try:
            inv_num = int(ref.replace('INV-', '').replace('inv-', ''))
            invoice = Invoice.objects.select_related('consignee', 'customer').filter(
                invoice_number=inv_num,
                customer__in=[]  # open to all for now — show any invoice by number
            ).first()
            # Allow lookup by number regardless of customer (staff can see all)
            if not invoice:
                invoice = Invoice.objects.select_related('consignee').filter(invoice_number=inv_num).first()
        except (ValueError, TypeError):
            pass

        # Try booking ref BK-XX
        if not invoice:
            try:
                bk_num = int(ref.upper().replace('BK-', '').replace('BK', ''))
                booking = BookingRequest.objects.filter(pk=bk_num, customer=request.user).first()
            except (ValueError, TypeError):
                pass

    return render(request, 'portal/track.html', {
        'ref': ref,
        'searched': searched,
        'invoice': invoice,
        'booking': booking,
    })


@login_required
def portal_inquiry(request):
    from mcms.apps.inquiries.models import Inquiry
    submitted = False

    if request.method == 'POST':
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()
        if subject and message:
            Inquiry.objects.create(
                customer=request.user,
                name=request.POST.get('name', request.user.get_full_name() or request.user.email),
                email=request.POST.get('email', request.user.email),
                phone=request.POST.get('phone', ''),
                category=request.POST.get('category', 'INQUIRY'),
                subject=subject,
                message=message,
                reference_no=request.POST.get('reference_no', ''),
                created_by=request.user,
            )
            submitted = True
        else:
            messages.error(request, 'Subject and message are required.')

    return render(request, 'portal/inquiry.html', {'submitted': submitted})
