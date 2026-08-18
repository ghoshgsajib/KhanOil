from django import forms
from django.db import transaction

from .models import Product, Category, ProductPackage


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name',
            'code',
            'category',
            'product_type',
            'unit',
            'description',
            'image',
            'base_price',
            'dealer_price',
            'seller_price',
            'admin_stock',
            'is_active',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'name': forms.TextInput(attrs={'placeholder': 'Example: Miniket Rice'}),
            'code': forms.TextInput(attrs={'placeholder': 'Example: MINIKET-5KG'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        dealer_price = cleaned_data.get('dealer_price')
        seller_price = cleaned_data.get('seller_price')

        if dealer_price is not None and dealer_price <= 0:
            self.add_error('dealer_price', 'Dealer price must be greater than 0.')
        if seller_price is not None and seller_price <= 0:
            self.add_error('seller_price', 'Seller price must be greater than 0.')
        if dealer_price and seller_price and seller_price <= dealer_price:
            self.add_error('seller_price', 'Seller price must be greater than dealer price.')

        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        product = super().save(commit=commit)
        if not commit:
            return product

        if not product.packages.filter(is_active=True).exists():
            default_size = '1L' if product.unit == 'L' else '1KG'
            fallback_price = product.base_price or product.dealer_price or product.seller_price or 0
            ProductPackage.objects.create(
                product=product,
                size=default_size,
                bottles_per_carton=1,
                carton_weight_kg=1,
                price_per_carton=fallback_price,
                cost_price_per_carton=0,
                min_cartons=1,
                is_active=True,
            )
        return product
