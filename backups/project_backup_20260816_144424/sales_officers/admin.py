from django.contrib import admin
from .models import SalesOfficer

@admin.register(SalesOfficer)
class SalesOfficerAdmin(admin.ModelAdmin):
    list_display = ('name', 'employee_id', 'dealer', 'phone', 'email', 'is_active', 'joining_date')
    list_filter = ('dealer', 'is_active', 'division', 'district', 'area')
    search_fields = ('name', 'employee_id', 'phone', 'email')
