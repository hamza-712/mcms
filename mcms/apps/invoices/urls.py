"""URLs for invoices app."""

from django.urls import path
from . import views

app_name = 'invoices'

urlpatterns = [
    # Type selector (replaces direct /new/ link)
    path('new/', views.invoice_select_type, name='create'),

    # Parcel booking invoices
    path('', views.invoice_list, name='list'),
    path('parcel/new/', views.invoice_create, name='parcel_create'),
    path('<int:pk>/', views.invoice_detail, name='detail'),
    path('<int:pk>/edit/', views.invoice_edit, name='edit'),
    path('<int:pk>/items/add/', views.invoice_item_add, name='item-add'),
    path('items/<int:item_pk>/delete/', views.invoice_item_delete, name='item-delete'),

    # Custom invoices
    path('custom/', views.custom_invoice_list, name='custom_list'),
    path('custom/new/', views.custom_invoice_create, name='custom_create'),
    path('custom/<int:pk>/', views.custom_invoice_detail, name='custom_detail'),
    path('custom/<int:pk>/edit/', views.custom_invoice_edit, name='custom_edit'),
    path('custom/<int:pk>/pdf/', views.custom_invoice_pdf, name='custom_pdf'),
]
