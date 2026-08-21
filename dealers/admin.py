from django.contrib import admin, messages
from django.core.mail import send_mail
from django.conf import settings
from django.urls import path, reverse
from django.utils.html import format_html
from django.shortcuts import redirect, get_object_or_404

from .models import Dealer, ProductRequest
from notifications.models import create_notification


@admin.register(Dealer)
class DealerAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner_name', 'phone', 'email', 'division', 'district', 'area', 'status', 'created_at', 'approve_link')
    list_filter = ('status', 'division', 'district', 'area')
    search_fields = ('name', 'owner_name', 'phone', 'email', 'trade_license', 'vat_reg')
    readonly_fields = ('created_at', 'updated_at')
    actions = ('approve_dealership', 'reject_dealership')

    def approve_dealership(self, request, queryset):
        updated = 0
        for dealer in queryset:
            dealer.status = 'approved'
            dealer.save()
            user = getattr(dealer, 'user', None)
            if user:
                user.is_staff = False
                user.is_superuser = False
                user.save()
                try:
                    profile = getattr(user, 'profile', None)
                    if profile:
                        profile.role = 'dealer'
                        profile.save()
                except Exception:
                    pass
                try:
                    send_mail(
                        'Dealership Approved',
                        f'Hello {dealer.owner_name or dealer.name}, your dealership request has been approved.',
                        settings.DEFAULT_FROM_EMAIL,
                        [user.email],
                        fail_silently=True,
                    )
                except Exception:
                    pass
                create_notification(
                    user,
                    'Dealership approved',
                    f'Your dealership request for {dealer.name} has been approved by the admin.',
                    ''
                )
            updated += 1
        self.message_user(request, f"{updated} dealership(s) approved.", level=messages.SUCCESS)

    approve_dealership.short_description = 'Approve selected dealership requests'

    def reject_dealership(self, request, queryset):
        updated = 0
        for dealer in queryset:
            dealer.status = 'rejected'
            dealer.save()
            user = getattr(dealer, 'user', None)
            if user:
                create_notification(
                    user,
                    'Dealership request rejected',
                    f'Your dealership request for {dealer.name} was rejected by the admin. Please update your information and resubmit.',
                    ''
                )
            updated += 1
        self.message_user(request, f"{updated} dealership(s) rejected.", level=messages.WARNING)

    reject_dealership.short_description = 'Reject selected dealership requests'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:object_id>/approve/', self.admin_site.admin_view(self.approve_view), name='dealers_dealer_approve'),
        ]
        return custom_urls + urls

    def approve_view(self, request, object_id):
        dealer = get_object_or_404(Dealer, pk=object_id)
        dealer.status = 'approved'
        dealer.save()
        user = getattr(dealer, 'user', None)
        if user:
            user.is_staff = False
            user.is_superuser = False
            user.save()
            try:
                profile = getattr(user, 'profile', None)
                if profile:
                    profile.role = 'dealer'
                    profile.save()
            except Exception:
                pass
            try:
                send_mail(
                    'Dealership Approved',
                    f'Hello {dealer.owner_name or dealer.name}, your dealership request has been approved.',
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=True,
                )
            except Exception:
                pass
            create_notification(
                user,
                'Dealership approved',
                f'Your dealership request for {dealer.name} has been approved by the admin.',
                ''
            )
        self.message_user(request, 'Dealership approved.', level=messages.SUCCESS)
        return redirect(reverse('admin:dealers_dealer_changelist'))

    def approve_link(self, obj):
        if obj.status != 'approved':
            url = reverse('admin:dealers_dealer_approve', args=[obj.pk])
            return format_html('<a class="button" href="{}">Approve</a>', url)
        return '—'

    approve_link.short_description = 'Approve'


@admin.register(ProductRequest)
class ProductRequestAdmin(admin.ModelAdmin):
    list_display = ('dealer', 'product_package', 'requested_cartons', 'status', 'created_at')
    list_filter = ('status', 'product_package')
    search_fields = ('dealer__name', 'product_package__product__name')
    readonly_fields = ('created_at', 'updated_at')
