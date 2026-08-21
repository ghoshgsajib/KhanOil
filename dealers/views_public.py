from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import models
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, HttpResponseForbidden

from orders.models import Order
from products.models import ProductPackage
from sales_officers.models import SalesOfficer
from stock.models import StockEntry
from rest_framework.authtoken.models import Token
from notifications.models import Notification
from .forms import DealerSignupForm
from .models import Dealer

User = get_user_model()


def notify_admins(subject, body, url=''):
    admins = User.objects.filter(is_staff=True, is_active=True)
    for admin in admins:
        Notification.objects.create(
            recipient=admin,
            title=subject,
            message=body,
            url=url,
        )
        try:
            send_mail(
                subject,
                body,
                'no-reply@example.com',
                [admin.email],
                fail_silently=True,
            )
        except Exception:
            pass


def dealer_signup(request):
    if request.user.is_authenticated and getattr(request.user, 'dealer', None):
        return redirect('dealers:request_dealership')

    if request.method == 'POST':
        form = DealerSignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            user.email = form.cleaned_data['email']
            user.save()
            if hasattr(user, 'profile'):
                user.profile.role = 'dealer'
                user.profile.save()
            Token.objects.get_or_create(user=user)
            dealer = Dealer.objects.create(
                user=user,
                name=form.cleaned_data['name'],
                owner_name=form.cleaned_data['owner_name'],
                phone=form.cleaned_data['phone'],
                email=form.cleaned_data['email'],
                address=form.cleaned_data['address'],
                division=form.cleaned_data['division'],
                district=form.cleaned_data['district'],
                area=form.cleaned_data['area'],
                trade_license=form.cleaned_data['trade_license'],
                vat_reg=form.cleaned_data['vat_reg'],
                photo=form.cleaned_data.get('photo'),
                status='pending',
            )
            login(request, user)
            subject = f"New dealer signup request: {dealer.name}"
            body = (
                f"Dealer {dealer.name} ({dealer.owner_name}) has submitted a dealer signup request.\n"
                f"Email: {dealer.email}\n"
                f"Phone: {dealer.phone}\n"
                f"Status: {dealer.status}\n"
            )
            notify_admins(subject, body)
            Notification.objects.create(
                recipient=user,
                title='Dealer request submitted',
                message='Your dealer signup request has been submitted successfully and is pending admin approval.',
            )
            messages.success(request, 'Your dealer signup request has been sent successfully. Admin review is pending.')
            return render(request, 'dealers/signup_success.html')
    else:
        form = DealerSignupForm()
    return render(request, 'dealers/dealer_signup.html', {'form': form})


@login_required
def request_dealership(request):
    user = request.user
    existing = getattr(user, 'dealer', None)
    if request.method == 'POST':
        data = request.POST
        if existing:
            dealer = existing
            dealer.name = data.get('name') or dealer.name
            dealer.owner_name = data.get('owner_name') or dealer.owner_name
            dealer.phone = data.get('phone') or dealer.phone
            dealer.email = data.get('email') or dealer.email
            dealer.address = data.get('address') or dealer.address
            dealer.division = data.get('division') or dealer.division
            dealer.district = data.get('district') or dealer.district
            dealer.area = data.get('area') or dealer.area
            if request.FILES.get('photo'):
                dealer.photo = request.FILES.get('photo')
            dealer.trade_license = data.get('trade_license') or dealer.trade_license
            dealer.vat_reg = data.get('vat_reg') or dealer.vat_reg
            dealer.status = 'pending'
            dealer.save()
        else:
            dealer = Dealer.objects.create(
                user=user,
                name=data.get('name',''),
                owner_name=data.get('owner_name',''),
                phone=data.get('phone',''),
                email=data.get('email',''),
                address=data.get('address',''),
                division=data.get('division',''),
                district=data.get('district',''),
                area=data.get('area',''),
                photo=request.FILES.get('photo'),
                trade_license=data.get('trade_license',''),
                vat_reg=data.get('vat_reg',''),
                status='pending',
            )
        subject = f"Dealer request submitted: {dealer.name}"
        body = (
            f"Dealer {dealer.name} ({dealer.owner_name}) has submitted/updated a dealership request.\n"
            f"Email: {dealer.email}\n"
            f"Phone: {dealer.phone}\n"
            f"Status: {dealer.status}\n"
        )
        notify_admins(subject, body)
        messages.success(request, 'Your dealer request has been submitted successfully. Admin review is pending.')
        return redirect('dealers:request_submitted')

    return render(request, 'dealers/request_form.html', {'dealer': existing})


@login_required
def profile(request):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    orders = dealer.orders.order_by('-order_date')[:5]
    return render(request, 'dealers/profile.html', {
        'dealer': dealer,
        'orders': orders,
        'viewing_as_public': False,
        'is_seller': False,
    })


@login_required
def edit_profile(request):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    if request.method == 'POST':
        dealer.name = request.POST.get('name', dealer.name).strip()
        dealer.owner_name = request.POST.get('owner_name', dealer.owner_name).strip()
        dealer.phone = request.POST.get('phone', dealer.phone).strip()
        dealer.email = request.POST.get('email', dealer.email).strip()
        dealer.address = request.POST.get('address', dealer.address).strip()
        dealer.trade_license = request.POST.get('trade_license', dealer.trade_license).strip()
        dealer.vat_reg = request.POST.get('vat_reg', dealer.vat_reg).strip()

        if request.FILES.get('photo'):
            dealer.photo = request.FILES['photo']

        if request.POST.get('division'):
            dealer.division_id = request.POST.get('division')
        if request.POST.get('district'):
            dealer.district_id = request.POST.get('district')
        if request.POST.get('area'):
            dealer.area_id = request.POST.get('area')

        dealer.save()
        messages.success(request, 'Dealer profile updated successfully.')
        return redirect('dealers:profile')

    divisions = []
    districts = []
    areas = []
    try:
        from location.models import Division, District, Area
        divisions = Division.objects.order_by('name')
        districts = District.objects.order_by('name')
        areas = Area.objects.order_by('name')
    except Exception:
        pass

    return render(request, 'dealers/edit_profile.html', {
        'dealer': dealer,
        'divisions': divisions,
        'districts': districts,
        'areas': areas,
    })


@login_required
def dealer_public_profile(request, dealer_id):
    """Allow sellers (and admins) to view an approved Dealer profile by id.

    Rules:
    - Admins (is_staff) may view any approved dealer.
    - Dealer owner (user linked to dealer) may view their own profile.
    - Sales officers (sellers) may view dealer profiles in their region (area/district/division).
    """
    user = request.user
    is_admin = user.is_staff or (hasattr(user, 'profile') and getattr(user.profile, 'role', None) == 'admin')
    is_seller = hasattr(user, 'salesofficer') and getattr(user, 'salesofficer', None) is not None

    dealer = get_object_or_404(Dealer, pk=dealer_id, status='approved')

    # Allow admins and the dealer owner
    if is_admin or getattr(user, 'dealer', None) == dealer:
        pass
    elif is_seller:
        so = user.salesofficer
        allowed = False
        try:
            if so.area and dealer.area and so.area.strip().lower() == dealer.area.strip().lower():
                allowed = True
            elif so.district and dealer.district and so.district.strip().lower() == dealer.district.strip().lower():
                allowed = True
            elif so.division and dealer.division and so.division.strip().lower() == dealer.division.strip().lower():
                allowed = True
        except Exception:
            allowed = False
        if not allowed:
            messages.error(request, 'You are not authorized to view this dealer profile — not in your region.')
            return redirect('home')
    else:
        messages.error(request, 'Only sellers, dealers and admins can view dealer profiles.')
        return redirect('home')

    orders = dealer.orders.order_by('-order_date')[:5]
    shops = dealer.shops.order_by('-created_at')[:5]
    return render(request, 'dealers/profile.html', {
        'dealer': dealer,
        'orders': orders,
        'shops': shops,
        'viewing_as_public': True,
        'is_seller': is_seller,
    })


@login_required
def seller_list(request):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    sellers = SalesOfficer.objects.filter(dealer=dealer).order_by('name')
    return render(request, 'dealers/seller_list.html', {'dealer': dealer, 'sellers': sellers})


@login_required
def seller_orders(request, seller_id):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    seller = get_object_or_404(SalesOfficer, pk=seller_id, dealer=dealer)
    orders = Order.objects.filter(sales_officer=seller).order_by('-order_date')
    return render(request, 'dealers/seller_orders.html', {
        'dealer': dealer,
        'seller': seller,
        'orders': orders,
    })


@login_required
def product_list(request):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    products = ProductPackage.objects.filter(is_active=True).select_related('product').order_by('product__name', 'size')
    role = request.user.profile.role if hasattr(request.user, 'profile') else 'dealer'
    for product in products:
        product.display_price = product.get_price_for_role(role)
        product.price_label = 'Dealer Price'
        product.category_icon = product.product.category.icon if product.product.category else '📦'
    return render(request, 'dealers/product_list.html', {'dealer': dealer, 'products': products})


@login_required
def product_detail(request, product_id):
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    product = get_object_or_404(ProductPackage.objects.select_related('product'), pk=product_id, is_active=True)
    return render(request, 'dealers/product_detail.html', {
        'dealer': dealer,
        'product': product,
    })


@login_required
def stock_list(request):
    profile = getattr(request.user, 'profile', None)
    if not profile or profile.role != 'dealer':
        return HttpResponseForbidden('This stock page is only available to dealers.')

    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    stock_entries = StockEntry.objects.filter(dealer=dealer).select_related('package', 'package__product', 'package__product__category', 'warehouse').order_by('-last_updated')
    total_cartons = stock_entries.aggregate(total=models.Sum('quantity_cartons'))['total'] or 0

    stock_in = sum(
        (item.quantity_cartons for item in stock_entries if item.quantity_cartons > 0),
        0,
    )
    stock_out = 0
    pending_stock = 0
    current_stock = total_cartons
    active_products = stock_entries.values_list('package__product_id', flat=True).distinct().count()
    warehouse_count = stock_entries.values_list('warehouse_id', flat=True).distinct().count()

    # Keep the page fully database-backed instead of relying on static placeholder values.
    # Stock in/out and pending totals are derived from the live StockEntry / ProductRequest records.
    try:
        from inventory.models import DealerStockRequest
        pending_stock = DealerStockRequest.objects.filter(dealer=dealer, status='pending').aggregate(total=models.Sum('quantity'))['total'] or 0
    except Exception:
        pending_stock = 0

    try:
        from inventory.models import SellerOrder
        stock_out = SellerOrder.objects.filter(dealer=dealer, status__in=['approved', 'delivered']).aggregate(total=models.Sum('quantity'))['total'] or 0
    except Exception:
        stock_out = 0

    return render(request, 'dealers/stock_list.html', {
        'dealer': dealer,
        'stock_entries': stock_entries,
        'total_cartons': total_cartons,
        'stock_in': stock_in,
        'stock_out': stock_out,
        'pending_stock': pending_stock,
        'current_stock': current_stock,
        'active_products': active_products,
        'warehouse_count': warehouse_count,
    })


@login_required
def dashboard(request):
    user = request.user
    dealer = getattr(user, 'dealer', None)
    if not dealer:
        return redirect('dealers:request_dealership')

    orders = dealer.orders.order_by('-order_date')[:10]
    shops = dealer.shops.order_by('-created_at')[:10]
    all_orders = dealer.orders.all()
    stats = {
        'total_orders': all_orders.count(),
        'pending_orders': all_orders.filter(status='pending').count(),
        'confirmed_orders': all_orders.filter(status='confirmed').count(),
        'delivered_orders': all_orders.filter(status='delivered').count(),
        'total_shops': dealer.shops.count(),
        'total_revenue': all_orders.aggregate(total=models.Sum('amount_paid'))['total'] or 0,
        'due_amount': sum(order.due_amount for order in all_orders),
    }
    return render(request, 'dealers/dashboard.html', {
        'dealer': dealer,
        'orders': orders,
        'shops': shops,
        'stats': stats,
    })


@login_required
def request_submitted(request):
    return render(request, 'dealers/request_submitted.html')


@login_required
def pending_requests_for_region(request):
    """List pending Dealer requests in the logged-in seller's region (division/district/area)."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        # only sellers can see regional pending requests
        messages.error(request, 'Only sellers can view regional dealer requests.')
        return redirect('home')

    qs = Dealer.objects.filter(status='pending')
    # prefer most-specific region: area > district > division
    if sales_officer.area:
        qs = qs.filter(Q(area__iexact=sales_officer.area) | Q(district__iexact=sales_officer.district) | Q(division__iexact=sales_officer.division))
    elif sales_officer.district:
        qs = qs.filter(Q(district__iexact=sales_officer.district) | Q(division__iexact=sales_officer.division))
    elif sales_officer.division:
        qs = qs.filter(division__iexact=sales_officer.division)

    qs = qs.order_by('-created_at')
    return render(request, 'dealers/pending_requests.html', {'dealers': qs, 'sales_officer': sales_officer})


@login_required
def seller_approve_dealer(request, dealer_id):
    """Allow an active SalesOfficer to *recommend* a Dealer request to admin if the dealer is in their region.
    Seller recommendation does NOT change Dealer.status — final approval remains with admin."""
    # ensure user is an active sales officer
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer or not sales_officer.is_active:
        messages.error(request, 'Only active sellers can recommend dealer requests.')
        return redirect('home')

    dealer = get_object_or_404(Dealer, pk=dealer_id)
    if dealer.status != 'pending':
        messages.warning(request, 'This dealer request is no longer pending.')
        return redirect('dealers:pending_requests')

    # Region check: allow if area/district/division matches
    allowed = False
    try:
        if sales_officer.area and dealer.area and sales_officer.area.strip().lower() == dealer.area.strip().lower():
            allowed = True
        elif sales_officer.district and dealer.district and sales_officer.district.strip().lower() == dealer.district.strip().lower():
            allowed = True
        elif sales_officer.division and dealer.division and sales_officer.division.strip().lower() == dealer.division.strip().lower():
            allowed = True
    except Exception:
        allowed = False

    if not allowed:
        messages.error(request, 'You are not authorized to recommend this dealer — not in your region.')
        return redirect('dealers:pending_requests')

    # Do NOT change dealer.status here. Instead, send a notification to admins for final approval.
    subject = f"Regional recommendation: Dealer {dealer.name}"
    body = (
        f"Sales Officer {sales_officer.name} ({sales_officer.area}/{sales_officer.district}/{sales_officer.division}) "
        f"has recommended dealership {dealer.name} ({dealer.owner_name}) for approval.\n"
        f"Dealer email: {dealer.email}\nPhone: {dealer.phone}\nRequested region: {dealer.area}/{dealer.district}/{dealer.division}\n"
        f"Please review and approve in admin panel: /admin/dealers/dealer/"
    )

    # Notify admins via notify_admins helper
    notify_admins(subject, body, url='')

    # Create an in-app notification for admins if model available
    try:
        admins = User.objects.filter(is_staff=True, is_active=True)
        for admin in admins:
            Notification.objects.create(recipient=admin, title='Regional dealer recommendation', message=f'{sales_officer.name} recommended {dealer.name}.')
    except Exception:
        pass

    # Also notify the dealer (if there is a user account) that a seller recommended them to admin
    try:
        if dealer.user:
            Notification.objects.create(recipient=dealer.user, title='Dealer recommended', message=f'Your dealer request was recommended by {sales_officer.name}; admin will review it shortly.')
    except Exception:
        pass

    messages.success(request, f'You recommended {dealer.name} to admin for approval. Admin will review and approve the dealership.')
    return redirect('dealers:pending_requests')
