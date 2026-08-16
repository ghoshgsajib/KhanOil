from django.contrib import admin
from .models import Warehouse, StockEntry, StockTransaction


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'manager', 'created_at')
    search_fields = ('name', 'location', 'manager')


@admin.register(StockEntry)
class StockEntryAdmin(admin.ModelAdmin):
    list_display = ('package', 'warehouse', 'dealer', 'quantity_cartons', 'last_updated')
    list_filter = ('warehouse', 'dealer')
    search_fields = ('package__product__name', 'package__size', 'warehouse__name', 'dealer__name')


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ('stock_entry', 'transaction_type', 'quantity_cartons', 'created_at')
    list_filter = ('transaction_type',)
    search_fields = ('stock_entry__package__product__name', 'stock_entry__warehouse__name', 'stock_entry__dealer__name')
