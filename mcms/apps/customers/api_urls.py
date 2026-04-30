"""JSON API URLs for customers (autocomplete / lookup)."""

from django.urls import path
from . import views

urlpatterns = [
    path('search/', views.customer_search_api, name='customer-search'),
    path('create/', views.customer_create_api, name='customer-create'),
    path('<int:pk>/consignees/', views.consignee_list_api, name='consignee-list'),
    path('<int:pk>/consignees/create/', views.consignee_create_api, name='consignee-create'),
]
