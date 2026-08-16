from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'division', 'district', 'area', 'created_at')
    list_filter = ('role', 'division', 'district', 'area')
    search_fields = ('user__username', 'user__email', 'phone', 'division', 'district', 'area')
    readonly_fields = ('created_at', 'updated_at')
