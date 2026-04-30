"""Operations app URLs."""
from django.urls import path
from . import views

app_name = 'operations'

urlpatterns = [
    # Job entry (fast daily entry)
    path('jobs/entry/', views.job_entry, name='job_entry'),
    path('jobs/', views.job_list, name='job_list'),
    path('jobs/<int:pk>/edit/', views.job_edit, name='job_edit'),
    path('jobs/<int:pk>/delete/', views.job_delete, name='job_delete'),

    # Clients & accounts
    path('clients/', views.client_list, name='client_list'),
    path('clients/<int:pk>/', views.client_detail, name='client_detail'),

    # P&L summary
    path('accounts/', views.accounts_summary, name='accounts_summary'),

    # Payroll
    path('payroll/', views.payroll_list, name='payroll_list'),
    path('payroll/new/', views.payroll_create, name='payroll_create'),
    path('payroll/<int:pk>/', views.payroll_detail, name='payroll_detail'),
    path('payroll/<int:pk>/close/', views.payroll_close, name='payroll_close'),
    path('payroll/<int:pk>/reopen/', views.payroll_reopen, name='payroll_reopen'),
    path('payroll/<int:pk>/autofill/', views.payroll_autofill, name='payroll_autofill'),
    path('payroll/<int:pk>/entry/<int:entry_pk>/save/', views.payroll_entry_save, name='payroll_entry_save'),

    # Exports
    path('jobs/export/csv/', views.export_jobs_csv, name='export_jobs_csv'),
    path('jobs/export/excel/', views.export_jobs_excel, name='export_jobs_excel'),
    path('payroll/<int:pk>/export/excel/', views.export_payroll_excel, name='export_payroll_excel'),

    # Pivot table
    path('pivot/', views.pivot_table, name='pivot_table'),

    # PDF client statement
    path('clients/<int:pk>/statement/pdf/', views.client_statement_pdf, name='client_statement_pdf'),

    # Trend chart data
    path('accounts/trend/', views.accounts_trend, name='accounts_trend'),

    # Van availability
    path('availability/', views.van_availability, name='van_availability'),

    # Service schedule
    path('service/', views.service_schedule, name='service_schedule'),

    # API
    path('api/clients/<int:client_id>/contracts/', views.api_client_contracts, name='api_client_contracts'),
]
