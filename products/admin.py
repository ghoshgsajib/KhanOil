from django.contrib import admin
from .models import Product, ProductPackage

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'product_type', 'is_active', 'created_at')
    list_filter = ('product_type', 'is_active')
    search_fields = ('name', 'code')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ProductPackage)
class ProductPackageAdmin(admin.ModelAdmin):
    list_display = ('product', 'size', 'bottles_per_carton', 'carton_weight_kg', 'price_per_carton', 'min_cartons', 'is_active')
    list_filter = ('size', 'is_active')
    search_fields = ('product__name',)
