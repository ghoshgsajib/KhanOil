from django import forms
from .models import Shop
from sales_officers.models import SalesOfficer


class SellerOrderForm(forms.Form):
    shop = forms.ModelChoiceField(queryset=Shop.objects.none(), label='Select Shop')
    carton_quantity = forms.IntegerField(
        min_value=1,
        label='Order Cartons',
        help_text='Enter the number of cartons to order. Minimum depends on the product package.',
    )

    def __init__(self, *args, sales_officer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if sales_officer is not None:
            self.fields['shop'].queryset = sales_officer.shops.order_by('name')
        else:
            self.fields['shop'].queryset = Shop.objects.none()


class ShopForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = ['name', 'owner_name', 'phone', 'address', 'division', 'district', 'area']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, sales_officer=None, **kwargs):
        super().__init__(*args, **kwargs)
        # SalesOfficer-specific logic not required here; the view sets sales_officer and dealer on save


class DealerOrderForm(forms.Form):
    sales_officer = forms.ModelChoiceField(queryset=SalesOfficer.objects.none(), label='Select Sales Officer')
    shop = forms.ModelChoiceField(queryset=Shop.objects.none(), label='Select Shop')
    carton_quantity = forms.IntegerField(
        min_value=1,
        label='Order Cartons',
        help_text='Enter number of cartons to order.'
    )

    def __init__(self, *args, dealer=None, **kwargs):
        super().__init__(*args, **kwargs)
        from sales_officers.models import SalesOfficer as SO
        if dealer is not None:
            self.fields['sales_officer'].queryset = SO.objects.filter(dealer=dealer, is_active=True).order_by('name')
            self.fields['shop'].queryset = Shop.objects.filter(dealer=dealer).order_by('name')
        else:
            self.fields['sales_officer'].queryset = SalesOfficer.objects.none()
            self.fields['shop'].queryset = Shop.objects.none()

    def clean(self):
        cleaned = super().clean()
        sales_officer = cleaned.get('sales_officer')
        shop = cleaned.get('shop')
        if sales_officer and shop and shop.sales_officer != sales_officer:
            raise forms.ValidationError('Selected shop does not belong to the chosen sales officer.')
        return cleaned
