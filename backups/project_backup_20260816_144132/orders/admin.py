from django.contrib import admin
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.template.loader import render_to_string
from django.urls import path, reverse
from django.utils.html import format_html
from django.template.response import TemplateResponse

from .models import Shop, Order, OrderItem

try:
    from xhtml2pdf import pisa
except ImportError:
    pisa = None


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ('total_price',)


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ('name', 'dealer', 'sales_officer', 'phone', 'division', 'district', 'area', 'created_at')
    list_filter = ('division', 'district', 'area', 'dealer')
    search_fields = ('name', 'owner_name', 'phone', 'address')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'shop', 'sales_officer', 'dealer', 'status', 'payment_status', 'order_date', 'delivery_date', 'total_amount', 'amount_paid', 'due_amount', 'invoice_link')
    list_filter = ('status', 'payment_status', 'order_date', 'delivery_date')
    search_fields = ('order_number', 'shop__name', 'dealer__name', 'sales_officer__name')
    inlines = (OrderItemInline,)
    readonly_fields = ('order_date', 'created_at', 'updated_at')

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<path:object_id>/invoice/', self.admin_site.admin_view(self.order_invoice_view), name='orders_order_invoice'),
            path('<path:object_id>/invoice/pdf/', self.admin_site.admin_view(self.order_invoice_pdf_view), name='orders_order_invoice_pdf'),
        ]
        return custom_urls + urls

    def invoice_link(self, obj):
        return format_html(
            '<a href="{}">View Invoice</a><br><a href="{}">PDF</a>',
            reverse('admin:orders_order_invoice', args=[obj.pk]),
            reverse('admin:orders_order_invoice_pdf', args=[obj.pk]),
        )

    invoice_link.short_description = 'Invoice'

    def _get_invoice_pdf_url(self, pk):
        """Return admin URL for the invoice PDF for order pk."""
        try:
            return reverse('admin:orders_order_invoice_pdf', args=[pk])
        except Exception:
            return ''

    def get_object(self, request, object_id, from_field=None):
        return super().get_object(request, object_id, from_field)

    def _has_invoice_access(self, request, order):
        user = request.user
        if user.is_superuser:
            return True
        if hasattr(user, 'profile'):
            if user.profile.role == 'dealer' and order.dealer and order.dealer.user == user:
                return True
            if user.profile.role == 'seller' and order.sales_officer and order.sales_officer.user == user:
                return True
        return False

    def order_invoice_view(self, request, object_id):
        order = self.get_object(request, object_id)
        if not order:
            raise Http404
        if not self._has_invoice_access(request, order):
            return HttpResponseForbidden('You do not have permission to view this invoice.')
        context = {
            **self.admin_site.each_context(request),
            'order': order,
            'due_amount': order.due_amount,
            'pdf_url': self._get_invoice_pdf_url(order.pk),
        }
        return TemplateResponse(request, 'admin/orders/order_invoice.html', context)

    def order_invoice_pdf_view(self, request, object_id):
        order = self.get_object(request, object_id)
        if not order:
            raise Http404
        if not self._has_invoice_access(request, order):
            return HttpResponseForbidden('You do not have permission to download this invoice.')
        if pisa is None:
            return HttpResponse('PDF generation package is not installed. Install xhtml2pdf.', status=500)

        html = render_to_string('admin/orders/order_invoice_pdf.html', {
            'order': order,
            'due_amount': order.due_amount,
        })
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
        pisa_status = pisa.CreatePDF(html, dest=response)
        if pisa_status.err:
            return HttpResponse('Error generating PDF', status=500)
        return response


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product_package', 'carton_quantity', 'price_per_carton', 'total_price')
    search_fields = ('order__order_number', 'product_package__product__name')
