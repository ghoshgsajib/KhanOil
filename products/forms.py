from decimal import Decimal

from django import forms
from django.db import transaction

from .models import Product, Category, ProductPackage


class ProductForm(forms.ModelForm):
    bottles_per_carton = forms.IntegerField(
        min_value=1,
        initial=12,
        help_text='How many bottles/packets are in one carton?',
        widget=forms.NumberInput(attrs={'placeholder': '12'}),
    )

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
            'bottles_per_carton',
            'admin_stock',
            'is_active',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'name': forms.TextInput(attrs={'placeholder': 'Example: Miniket Rice'}),
            'code': forms.TextInput(attrs={'placeholder': 'Example: MINIKET-5KG'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dealer_price'].help_text = 'Unit price per bottle / packet for dealer pricing.'
        self.fields['seller_price'].help_text = 'Unit price per bottle / packet for seller pricing.'
        self.fields['base_price'].help_text = 'Optional admin base price.'
        self.fields['bottles_per_carton'].widget.attrs.update({'class': 'form-control'})
        self.fields['dealer_price'].widget.attrs.update({'class': 'form-control'})
        self.fields['seller_price'].widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        dealer_price = cleaned_data.get('dealer_price')
        seller_price = cleaned_data.get('seller_price')
        bottles_per_carton = cleaned_data.get('bottles_per_carton')

        if bottles_per_carton is not None and bottles_per_carton <= 0:
            self.add_error('bottles_per_carton', 'Carton quantity must be at least 1.')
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
            bottles_per_carton = self.cleaned_data.get('bottles_per_carton') or 1
            carton_total = Decimal(str(product.dealer_price or 0)) * Decimal(str(bottles_per_carton))
            ProductPackage.objects.create(
                product=product,
                size=default_size,
                bottles_per_carton=bottles_per_carton,
                carton_weight_kg=Decimal(str(bottles_per_carton)),
                price_per_carton=carton_total,
                cost_price_per_carton=0,
                min_cartons=1,
                is_active=True,
            )
        return product
