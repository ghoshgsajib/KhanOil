from django.contrib import admin
from .models import SalesReport, StockReport


@admin.register(SalesReport)
class SalesReportAdmin(admin.ModelAdmin):
    list_display = ('start_date', 'end_date', 'total_orders', 'total_sales_amount', 'generated_by', 'generated_at')
    list_filter = ('generated_at',)
    search_fields = ('generated_by__username',)


@admin.register(StockReport)
class StockReportAdmin(admin.ModelAdmin):
    list_display = ('report_date', 'total_products', 'total_cartons', 'generated_by', 'generated_at')
    list_filter = ('report_date',)
    search_fields = ('generated_by__username',)
