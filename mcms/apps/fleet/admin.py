"""Admin for fleet."""
from django.contrib import admin
from .models import (
    Vehicle, VehicleDocument, FuelLog, VehicleExpense, Fine, FineDeductionInstalment,
    Driver, DriverDocument, DriverVehicleAssignment,
    LeaveEntitlement, LeaveRequest,
    WageRecord, Contract, CompanyDocument, AlertConfiguration, DailyCheck, DailyCheckItem, CheckPhoto,
)


class VehicleDocumentInline(admin.TabularInline):
    model = VehicleDocument
    extra = 0
    fields = ('category', 'title', 'expiry_date', 'file')


class FineInline(admin.TabularInline):
    model = Fine
    extra = 0
    fields = ('fine_type', 'incident_date', 'amount', 'status', 'charge_to_driver')


class FuelLogInline(admin.TabularInline):
    model = FuelLog
    extra = 0
    fields = ('date', 'litres', 'amount', 'mileage_at_fill')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('name', 'registration', 'make', 'model', 'year', 'status', 'created_at')
    list_filter = ('status', 'make')
    search_fields = ('name', 'registration', 'vin')
    inlines = [VehicleDocumentInline, FineInline, FuelLogInline]


@admin.register(VehicleDocument)
class VehicleDocumentAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'category', 'title', 'expiry_date', 'issued_by')
    list_filter = ('category', 'vehicle')
    search_fields = ('title', 'vehicle__registration')


@admin.register(FuelLog)
class FuelLogAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'driver', 'date', 'litres', 'amount', 'mileage_at_fill')
    list_filter = ('vehicle',)
    date_hierarchy = 'date'


@admin.register(VehicleExpense)
class VehicleExpenseAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'category', 'date', 'amount', 'supplier')
    list_filter = ('category', 'vehicle')
    date_hierarchy = 'date'


class FineDeductionInstalmentInline(admin.TabularInline):
    model = FineDeductionInstalment
    extra = 0


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'driver', 'fine_type', 'incident_date', 'amount', 'status', 'charge_to_driver', 'due_date')
    list_filter = ('fine_type', 'status', 'charge_to_driver', 'vehicle')
    search_fields = ('reference_number', 'vehicle__registration', 'driver__last_name')
    date_hierarchy = 'incident_date'
    inlines = [FineDeductionInstalmentInline]


class DailyCheckItemInline(admin.TabularInline):
    model = DailyCheckItem
    extra = 0


class CheckPhotoInline(admin.TabularInline):
    model = CheckPhoto
    extra = 0
    fk_name = 'daily_check'


@admin.register(DailyCheck)
class DailyCheckAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'driver', 'check_date', 'overall_result', 'odometer')
    list_filter = ('vehicle', 'overall_result')
    date_hierarchy = 'check_date'
    inlines = [DailyCheckItemInline, CheckPhotoInline]


class DriverDocumentInline(admin.TabularInline):
    model = DriverDocument
    extra = 0
    fields = ('category', 'title', 'expiry_date', 'file')


class DriverVehicleAssignmentInline(admin.TabularInline):
    model = DriverVehicleAssignment
    extra = 0
    fields = ('vehicle', 'assigned_date', 'end_date', 'is_current')


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'employee_id', 'rate_type', 'daily_rate', 'status', 'join_date', 'licence_expiry')
    list_filter = ('status', 'employment_type', 'rate_type')
    search_fields = ('first_name', 'last_name', 'employee_id', 'ni_number', 'licence_number')
    inlines = [DriverDocumentInline, DriverVehicleAssignmentInline]
    fieldsets = (
        ('Personal', {'fields': ('first_name', 'last_name', 'employee_id', 'date_of_birth', 'photo', 'phone', 'email', 'address', 'postcode', 'emergency_contact_name', 'emergency_contact_phone')}),
        ('Employment', {'fields': ('join_date', 'employment_type', 'probation_end_date', 'status')}),
        ('Payroll', {'fields': ('rate_type', 'daily_rate', 'ni_number', 'tax_code', 'bank_sort_code', 'bank_account_number')}),
        ('Compliance', {'fields': ('licence_number', 'licence_expiry', 'licence_categories', 'dbs_check_date', 'dbs_expiry', 'right_to_work_expiry')}),
        ('Portal', {'fields': ('user',)}),
    )


@admin.register(LeaveEntitlement)
class LeaveEntitlementAdmin(admin.ModelAdmin):
    list_display = ('driver', 'year', 'annual_days', 'carried_over', 'days_taken', 'days_remaining')
    list_filter = ('year',)


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('driver', 'leave_type', 'start_date', 'end_date', 'days', 'is_paid', 'status')
    list_filter = ('leave_type', 'status', 'is_paid')
    search_fields = ('driver__last_name', 'driver__first_name')


class FineDeductionInstalmentInline2(admin.TabularInline):
    model = FineDeductionInstalment
    extra = 0


@admin.register(WageRecord)
class WageRecordAdmin(admin.ModelAdmin):
    list_display = ('driver', 'period_start', 'period_end', 'gross_amount', 'fine_deductions', 'net_amount', 'status')
    list_filter = ('status', 'rate_type')
    search_fields = ('driver__last_name',)
    inlines = [FineDeductionInstalmentInline2]


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ('title', 'contract_type', 'counterparty', 'driver', 'start_date', 'end_date', 'status')
    list_filter = ('contract_type', 'status')
    search_fields = ('title', 'counterparty', 'driver__last_name')


@admin.register(CompanyDocument)
class CompanyDocumentAdmin(admin.ModelAdmin):
    list_display = ('category', 'title', 'issuing_body', 'expiry_date', 'renewal_date')
    list_filter = ('category',)
    search_fields = ('title', 'issuing_body')


@admin.register(AlertConfiguration)
class AlertConfigurationAdmin(admin.ModelAdmin):
    list_display = ('doc_type', 'light_amber_days', 'full_amber_days', 'red_days', 'email_enabled', 'dashboard_enabled')
