from django.contrib import admin
from .models import Profile, CompanyProfile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'division', 'district', 'area', 'created_at')
    list_filter = ('role', 'division', 'district', 'area')
    search_fields = ('user__username', 'user__email', 'phone', 'division', 'district', 'area')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'location', 'business_type', 'hotline', 'price_list_date', 'is_active')
    list_filter = ('is_active', 'business_type')
    search_fields = ('company_name', 'location', 'business_type', 'products', 'email', 'website', 'hotline')
    readonly_fields = ('created_at', 'updated_at')
