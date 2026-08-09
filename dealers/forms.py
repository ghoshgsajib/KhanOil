from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from sales_officers.models import SalesOfficer
from .models import ProductRequest


class DealerSignupForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text='Required. Use a valid business email.')
    name = forms.CharField(max_length=200, help_text='Dealer business or company name.')
    owner_name = forms.CharField(max_length=200, help_text='Owner or manager full name.')
    phone = forms.CharField(max_length=15, help_text='Primary contact phone number.')
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), help_text='Business address.')
    division = forms.CharField(max_length=50, help_text='Division or state.')
    district = forms.CharField(max_length=50, help_text='District or city.')
    area = forms.CharField(max_length=100, help_text='Local area or market.')
    trade_license = forms.CharField(max_length=50, help_text='Trade license number.')
    vat_reg = forms.CharField(max_length=50, help_text='VAT registration number.')
    photo = forms.ImageField(required=False, help_text='Optional business photo or license image.')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class DealerSellerForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text='Seller contact email.')
    name = forms.CharField(max_length=200, help_text='Seller full name.')
    employee_id = forms.CharField(max_length=20, required=False, help_text='Employee ID (leave blank to auto-generate).')
    phone = forms.CharField(max_length=15, help_text='Phone number of the seller.')
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), help_text='Seller address.')
    division = forms.CharField(max_length=50, help_text='Division or state.')
    district = forms.CharField(max_length=50, help_text='District or city.')
    area = forms.CharField(max_length=100, help_text='Local area or market.')
    photo = forms.ImageField(required=False, help_text='Optional photo of the seller.')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, dealer=None, **kwargs):
        self.dealer = dealer
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        user = super().save(commit=commit)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = getattr(user, 'profile', None)
            if profile:
                profile.role = 'seller'
                profile.save()
        employee_id = self.cleaned_data.get('employee_id')
        if not employee_id:
            employee_id = f'EMP{user.id:04d}'
        sales_officer = SalesOfficer.objects.create(
            user=user,
            dealer=self.dealer,
            name=self.cleaned_data['name'],
            employee_id=employee_id,
            phone=self.cleaned_data['phone'],
            email=self.cleaned_data['email'],
            address=self.cleaned_data['address'],
            division=self.cleaned_data['division'],
            district=self.cleaned_data['district'],
            area=self.cleaned_data['area'],
            photo=self.cleaned_data.get('photo'),
            is_active=True,
        )
        return user


class ProductRequestForm(forms.ModelForm):
    class Meta:
        model = ProductRequest
        fields = ['product_package', 'requested_cartons', 'note']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add any comments for admin here.'}),
        }
        labels = {
            'product_package': 'Product Package',
            'requested_cartons': 'Requested Cartons',
            'note': 'Additional Note',
        }


# ------------------------------------------------------------------
# Receive from Seller form (used by dealers to record stock received)
# ------------------------------------------------------------------
from stock.models import Warehouse

class ReceiveFromSellerForm(forms.Form):
    sales_officer = forms.ModelChoiceField(queryset=SalesOfficer.objects.none(), label='Sales Officer')
    warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all(), label='Warehouse')
    quantity_cartons = forms.IntegerField(min_value=1, label='Received Cartons')
    order = forms.ModelChoiceField(queryset=None, required=False, label='Related Order (optional)')
    remarks = forms.CharField(widget=forms.Textarea(attrs={'rows':3}), required=False)

    def __init__(self, *args, dealer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if dealer is not None:
            self.fields['sales_officer'].queryset = SalesOfficer.objects.filter(dealer=dealer, is_active=True).order_by('name')
            # Orders that could be related to this receive action
            from orders.models import Order
            self.fields['order'].queryset = Order.objects.filter(dealer=dealer, status__in=['pending','confirmed','processing','loaded']).order_by('-order_date')
        else:
            self.fields['sales_officer'].queryset = SalesOfficer.objects.none()
            self.fields['order'].queryset = Order.objects.none()
