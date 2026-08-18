from django import forms
from django.contrib.auth.models import User
from accounts.models import Profile
from dealers.models import Dealer
from sales_officers.models import SalesOfficer
from location.models import Division, District, Area


class DealerSignUpForm(forms.Form):
    """Dealer signup form with role-based registration flow."""

    username = forms.CharField(
        min_length=3,
        label='Username',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'})
    )
    full_name = forms.CharField(
        max_length=200,
        label='Full Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your full name'})
    )
    company_name = forms.CharField(
        max_length=200,
        label='Company Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Business / company name'})
    )
    owner_name = forms.CharField(
        max_length=200,
        label='Owner Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Business owner name'})
    )
    email = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your@email.com'})
    )
    phone = forms.CharField(
        max_length=15,
        label='Phone Number',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '01XXXXXXXXX'})
    )
    password = forms.CharField(
        min_length=8,
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Minimum 8 characters'})
    )
    password_confirm = forms.CharField(
        min_length=8,
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Re-enter password'})
    )

    business_type = forms.CharField(
        max_length=80,
        required=False,
        label='Business Type',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Wholesale / Distributor / Retailer'})
    )
    trade_license = forms.CharField(
        max_length=50,
        required=False,
        label='Trade License Number',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter trade license number (optional)'})
    )
    vat_reg = forms.CharField(
        max_length=50,
        label='VAT Registration Number',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'})
    )
    address = forms.CharField(
        label='Detailed Address',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter complete business address'})
    )
    division = forms.ModelChoiceField(
        queryset=Division.objects.filter(is_active=True),
        label='Division',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.filter(is_active=True),
        label='District',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    area = forms.ModelChoiceField(
        queryset=Area.objects.filter(is_active=True),
        label='Area / Thana',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    profile_photo = forms.ImageField(
        required=False,
        label='Profile Photo',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/png,image/jpeg,image/jpg,image/gif'})
    )
    trade_license_file = forms.FileField(
        required=False,
        label='Trade License Document',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'})
    )
    terms = forms.BooleanField(
        label='I agree to the terms and conditions',
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('Username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Email already registered.')
        return email

    def clean_profile_photo(self):
        photo = self.cleaned_data.get('profile_photo')
        if not photo:
            return photo
        ext = photo.name.lower().split('.')[-1]
        if ext not in {'jpg', 'jpeg', 'png', 'gif'}:
            raise forms.ValidationError('Profile image must be JPG, JPEG, PNG, or GIF.')
        if photo.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Profile image must be 2MB or smaller.')
        return photo

    def clean_trade_license_file(self):
        file = self.cleaned_data.get('trade_license_file')
        if not file:
            return file
        ext = file.name.lower().split('.')[-1]
        if ext not in {'pdf', 'jpg', 'jpeg', 'png'}:
            raise forms.ValidationError('Trade license file must be PDF, JPG, JPEG, or PNG.')
        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Trade license file must be 5MB or smaller.')
        return file

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        division = cleaned_data.get('division')
        district = cleaned_data.get('district')
        area = cleaned_data.get('area')

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError('Passwords do not match.')
        if district and division and district.division_id != division.id:
            raise forms.ValidationError('Selected district does not belong to the selected division.')
        if area and district and area.district_id != district.id:
            raise forms.ValidationError('Selected area does not belong to the selected district.')
        return cleaned_data

    def save(self):
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['full_name']
        )

        profile = Profile.objects.get(user=user)
        profile.role = 'dealer'
        profile.phone = data['phone']
        profile.address = data['address']
        profile.division = data['division']
        profile.district = data['district']
        profile.area = data['area']
        profile.save()

        Dealer.objects.create(
            user=user,
            name=data.get('company_name') or data['full_name'],
            owner_name=data['owner_name'],
            email=data['email'],
            phone=data['phone'],
            address=data['address'],
            division=data['division'],
            district=data['district'],
            area=data['area'],
            photo=data.get('profile_photo') or None,
            trade_license=data['trade_license'],
            trade_license_file=data.get('trade_license_file') or None,
            vat_reg=data.get('vat_reg', ''),
            status='pending'
        )
        return user


class SellerSignUpForm(forms.Form):
    """Seller signup form with role-based registration flow."""

    username = forms.CharField(
        min_length=3,
        label='Username',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'})
    )
    full_name = forms.CharField(
        max_length=200,
        label='Full Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your full name'})
    )
    shop_name = forms.CharField(
        max_length=200,
        label='Shop Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your shop / store name'})
    )
    email = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your@email.com'})
    )
    phone = forms.CharField(
        max_length=15,
        label='Phone Number',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '01XXXXXXXXX'})
    )
    password = forms.CharField(
        min_length=8,
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Minimum 8 characters'})
    )
    password_confirm = forms.CharField(
        min_length=8,
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Re-enter password'})
    )
    shop_category = forms.CharField(
        max_length=80,
        required=False,
        label='Shop Category',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'General store / grocery / fuel station'})
    )
    address = forms.CharField(
        label='Detailed Address',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter your shop address'})
    )
    division = forms.ModelChoiceField(
        queryset=Division.objects.filter(is_active=True),
        label='Division',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.filter(is_active=True),
        label='District',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    area = forms.ModelChoiceField(
        queryset=Area.objects.filter(is_active=True),
        label='Area / Thana',
        widget=forms.Select(attrs={'class': 'form-control location-select'})
    )
    profile_photo = forms.ImageField(
        required=False,
        label='Profile Photo',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/png,image/jpeg,image/jpg,image/gif'})
    )
    shop_license_file = forms.FileField(
        required=False,
        label='Shop License Document',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'})
    )
    terms = forms.BooleanField(
        label='I agree to the terms and conditions',
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('Username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Email already registered.')
        return email

    def clean_profile_photo(self):
        photo = self.cleaned_data.get('profile_photo')
        if not photo:
            return photo
        ext = photo.name.lower().split('.')[-1]
        if ext not in {'jpg', 'jpeg', 'png', 'gif'}:
            raise forms.ValidationError('Profile image must be JPG, JPEG, PNG, or GIF.')
        if photo.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Profile image must be 2MB or smaller.')
        return photo

    def clean_shop_license_file(self):
        file = self.cleaned_data.get('shop_license_file')
        if not file:
            return file
        ext = file.name.lower().split('.')[-1]
        if ext not in {'pdf', 'jpg', 'jpeg', 'png'}:
            raise forms.ValidationError('Shop license file must be PDF, JPG, JPEG, or PNG.')
        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Shop license file must be 5MB or smaller.')
        return file

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        division = cleaned_data.get('division')
        district = cleaned_data.get('district')
        area = cleaned_data.get('area')

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError('Passwords do not match.')
        if district and division and district.division_id != division.id:
            raise forms.ValidationError('Selected district does not belong to the selected division.')
        if area and district and area.district_id != district.id:
            raise forms.ValidationError('Selected area does not belong to the selected district.')
        return cleaned_data

    def save(self):
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['full_name']
        )

        profile = Profile.objects.get(user=user)
        profile.role = 'seller'
        profile.phone = data['phone']
        profile.address = data['address']
        profile.division = data['division']
        profile.district = data['district']
        profile.area = data['area']
        profile.save()

        SalesOfficer.objects.create(
            user=user,
            name=data['full_name'],
            employee_id=f'SO-{user.id:06d}',
            email=data['email'],
            phone=data['phone'],
            address=data['address'],
            division=data['division'],
            district=data['district'],
            area=data['area'],
            photo=data.get('profile_photo') or None,
            shop_license_file=data.get('shop_license_file') or None,
            is_active=True
        )
        return user


class LoginForm(forms.Form):
    """Simple login form; accepts either email or username."""
    email = forms.CharField(
        label='Email / Username',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email or username',
            'autocomplete': 'username',
        })
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        })
    )
    remember_me = forms.BooleanField(
        label='Remember me',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
