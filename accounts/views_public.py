from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib import messages
from rest_framework.authtoken.models import Token
from accounts.forms import DealerSignUpForm, SellerSignUpForm, LoginForm
from accounts.models import Profile, CompanyProfile
from location.models import Division, District, Area
from products.models import Category, Product
from notifications.models import notify_admins, create_notification
import json


def home(request):
    """Homepage - for everyone"""
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile:
            if profile.is_dealer:
                return redirect('dealer_dashboard')
            elif profile.is_seller:
                return redirect('seller_dashboard')
        return redirect('admin_products')

    categories = Category.objects.filter(is_active=True, parent__isnull=True).order_by('name')
    category_cards = []
    for category in categories:
        product_count = Product.objects.filter(category=category, is_active=True).count()
        if product_count:
            category_cards.append({'category': category, 'product_count': product_count})

    featured_products = (
        Product.objects.filter(is_active=True)
        .select_related('category')
        .order_by('-created_at')[:6]
    )

    return render(request, 'home.html', {
        'company': CompanyProfile.get_active(),
        'category_cards': category_cards,
        'featured_products': featured_products,
    })


@require_http_methods(["GET", "POST"])
def signup_role_select(request):
    """Role selection page - Choose Dealer or Seller"""
    if request.method == 'POST':
        role = request.POST.get('role')
        if role == 'dealer':
            return redirect('accounts:signup_dealer')
        elif role == 'seller':
            return redirect('accounts:signup_seller')
        else:
            messages.error(request, 'Please select a role.')
    
    return render(request, 'accounts/signup_role.html')


@require_http_methods(["GET", "POST"])
def signup_dealer(request):
    """Dealer signup form. Dealer accounts are created as pending requests until admin approval."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = DealerSignUpForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                user = form.save()
                Token.objects.get_or_create(user=user)
                notify_admins(
                    'New dealer signup request',
                    f'{user.get_full_name() or user.username} submitted a new dealer signup request and is awaiting approval.',
                    ''
                )
                create_notification(
                    user,
                    'Dealer request submitted',
                    'Your dealership request has been sent to admin. Please wait for approval.',
                    ''
                )
                login(request, user)
                messages.success(request, 'Your dealership request has been sent to admin. Please wait for approval.')
                return redirect('accounts:signup_success')
            except Exception as e:
                messages.error(request, f'Signup failed: {str(e)}')
    else:
        form = DealerSignUpForm()
    
    context = {
        'form': form,
        'role': 'Dealer (Wholesale)'
    }
    return render(request, 'accounts/signup_form.html', context)


@require_http_methods(["GET", "POST"])
def signup_seller(request):
    """Seller signup form"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = SellerSignUpForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                user = form.save()
                Token.objects.get_or_create(user=user)
                notify_admins(
                    'New seller signup request',
                    f'{user.get_full_name() or user.username} submitted a new seller signup request and is waiting for dealer approval.',
                    ''
                )
                create_notification(
                    user,
                    'Seller account submitted',
                    'Your seller account has been created and is waiting for dealer approval.',
                    ''
                )
                login(request, user)
                messages.success(request, 'Seller account created! Waiting for dealer approval.')
                return redirect('accounts:signup_success')
            except Exception as e:
                messages.error(request, f'Signup failed: {str(e)}')
    else:
        form = SellerSignUpForm()
    
    context = {
        'form': form,
        'role': 'Seller (Retail)'
    }
    return render(request, 'accounts/signup_form.html', context)


@login_required
def signup_success(request):
    """Signup success page. Dealer signups are treated as pending dealership requests."""
    profile = getattr(request.user, 'profile', None)
    role = getattr(profile, 'role', None)
    context = {
        'profile': profile,
        'role': role,
    }
    if role == 'dealer':
        context['message'] = 'Your dealership request has been submitted successfully. Admin review is pending.'
    elif role == 'seller':
        context['message'] = 'Your seller account has been created successfully.'
    else:
        context['message'] = 'Your account has been created successfully.'
    return render(request, 'accounts/signup_success.html', context)


@require_http_methods(["GET", "POST"])
def login_view(request):
    """User login"""
    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.user.is_authenticated:
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['email']
            password = form.cleaned_data['password']

            user = User.objects.filter(email__iexact=identifier).first() or User.objects.filter(username__iexact=identifier).first()

            if user is not None:
                user = authenticate(request, username=user.username, password=password)

                if user is not None:
                    login(request, user)
                    if form.cleaned_data.get('remember_me'):
                        request.session.set_expiry(30 * 24 * 60 * 60)  # 30 days

                    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                        return redirect(next_url)

                    profile = getattr(user, 'profile', None)
                    if profile and profile.is_dealer:
                        return redirect('dealer_dashboard')
                    elif profile and profile.is_seller:
                        return redirect('seller_dashboard')
                    else:
                        return redirect('admin_products')
                else:
                    messages.error(request, 'Invalid password.')
            else:
                messages.error(request, 'Account not found. Use your email or username.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@login_required
def logout_view(request):
    """User logout"""
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')


def get_districts(request, division_id):
    """Get districts for a division (AJAX)"""
    try:
        division = Division.objects.get(id=division_id)
        districts = list(District.objects.filter(division=division, is_active=True).values('id', 'name'))
        return JsonResponse({'districts': districts})
    except:
        return JsonResponse({'districts': []})


def get_areas(request, district_id):
    """Get areas for a district (AJAX)"""
    try:
        district = District.objects.get(id=district_id)
        areas = list(Area.objects.filter(district=district, is_active=True).values('id', 'name'))
        return JsonResponse({'areas': areas})
    except:
        return JsonResponse({'areas': []})
