from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from rest_framework.authtoken.models import Token
from .models import SalesOfficer
from dealers.models import Dealer
from accounts.models import Profile
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Count, Q
from products.models import ProductPackage
from orders.models import Order
from accounts.bd_locations import (
    BD_DIVISION_DISTRICTS,
    COMMON_AREAS_30,
    district_belongs_to_division,
    normalize_text,
)



def _seller_signup_context(form, selected_division='' , selected_district='' , selected_area='' , selected_dealer_id='' ):
    dealers = Dealer.objects.filter(status='approved').order_by('name')
    dealers_payload = [
        {
            'id': dealer.id,
            'name': dealer.name,
            'division': normalize_text(dealer.division),
            'district': normalize_text(dealer.district),
            'area': normalize_text(dealer.area),
        }
        for dealer in dealers
    ]
    return {
        'form': form,
        'dealers': dealers,
        'dealers_payload': dealers_payload,
        'division_districts': BD_DIVISION_DISTRICTS,
        'areas': COMMON_AREAS_30,
        'selected_division': selected_division,
        'selected_district': selected_district,
        'selected_area': selected_area,
        'selected_dealer_id': str(selected_dealer_id or ''),
    }

def home(request):
    """Homepage - ???? ????"""
    return render(request, 'home.html')


def seller_signup(request):
    """Seller Signup - Seller account request."""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        name = normalize_text(request.POST.get('name'))
        phone = normalize_text(request.POST.get('phone'))
        area = normalize_text(request.POST.get('area'))
        division = normalize_text(request.POST.get('division'))
        district = normalize_text(request.POST.get('district'))
        address = normalize_text(request.POST.get('address'))
        dealer_id = normalize_text(request.POST.get('dealer_id'))
        photo = request.FILES.get('photo')

        if not name or not phone or not division or not district or not area or not address:
            messages.error(request, 'Please fill all required fields including Division, District, and Area.')
            return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

        if not district_belongs_to_division(division, district):
            messages.error(request, 'Selected district does not match the selected division.')
            return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

        if area not in COMMON_AREAS_30:
            messages.error(request, 'Please select a valid area from the list.')
            return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data.get('username')
            user.first_name = name
            user.save()
            try:
                Profile.objects.get_or_create(user=user, defaults={'role': 'seller'})
            except Exception:
                pass

            dealer = None
            if dealer_id:
                try:
                    dealer = Dealer.objects.get(id=dealer_id, status='approved')
                except Dealer.DoesNotExist:
                    messages.error(request, 'Selected dealer not found or not approved.')
                    return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

                same_region = (
                    normalize_text(dealer.division).lower() == division.lower()
                    and normalize_text(dealer.district).lower() == district.lower()
                    and normalize_text(dealer.area).lower() == area.lower()
                )
                if not same_region:
                    messages.error(request, 'Selected dealer is not in your exact region (Division, District, Area). Please choose a matching dealer.')
                    return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

            sales_officer = SalesOfficer.objects.create(
                user=user,
                dealer=dealer,
                name=name,
                employee_id=f'SO-{user.id:04d}',
                phone=phone,
                email=user.email,
                address=address,
                division=division,
                district=district,
                area=area,
                photo=photo,
                is_active=False
            )

            token, created = Token.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, 'Signup successful! Your seller request is pending dealer approval.')
            return render(request, 'sellers/signup_submitted.html', {
                'token': token.key,
                'sales_officer': sales_officer,
                'user': user,
            })

        return render(request, 'sellers/signup.html', _seller_signup_context(form, division, district, area, dealer_id))

    form = UserCreationForm()
    return render(request, 'sellers/signup.html', _seller_signup_context(form))

@login_required
def seller_dashboard(request):
    """Seller dashboard (minimal implementation)."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Seller dashboard is available only for seller accounts.', status=403)

    # Orders and shops with counts
    all_orders = sales_officer.orders.all()
    orders = all_orders.order_by('-order_date')[:10]

    # annotate shops with total and pending order counts
    try:
        shops = sales_officer.shops.annotate(
            total_orders=Count('orders'),
            pending_orders=Count('orders', filter=Q(orders__status='pending'))
        ).order_by('-created_at')
    except Exception:
        shops = sales_officer.shops.order_by('-created_at')[:10]

    stats = {
        'total_orders': all_orders.count(),
        'pending_orders': all_orders.filter(status='pending').count(),
        'confirmed_orders': all_orders.filter(status='confirmed').count(),
        'delivered_orders': all_orders.filter(status='delivered').count(),
        'active_shops': sales_officer.shops.count(),
        'approved_status': getattr(sales_officer, 'is_active', False),
    }

    # Include create-shop form in dashboard if seller has an approved dealer
    from orders.forms import ShopForm
    shop_form = None
    dealer_ok = False
    if getattr(sales_officer, 'dealer', None) and getattr(sales_officer.dealer, 'status', '') == 'approved':
        dealer_ok = True
        shop_form = ShopForm()

    return render(request, 'sellers/dashboard.html', {
        'sales_officer': sales_officer,
        'orders': orders,
        'shops': shops,
        'stats': stats,
        'shop_form': shop_form,
        'dealer_ok': dealer_ok,
    })


@login_required
def create_shop(request):
    """Seller can create a Shop under their dealer."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer or not sales_officer.is_active:
        return HttpResponse('Only active sellers can create shops.', status=403)

    if request.method == 'POST':
        # Use ModelForm for validation
        from orders.forms import ShopForm
        form = ShopForm(request.POST, sales_officer=sales_officer)

        # Block shop creation if seller has no approved dealer
        if not getattr(sales_officer, 'dealer', None) or getattr(sales_officer.dealer, 'status', '') != 'approved':
            messages.error(request, 'Cannot create shop because your dealer is not assigned or not approved yet. Contact admin.')
            return redirect('sellers:dashboard')

        if form.is_valid():
            shop = form.save(commit=False)
            shop.sales_officer = sales_officer
            shop.dealer = sales_officer.dealer
            shop.save()
            messages.success(request, f'Shop "{shop.name}" created successfully.')
            return redirect('sellers:shops')
        else:
            # if invalid, render dashboard with form errors
            shops = sales_officer.shops.annotate(total_orders=Count('orders'), pending_orders=Count('orders', filter=Q(orders__status="pending"))).order_by('-created_at')
            all_orders = sales_officer.orders.all()
            stats = {
                'total_orders': all_orders.count(),
                'pending_orders': all_orders.filter(status='pending').count(),
                'confirmed_orders': all_orders.filter(status='confirmed').count(),
                'delivered_orders': all_orders.filter(status='delivered').count(),
                'active_shops': sales_officer.shops.count(),
                'approved_status': getattr(sales_officer, 'is_active', False),
            }
            return render(request, 'sellers/dashboard.html', {
                'sales_officer': sales_officer,
                'orders': all_orders.order_by('-order_date')[:10],
                'shops': shops,
                'stats': stats,
                'shop_form': form,
                'dealer_ok': True,
            })

    return redirect('sellers:dashboard')


@login_required
def product_list(request):
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Seller product list is available only for seller accounts.', status=403)

    # show only product packages available (active) - dealer-specific filtering will be applied in product_order
    products = ProductPackage.objects.filter(is_active=True).select_related('product').order_by('product__name', 'size')
    return render(request, 'sellers/product_list.html', {
        'sales_officer': sales_officer,
        'products': products,
    })


@login_required
def product_order(request, product_id):
    """Create an order for a specific product package (product_id = ProductPackage.pk) by a seller."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer or not sales_officer.is_active:
        return HttpResponse('Only active sellers can create orders.', status=403)

    product = get_object_or_404(ProductPackage.objects.select_related('product'), pk=product_id, is_active=True)
    dealer = sales_officer.dealer
    if not dealer:
        return HttpResponse('Seller does not belong to a dealer.', status=403)

    from orders.forms import SellerOrderForm
    if request.method == 'POST':
        form = SellerOrderForm(request.POST, sales_officer=sales_officer)
        if form.is_valid():
            shop = form.cleaned_data['shop']
            quantity = form.cleaned_data['carton_quantity']
            if quantity < product.min_cartons:
                form.add_error('carton_quantity', f'Minimum order is {product.min_cartons} cartons.')
            else:
                # create order
                from orders.models import Order, OrderItem
                from django.utils import timezone
                order_number = f"ORD{timezone.now().strftime('%Y%m%d%H%M%S')}{sales_officer.id:03d}"
                total_amount = quantity * float(product.price_per_carton)
                order = Order.objects.create(
                    order_number=order_number,
                    shop=shop,
                    sales_officer=sales_officer,
                    dealer=dealer,
                    created_by=request.user,
                    total_amount=total_amount,
                    amount_paid=0,
                    status='pending',
                    payment_status='pending',
                )
                OrderItem.objects.create(
                    order=order,
                    product_package=product,
                    carton_quantity=quantity,
                    price_per_carton=product.price_per_carton,
                    total_price=quantity * product.price_per_carton,
                )
                messages.success(request, f'Order {order.order_number} created successfully.')
                return redirect('sellers:product_list')
    else:
        form = SellerOrderForm(sales_officer=sales_officer)

    return render(request, 'orders/seller_order_form.html', {
        'form': form,
        'product': product,
        'dealer': dealer,
    })


@login_required
def product_request(request, product_id):
    """Allow a seller to request an admin-approved product package (creates a ProductRequest tied to seller's dealer)."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer or not sales_officer.is_active:
        return HttpResponse('Only active sellers can request products.', status=403)

    pkg = get_object_or_404(ProductPackage, pk=product_id, is_active=True)

    from dealers.forms import ProductRequestForm
    from dealers.models import ProductRequest

    if not getattr(sales_officer, 'dealer', None):
        return HttpResponse('Seller has no assigned dealer to request products for.', status=403)

    dealer = sales_officer.dealer

    if request.method == 'POST':
        form = ProductRequestForm(request.POST)
        if form.is_valid():
            pr = form.save(commit=False)
            pr.dealer = dealer
            # record who requested it when a seller submits
            sales_officer = getattr(request.user, 'salesofficer', None)
            if sales_officer:
                pr.sales_officer = sales_officer
            pr.save()
            messages.success(request, 'Product request submitted to your dealer.')
            return redirect('sellers:product_list')
    else:
        initial = {'product_package': pkg.pk}
        form = ProductRequestForm(initial=initial)

    return render(request, 'dealers/product_request_form.html', {
        'form': form,
        'product': pkg,
        'dealer': dealer,
    })


@login_required
def shop_orders(request, shop_id):
    """List orders for a specific shop belonging to the logged-in seller."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Only sellers can view shop orders.', status=403)

    from orders.models import Shop
    shop = get_object_or_404(Shop, pk=shop_id, sales_officer=sales_officer)
    orders = shop.orders.order_by('-order_date')
    return render(request, 'sellers/shop_orders.html', {
        'sales_officer': sales_officer,
        'shop': shop,
        'orders': orders,
    })


# ---------------------------------------------------------------------------
# Dealer Requests & Fulfillment (for Sellers)
# Sellers should be able to view ProductRequest entries created by their Dealer
# and mark them fulfilled (which will update dealer stock).
# ---------------------------------------------------------------------------

@login_required
def dealer_requests(request):
    """Show pending ProductRequest entries from the seller's dealer."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Only sellers can view dealer requests.', status=403)

    dealer = getattr(sales_officer, 'dealer', None)
    if not dealer:
        messages.info(request, 'No dealer assigned to your account.')
        dealer_requests = []
    else:
        from dealers.models import ProductRequest
        dealer_requests = ProductRequest.objects.filter(dealer=dealer, status='pending').select_related('product_package').order_by('created_at')

    return render(request, 'sellers/dealer_requests.html', {
        'sales_officer': sales_officer,
        'dealer': dealer,
        'dealer_requests': dealer_requests,
    })


@login_required
def fulfill_request(request, pr_id):
    """Mark a ProductRequest as fulfilled by seller and update dealer stock."""
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer or not sales_officer.is_active:
        return HttpResponse('Only active sellers can fulfill requests.', status=403)

    from dealers.models import ProductRequest
    from stock.models import Warehouse, StockEntry, StockTransaction

    pr = get_object_or_404(ProductRequest, pk=pr_id)
    if pr.dealer != getattr(sales_officer, 'dealer', None):
        return HttpResponse('Not authorized to fulfill this request.', status=403)

    if request.method == 'POST':
        # Choose a warehouse to record the stock update; fallback to any available warehouse.
        warehouse = Warehouse.objects.first()
        if not warehouse:
            messages.error(request, 'No warehouse configured. Please ask admin to create a Warehouse.')
            return redirect('sellers:dealer_requests')

        stock_entry, created = StockEntry.objects.get_or_create(
            package=pr.product_package,
            dealer=pr.dealer,
            warehouse=warehouse,
            defaults={'quantity_cartons': 0}
        )
        stock_entry.quantity_cartons = (stock_entry.quantity_cartons or 0) + (pr.requested_cartons or 0)
        stock_entry.save()

        StockTransaction.objects.create(
            stock_entry=stock_entry,
            transaction_type='in',
            quantity_cartons=pr.requested_cartons,
            remarks=f'Fulfilled by seller {sales_officer.name or sales_officer.id}'
        )

        pr.status = 'approved'
        pr.save()
        messages.success(request, f'Request #{pr.id} fulfilled and dealer stock updated.')
        return redirect('sellers:dealer_requests')

    return render(request, 'sellers/confirm_fulfill.html', {
        'pr': pr,
        'sales_officer': sales_officer,
    })


def signup_submitted(request):
    """Signup Success Page"""
    token = None
    sales_officer = None
    
    if request.user.is_authenticated:
        try:
            token = Token.objects.get(user=request.user).key
            sales_officer = SalesOfficer.objects.get(user=request.user)
        except (Token.DoesNotExist, SalesOfficer.DoesNotExist):
            pass
    
    return render(request, 'sellers/signup_submitted.html', {
        'token': token,
        'sales_officer': sales_officer,
        'user': request.user if request.user.is_authenticated else None,
    })



