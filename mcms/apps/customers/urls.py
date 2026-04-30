"""URLs for customers app."""

from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    path('', views.customer_list, name='list'),
    path('new/', views.customer_create, name='create'),
    path('<int:pk>/', views.customer_detail, name='detail'),
    path('<int:pk>/edit/', views.customer_edit, name='edit'),
    path('consignees/new/', views.consignee_create, name='consignee-create'),
    path('consignees/<int:pk>/edit/', views.consignee_edit, name='consignee-edit'),
]
