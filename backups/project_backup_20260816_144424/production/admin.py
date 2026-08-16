from django.contrib import admin
from .models import ProductionBatch


@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_code', 'product', 'status', 'production_date', 'quantity_cartons', 'expiry_date')
    list_filter = ('status', 'product')
    search_fields = ('batch_code', 'product__name')
    readonly_fields = ('created_at', 'updated_at')
