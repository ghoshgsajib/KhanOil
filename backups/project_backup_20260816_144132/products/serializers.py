from rest_framework import serializers
from .models import Product, ProductPackage


class ProductPackageSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = ProductPackage
        fields = ['id', 'product', 'product_name', 'size', 'bottles_per_carton', 'carton_weight_kg', 'price_per_carton', 'min_cartons', 'is_active']


class ProductSerializer(serializers.ModelSerializer):
    packages = ProductPackageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'code', 'product_type', 'description', 'is_active', 'created_at', 'updated_at', 'packages']
