"""URLs for fleet app."""

from django.urls import path
from . import views

app_name = 'fleet'

urlpatterns = [
    # Dashboard
    path('', views.fleet_dashboard, name='dashboard'),

    # Vehicles
    path('vehicles/', views.vehicle_list, name='vehicle_list'),
    path('vehicles/new/', views.vehicle_create, name='vehicle_create'),
    path('vehicles/<int:pk>/', views.vehicle_detail, name='vehicle_detail'),
    path('vehicles/<int:pk>/edit/', views.vehicle_edit, name='vehicle_edit'),
    path('vehicles/<int:vehicle_pk>/docs/add/', views.vehicle_doc_add, name='vehicle_doc_add'),
    path('vehicles/docs/<int:pk>/delete/', views.vehicle_doc_delete, name='vehicle_doc_delete'),
    path('vehicles/<int:vehicle_pk>/fuel/add/', views.fuel_log_add, name='fuel_log_add'),
    path('vehicles/<int:vehicle_pk>/expenses/add/', views.expense_add, name='expense_add'),
    path('vehicles/<int:vehicle_pk>/fines/add/', views.fine_add, name='fine_add_vehicle'),
    path('vehicles/<int:vehicle_pk>/checks/new/', views.daily_check_create, name='daily_check_create_vehicle'),

    # Fines
    path('fines/', views.fine_list, name='fine_list'),
    path('fines/add/', views.fine_add, name='fine_add'),
    path('fines/<int:pk>/edit/', views.fine_edit, name='fine_edit'),

    # Daily Checks
    path('checks/new/', views.daily_check_create, name='daily_check_create'),
    path('checks/<int:pk>/', views.daily_check_detail, name='daily_check_detail'),

    # Drivers
    path('drivers/', views.driver_list, name='driver_list'),
    path('drivers/new/', views.driver_create, name='driver_create'),
    path('drivers/<int:pk>/', views.driver_detail, name='driver_detail'),
    path('drivers/<int:pk>/edit/', views.driver_edit, name='driver_edit'),
    path('drivers/<int:driver_pk>/docs/add/', views.driver_doc_add, name='driver_doc_add'),
    path('drivers/<int:driver_pk>/assign/', views.driver_assign_vehicle, name='driver_assign_vehicle'),
    path('drivers/<int:driver_pk>/leave/add/', views.leave_add, name='leave_add_driver'),
    path('drivers/<int:driver_pk>/wages/add/', views.wage_add, name='wage_add_driver'),

    # Leave
    path('leave/', views.leave_list, name='leave_list'),
    path('leave/add/', views.leave_add, name='leave_add'),
    path('leave/<int:pk>/approve/', views.leave_approve, name='leave_approve'),

    # Wages
    path('wages/', views.wage_list, name='wage_list'),
    path('wages/add/', views.wage_add, name='wage_add'),
    path('wages/<int:pk>/', views.wage_detail, name='wage_detail'),

    # Contracts
    path('contracts/', views.contract_list, name='contract_list'),
    path('contracts/add/', views.contract_add, name='contract_add'),
    path('contracts/<int:pk>/edit/', views.contract_edit, name='contract_edit'),

    # Company Documents
    path('documents/', views.company_doc_list, name='company_doc_list'),
    path('documents/add/', views.company_doc_add, name='company_doc_add'),
    path('documents/<int:pk>/edit/', views.company_doc_edit, name='company_doc_edit'),
    path('documents/<int:pk>/delete/', views.company_doc_delete, name='company_doc_delete'),

    # Alert Settings
    path('settings/alerts/', views.alert_settings, name='alert_settings'),

    # Route Map & Planner
    path('map/', views.route_map, name='route_map'),
    path('routes/plan/', views.route_plan, name='route_plan'),
    path('routes/new/', views.route_create, name='route_create'),
    path('routes/<int:pk>/status/', views.route_update_status, name='route_update_status'),

    # Mind Maps
    path('mindmap/', views.fleet_mindmap, name='fleet_mindmap'),
    path('mindmap/rebuild/', views.mindmap_rebuild, name='mindmap_rebuild'),
    path('vehicles/<int:pk>/mindmap/', views.vehicle_mindmap, name='vehicle_mindmap'),
    path('drivers/<int:pk>/mindmap/', views.driver_mindmap, name='driver_mindmap'),
]
