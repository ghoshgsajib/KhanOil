# dealers/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q, F, DecimalField, ExpressionWrapper
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta
from django.http import JsonResponse, HttpResponseForbidden
from django.urls import reverse
from django.conf import settings
import os

from .models import Dealer, ProductRequest
from sales_officers.models import SalesOfficer
from orders.models import Order, Shop, OrderItem
from products.models import Category, Product, ProductPackage
from stock.models import StockEntry, StockTransaction
from inventory.models import Invoice
from inventory.invoice_service import InvoiceGenerator
from django.contrib.auth.models import User
from accounts.models import Profile


def _is_admin_user(user):
    """Return True for admin accounts, including role-based admin profiles."""
    if not user or not user.is_active:
        return False
    profile = getattr(user, 'profile', None)
    role = getattr(profile, 'role', None)
    return bool(user.is_superuser or user.is_staff or role == 'admin')


def _get_product_image_url(product):
    image = getattr(product, 'image', None)
    if image and getattr(image, 'name', None):
        image_path = os.path.join(settings.MEDIA_ROOT, image.name)
        if os.path.exists(image_path) and os.path.getsize(image_path) > 1024:
            return image.url

    return ''


@login_required
def dealer_dashboard(request):
    """Dealer Dashboard - শুধুমাত্র Dealer এর জন্য
    Adds simple revenue & profit summary (computed from delivered orders and package cost_price_per_carton).
    """
    profile = getattr(request.user, 'profile', None)
    if not profile or profile.role != 'dealer':
        messages.error(request, 'This dashboard is only available to dealers.')
        return HttpResponseForbidden('This dashboard is only available to dealers.')

    from decimal import Decimal

    # Check if user is Dealer (linked by user). If not, try to auto-link by email.
    dealer = getattr(request.user, 'dealer', None)
    if not dealer:
        # Attempt to find an APPROVED Dealer record with the same email and link it to this user
        try:
            dealer = Dealer.objects.get(email__iexact=request.user.email, status='approved')
            dealer.user = request.user
            dealer.save()
            # ensure user's profile role is dealer
            try:
                profile = getattr(request.user, 'profile')
                profile.role = 'dealer'
                profile.save()
            except Exception:
                pass
            messages.info(request, 'Dealer record linked to your account automatically.')
        except Dealer.DoesNotExist:
            messages.error(request, 'You are not a Dealer! Please submit a dealer request or contact admin.')
            return redirect('home')
    
    # Statistics
    total_shops = Shop.objects.filter(dealer=dealer).count()
    total_orders = Order.objects.filter(dealer=dealer).count()
    pending_orders = Order.objects.filter(dealer=dealer, status='pending').count()
    confirmed_orders = Order.objects.filter(dealer=dealer, status='confirmed').count()

    stock_entries = StockEntry.objects.filter(dealer=dealer)
    stock_in = StockTransaction.objects.filter(stock_entry__dealer=dealer, transaction_type='in').aggregate(total=Sum('quantity_cartons'))['total'] or 0
    stock_out = StockTransaction.objects.filter(stock_entry__dealer=dealer, transaction_type='out').aggregate(total=Sum('quantity_cartons'))['total'] or 0
    pending_stock = ProductRequest.objects.filter(dealer=dealer, status='pending').aggregate(total=Sum('requested_cartons'))['total'] or 0
    pending_request_count = ProductRequest.objects.filter(dealer=dealer, status='pending').count()
    current_stock = stock_entries.aggregate(total=Sum('quantity_cartons'))['total'] or 0
    
    # Due Amount (Payment not completed)
    due_amount = Order.objects.filter(
        dealer=dealer,
        payment_status='pending'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Recent Orders
    recent_orders = Order.objects.filter(dealer=dealer).order_by('-order_date')[:10]
    
    # Revenue & Profit (from delivered orders)
    delivered_orders = Order.objects.filter(dealer=dealer, status='delivered')
    total_revenue = delivered_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    total_profit = Decimal('0')
    for o in delivered_orders:
        for item in o.items.all():
            cost = (item.product_package.cost_price_per_carton or Decimal('0')) * item.carton_quantity
            revenue = item.total_price or Decimal('0')
            try:
                total_profit += (revenue - cost)
            except Exception:
                pass

    # All Shops under this dealer
    shops = Shop.objects.filter(dealer=dealer)
    
    # Sales Officers under this dealer
    sales_officers = SalesOfficer.objects.filter(dealer=dealer, is_active=True)
    
    # Sales Officer Performance
    for so in sales_officers:
        so.order_count = Order.objects.filter(sales_officer=so).count()
        so.total_sales = Order.objects.filter(
            sales_officer=so,
            status='delivered'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Pending seller requests in dealer's region (no dealer assigned yet)
    from django.db.models import Q
    pending_sellers = SalesOfficer.objects.filter(dealer__isnull=True, is_active=False)
    if dealer.area_id:
        pending_sellers = pending_sellers.filter(Q(area=dealer.area) | Q(district=dealer.district) | Q(division=dealer.division))
    elif dealer.district_id:
        pending_sellers = pending_sellers.filter(Q(district=dealer.district) | Q(division=dealer.division))
    else:
        pending_sellers = pending_sellers.filter(division=dealer.division)

    # Product list with per-package stock for this dealer (for quick dashboard view)
    import os
    from django.conf import settings

    product_data = []
    products = Product.objects.filter(is_active=True).prefetch_related('packages')
    for product in products:
        pkgs = []
        for p in product.packages.filter(is_active=True):
            stock_agg = StockEntry.objects.filter(package=p, dealer=dealer).aggregate(total=Sum('quantity_cartons'))
            stock_qty = stock_agg.get('total') or 0
            # include stock helper fields for badges used in template (safe defaults)
            pkgs.append({
                'package': p,
                'stock_qty': stock_qty,
                'price': p.price_per_carton,
                'cost': p.cost_price_per_carton,
                'stock_in': 0,
                'stock_out': 0,
                'pending_stock': 0,
                'current_stock': stock_qty,
            })

        # Determine best image to show: prefer real product image file larger than 1KB, otherwise use a nicer placeholder
        image_url = None
        try:
            img_field = getattr(product, 'image', None)
            if img_field and getattr(img_field, 'name', None):
                media_path = os.path.join(settings.MEDIA_ROOT, img_field.name)
                if os.path.exists(media_path) and os.path.getsize(media_path) > 1024:
                    image_url = img_field.url
        except Exception:
            image_url = None

        if not image_url:
            # fallback to a default placeholder (use company logo or static placeholder if available)
            # prefer company logo in media if present
            default_logo = os.path.join(settings.MEDIA_ROOT, 'products', 'images', 'company_LOGO.jpeg')
            if os.path.exists(default_logo):
                image_url = '/media/products/images/company_LOGO.jpeg'
            else:
                image_url = '/static/img/product-placeholder.png'

        product_data.append({'product': product, 'packages': pkgs, 'image_url': image_url})

    # Orders grouped by status for quick actions
    orders_by_status = {
        'pending': Order.objects.filter(dealer=dealer, status='pending').order_by('-order_date')[:20],
        'confirmed': Order.objects.filter(dealer=dealer, status='confirmed').order_by('-order_date')[:20],
        'processing': Order.objects.filter(dealer=dealer, status='processing').order_by('-order_date')[:20],
        'loaded': Order.objects.filter(dealer=dealer, status='loaded').order_by('-order_date')[:20],
        'delivered': Order.objects.filter(dealer=dealer, status='delivered').order_by('-order_date')[:20],
    }

    # Simple invoices list (treat confirmed/delivered orders as invoices for now)
    invoices = Order.objects.filter(dealer=dealer, status__in=['confirmed', 'delivered']).order_by('-order_date')[:50]
    invoice_qs = Invoice.objects.filter(dealer=dealer)
    seller_invoice_qs = invoice_qs.filter(invoice_type='seller_order')
    admin_invoice_qs = invoice_qs.filter(invoice_type='dealer_stock')
    payment_in_total = seller_invoice_qs.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    payment_in_due = (seller_invoice_qs.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')) - payment_in_total
    payment_out_total = admin_invoice_qs.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    payment_out_due = (admin_invoice_qs.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')) - payment_out_total

    context = {
        'dealer': dealer,
        'stats': {
            'total_shops': total_shops,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'confirmed_orders': confirmed_orders,
            'stock_in': stock_in,
            'stock_out': stock_out,
            'pending_stock': pending_stock,
            'pending_request_count': pending_request_count,
            'current_stock': current_stock,
            'due_amount': due_amount,
            'total_revenue': total_revenue,
            'total_profit': total_profit,
            'payment_in_total': payment_in_total,
            'payment_in_due': payment_in_due,
            'payment_out_total': payment_out_total,
            'payment_out_due': payment_out_due,
        },
        'shops': shops,
        'orders': recent_orders,
        'sales_officers': sales_officers,
        'pending_sellers': pending_sellers,
        'product_data': product_data,
        'orders_by_status': orders_by_status,
        'invoices': invoices,
    }

    return render(request, 'dealers/dashboard.html', context)


@login_required
def admin_dashboard(request):
    """Admin view: show global dealer/seller/order summaries."""
    user = request.user
    if not _is_admin_user(user):
        messages.error(request, 'Admin dashboard is for admin users only.')
        return redirect('home')

    total_dealers = Dealer.objects.count()
    total_sellers = SalesOfficer.objects.count()
    total_shops = Shop.objects.count()
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()

    today = timezone.localdate()
    weekly_start = today - timedelta(days=6)
    month_start = today.replace(day=1)
    active_order_statuses = ['confirmed', 'processing', 'loaded', 'delivered']

    # 7-day operational report for admin
    weekly_invoice_scope = Invoice.objects.filter(issue_date__gte=weekly_start, issue_date__lte=today)
    weekly_dealer_invoice_scope = weekly_invoice_scope.filter(invoice_type='seller_order')
    weekly_admin_invoice_scope = weekly_invoice_scope.filter(invoice_type='dealer_stock')

    weekly_dealer_sales = weekly_dealer_invoice_scope.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    weekly_dealer_paid = weekly_dealer_invoice_scope.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    weekly_dealer_due = weekly_dealer_sales - weekly_dealer_paid
    weekly_admin_sales = weekly_admin_invoice_scope.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    weekly_admin_paid = weekly_admin_invoice_scope.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    weekly_admin_due = weekly_admin_sales - weekly_admin_paid

    weekly_series = []
    for day_offset in range(7):
        day = weekly_start + timedelta(days=day_offset)
        daily_scope = weekly_invoice_scope.filter(issue_date=day)
        daily_dealer_sales = daily_scope.filter(invoice_type='seller_order').aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        daily_admin_sales = daily_scope.filter(invoice_type='dealer_stock').aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        weekly_series.append({
            'day_label': day.strftime('%d %b'),
            'dealer_sales': daily_dealer_sales,
            'admin_sales': daily_admin_sales,
        })

    # Monthly financial report
    monthly_orders = Order.objects.filter(
        status__in=active_order_statuses,
        order_date__date__gte=month_start,
        order_date__date__lte=today,
    )
    monthly_revenue = monthly_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    monthly_collected = monthly_orders.aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
    monthly_due = monthly_revenue - monthly_collected

    monthly_cost_expression = ExpressionWrapper(
        F('carton_quantity') * F('product_package__cost_price_per_carton'),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    monthly_cost = (
        OrderItem.objects.filter(order__in=monthly_orders)
        .aggregate(total=Sum(monthly_cost_expression))['total']
        or Decimal('0')
    )
    monthly_profit = monthly_revenue - monthly_cost

    weekly_dealer_rows = Dealer.objects.annotate(
        weekly_orders=Count('orders', filter=Q(orders__order_date__date__gte=weekly_start, orders__order_date__date__lte=today)),
        weekly_sales=Sum('orders__total_amount', filter=Q(orders__order_date__date__gte=weekly_start, orders__order_date__date__lte=today)),
    ).order_by('-weekly_sales', '-weekly_orders', 'name')[:10]

    weekly_seller_rows = SalesOfficer.objects.select_related('dealer').annotate(
        weekly_orders=Count('orders', filter=Q(orders__order_date__date__gte=weekly_start, orders__order_date__date__lte=today)),
        weekly_sales=Sum('orders__total_amount', filter=Q(orders__order_date__date__gte=weekly_start, orders__order_date__date__lte=today)),
    ).order_by('-weekly_sales', '-weekly_orders', 'name')[:10]

    # Top dealers by total orders and total shops
    dealers_with_stats = Dealer.objects.annotate(
        dealer_orders=Count('orders', distinct=True),
        dealer_shops=Count('shops', distinct=True),
    ).order_by('-dealer_orders', 'name')[:20]

    context = {
        'stats': {
            'total_dealers': total_dealers,
            'total_sellers': total_sellers,
            'total_shops': total_shops,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
        },
        'dealers': dealers_with_stats,
        'weekly': {
            'start': weekly_start,
            'end': today,
            'dealer_sales': weekly_dealer_sales,
            'dealer_due': weekly_dealer_due,
            'admin_sales': weekly_admin_sales,
            'admin_due': weekly_admin_due,
            'series': weekly_series,
        },
        'monthly': {
            'start': month_start,
            'end': today,
            'revenue': monthly_revenue,
            'collected': monthly_collected,
            'due': monthly_due,
            'cost': monthly_cost,
            'profit': monthly_profit,
        },
        'weekly_dealer_rows': weekly_dealer_rows,
        'weekly_seller_rows': weekly_seller_rows,
    }
    return render(request, 'dealers/admin_dashboard.html', context)


def _get_dealer_for_request(request):
    """Helper: return Dealer linked to request.user or try to auto-link by email. Returns tuple (dealer, redirect_response_or_None)."""
    dealer = getattr(request.user, 'dealer', None)
    if dealer:
        return dealer, None
    try:
        dealer = Dealer.objects.get(email__iexact=request.user.email, status='approved')
        dealer.user = request.user
        dealer.save()
        # ensure user's profile role is dealer
        try:
            profile = getattr(request.user, 'profile')
            profile.role = 'dealer'
            profile.save()
        except Exception:
            pass
        messages.info(request, 'Dealer record linked to your account automatically.')
        return dealer, None
    except Dealer.DoesNotExist:
        messages.error(request, 'You are not a Dealer! Please submit a dealer request or contact admin.')
        return None, redirect('home')


@login_required
def dealer_products(request):
    """Dealer Product List - Image + Price সহ. Includes per-package stock for this dealer and cost info when available."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    selected_category = request.GET.get('category', 'all')
    products = Product.objects.filter(is_active=True).select_related('category')
    if selected_category and selected_category.lower() != 'all':
        products = products.filter(category__code=Category.normalize_code(selected_category))

    category_tabs = [
        {'slug': 'all', 'label': 'ALL'},
        {'slug': 'chal', 'label': '🍚 CHAL'},
        {'slug': 'dal', 'label': '🫘 DAL'},
        {'slug': 'oil', 'label': '🛢️ OIL'},
        {'slug': 'others', 'label': '📦 OTHERS'},
    ]

    product_data = []
    for product in products:
        packages = ProductPackage.objects.filter(product=product, is_active=True)
        pkgs = []
        for p in packages:
            stock_agg = StockEntry.objects.filter(package=p, dealer=dealer).aggregate(total=Sum('quantity_cartons'))
            stock_qty = stock_agg.get('total') or 0
            stock_in = StockTransaction.objects.filter(stock_entry__package=p, stock_entry__dealer=dealer, transaction_type='in').aggregate(total=Sum('quantity_cartons'))['total'] or 0
            stock_out = StockTransaction.objects.filter(stock_entry__package=p, stock_entry__dealer=dealer, transaction_type='out').aggregate(total=Sum('quantity_cartons'))['total'] or 0
            pending_stock = ProductRequest.objects.filter(dealer=dealer, product_package=p, status='pending').aggregate(total=Sum('requested_cartons'))['total'] or 0
            p.display_price = p.get_price_for_role('dealer')
            p.price_label = 'Dealer Price'
            individual_price = p.get_unit_price_for_role('dealer')
            carton_price = p.get_price_for_role('dealer')
            pkgs.append({
                'package': p,
                'stock_qty': stock_qty,
                'total_units': stock_qty * p.bottles_per_carton,
                'total_value': stock_qty * carton_price,
                'stock_in': stock_in,
                'stock_out': stock_out,
                'pending_stock': pending_stock,
                'current_stock': stock_qty,
                'individual_price': individual_price,
                'price': carton_price,
                'cost': p.cost_price_per_carton,
            })
        product_data.append({
            'product': product,
            'packages': pkgs,
            'image_url': _get_product_image_url(product),
        })

    # fetch pending product requests created by sellers for quick receive actions
    pending_seller_requests = ProductRequest.objects.filter(
        dealer=dealer,
        sales_officer__isnull=False,
        status='pending'
    ).select_related('sales_officer', 'product_package').order_by('created_at')

    context = {
        'dealer': dealer,
        'product_data': product_data,
        'pending_seller_requests': pending_seller_requests,
        'category_tabs': category_tabs,
        'selected_category': selected_category,
    }

    return render(request, 'dealers/products.html', context)


@login_required
def dealer_product_detail(request, package_id):
    """Show details for a ProductPackage (dealer view)."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    pkg = get_object_or_404(ProductPackage, id=package_id, is_active=True)

    # stock for this dealer
    stock_agg = StockEntry.objects.filter(package=pkg, dealer=dealer).aggregate(total=Sum('quantity_cartons'))
    stock_qty = stock_agg.get('total') or 0

    context = {
        'dealer': dealer,
        'product': pkg,
        'stock_qty': stock_qty,
    }
    return render(request, 'dealers/product_detail.html', context)


@login_required
def create_order_from_seller(request, package_id):
    """Dealer can create an order via one of their Sales Officers for a given ProductPackage."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    pkg = get_object_or_404(ProductPackage.objects.select_related('product'), pk=package_id, is_active=True)

    from orders.forms import DealerOrderForm
    from orders.models import Order, OrderItem
    from django.utils import timezone

    if request.method == 'POST':
        form = DealerOrderForm(request.POST, dealer=dealer)
        if form.is_valid():
            sales_officer = form.cleaned_data['sales_officer']
            shop = form.cleaned_data['shop']
            quantity = form.cleaned_data['carton_quantity']

            if quantity < pkg.min_cartons:
                form.add_error('carton_quantity', f'Minimum order is {pkg.min_cartons} cartons.')
            else:
                order_number = f"ORD{timezone.now().strftime('%Y%m%d%H%M%S')}{dealer.id:03d}"
                total_amount = quantity * float(pkg.price_per_carton)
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
                    product_package=pkg,
                    carton_quantity=quantity,
                    price_per_carton=pkg.price_per_carton,
                    total_price=quantity * pkg.price_per_carton,
                )
                messages.success(request, f'Order {order.order_number} created successfully.')
                return redirect('dealers:invoice_detail', order_id=order.id)
    else:
        form = DealerOrderForm(dealer=dealer)

    # If requested as modal, return only the inner form partial so it can be loaded into the modal
    if request.GET.get('modal'):
        return render(request, 'orders/_dealer_order_form_partial.html', {
            'form': form,
            'product': pkg,
            'dealer': dealer,
        })

    return render(request, 'orders/dealer_order_form.html', {
        'form': form,
        'product': pkg,
        'dealer': dealer,
    })


@login_required
def product_request_from_dealer(request, package_id):
    """Allow a dealer to request a ProductPackage from admin (creates a ProductRequest tied to this dealer)."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    pkg = get_object_or_404(ProductPackage, pk=package_id, is_active=True)

    from .forms import ProductRequestForm as DealerProductRequestForm
    from .models import ProductRequest

    if request.method == 'POST':
        form = DealerProductRequestForm(request.POST)
        if form.is_valid():
            pr = form.save(commit=False)
            pr.dealer = dealer
            pr.save()
            messages.success(request, 'Product request submitted to admin.')
            # If AJAX, return JSON so the modal JS can handle it
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Product request submitted.', 'redirect': reverse('dealers:product_list')})
            return redirect('dealers:product_list')
    else:
        form = DealerProductRequestForm(initial={'product_package': pkg.pk})

    # If requested as modal, return a compact partial suitable for loading into the site modal
    if request.GET.get('modal'):
        return render(request, 'dealers/_product_request_partial.html', {
            'form': form,
            'product': pkg,
            'dealer': dealer,
        })

    return render(request, 'dealers/product_request_form.html', {
        'form': form,
        'product': pkg,
        'dealer': dealer,
    })


@login_required
def receive_from_seller(request, package_id):
    """Record stock received by dealer from one of their Sales Officers (creates/updates StockEntry and StockTransaction).
    If a ProductRequest id (pr_id) is provided via GET, prefill the form and mark the ProductRequest approved after recording stock.
    """
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    pkg = get_object_or_404(ProductPackage, pk=package_id, is_active=True)

    from .forms import ReceiveFromSellerForm
    from stock.models import StockEntry, StockTransaction
    from .models import ProductRequest

    pr_id = request.GET.get('pr_id')
    pr = None
    initial = {}
    if pr_id:
        try:
            pr = ProductRequest.objects.select_related('sales_officer').get(pk=pr_id, dealer=dealer)
            if pr.sales_officer:
                initial['sales_officer'] = pr.sales_officer.id
            if pr.requested_cartons:
                initial['quantity_cartons'] = pr.requested_cartons
        except ProductRequest.DoesNotExist:
            pr = None

    if request.method == 'POST':
        form = ReceiveFromSellerForm(request.POST, dealer=dealer)
        if form.is_valid():
            so = form.cleaned_data['sales_officer']
            warehouse = form.cleaned_data['warehouse']
            qty = form.cleaned_data['quantity_cartons']
            remarks = form.cleaned_data['remarks']

            # Find or create stock entry for this package + warehouse + dealer
            stock_entry, created = StockEntry.objects.get_or_create(package=pkg, warehouse=warehouse, dealer=dealer, defaults={'quantity_cartons': 0})
            stock_entry.quantity_cartons = (stock_entry.quantity_cartons or 0) + qty
            stock_entry.save()

            # Record transaction
            trans_remarks = f'Received from {so.name}. {remarks or ""}'
            StockTransaction.objects.create(
                stock_entry=stock_entry,
                transaction_type='in',
                quantity_cartons=qty,
                remarks=trans_remarks
            )

            # If an order was provided, mark it delivered (simple reconciliation)
            order = form.cleaned_data.get('order')
            if order:
                try:
                    order.status = 'delivered'
                    order.save()
                    trans_remarks = f'Order {order.order_number} reconciled. ' + trans_remarks
                except Exception:
                    pass

            # If this receive corresponds to a ProductRequest, mark it approved
            if pr:
                try:
                    pr.status = 'approved'
                    pr.save()
                except Exception:
                    pass

            messages.success(request, f'Recorded {qty} cartons received from {so.name}.')
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Stock recorded.', 'redirect': reverse('dealers:product_list')})
            return redirect('dealers:product_list')
    else:
        form = ReceiveFromSellerForm(dealer=dealer, initial=initial)

    if request.GET.get('modal'):
        return render(request, 'dealers/_receive_from_seller_partial.html', {
            'form': form,
            'product': pkg,
            'dealer': dealer,
        })

    return render(request, 'dealers/receive_from_seller.html', {
        'form': form,
        'product': pkg,
        'dealer': dealer,
    })


@login_required
def dealer_sales_officers(request):
    """Dealer এর Sales Officers দেখাবে"""
    
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp
    
    sales_officers = SalesOfficer.objects.filter(dealer=dealer, is_active=True)
    
    # Performance data
    for so in sales_officers:
        so.total_orders = Order.objects.filter(sales_officer=so).count()
        so.total_sales = Order.objects.filter(
            sales_officer=so,
            status='delivered'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        so.pending_orders = Order.objects.filter(
            sales_officer=so,
            status='pending'
        ).count()
    
    context = {
        'dealer': dealer,
        'sellers': sales_officers,  # template expects 'sellers'
    }
    
    return render(request, 'dealers/seller_list.html', context)


@login_required
def seller_orders(request, seller_id):
    """Show orders and activity for a specific SalesOfficer (seller) under this dealer."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    seller = get_object_or_404(SalesOfficer, id=seller_id)
    # security: ensure seller belongs to this dealer
    if seller.dealer_id != dealer.id:
        messages.error(request, 'You are not authorized to view this seller.')
        return redirect('dealers:sales_officers')

    orders = Order.objects.filter(sales_officer=seller).order_by('-order_date')

    # Summaries
    total_orders = orders.count()
    delivered_revenue = orders.filter(status='delivered').aggregate(total=Sum('total_amount'))['total'] or 0
    pending_orders = orders.filter(status='pending').count()

    context = {
        'dealer': dealer,
        'seller': seller,
        'orders': orders,
        'total_orders': total_orders,
        'delivered_revenue': delivered_revenue,
        'pending_orders': pending_orders,
    }
    return render(request, 'dealers/seller_orders.html', context)


@login_required
def seller_detail(request, seller_id):
    """Seller profile & activity overview for dealer."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    seller = get_object_or_404(SalesOfficer, id=seller_id)
    if seller.dealer_id != dealer.id:
        messages.error(request, 'You are not authorized to view this seller.')
        return redirect('dealers:sales_officers')

    shops = seller.shops.all()
    orders = Order.objects.filter(sales_officer=seller)

    total_orders = orders.count()
    delivered_revenue = orders.filter(status='delivered').aggregate(total=Sum('total_amount'))['total'] or 0
    pending_orders = orders.filter(status='pending').count()

    # product breakdown for this seller
    from django.db.models import F
    product_sales = OrderItem.objects.filter(order__in=orders).values(product_name=F('product_package__product__name'), package_size=F('product_package__size')).annotate(total_cartons=Sum('carton_quantity'), revenue=Sum('total_price')).order_by('-revenue')[:20]

    # recent activity (orders)
    recent_orders = orders.order_by('-order_date')[:10]

    context = {
        'dealer': dealer,
        'seller': seller,
        'shops': shops,
        'total_orders': total_orders,
        'delivered_revenue': delivered_revenue,
        'pending_orders': pending_orders,
        'product_sales': product_sales,
        'recent_orders': recent_orders,
    }
    return render(request, 'dealers/seller_detail.html', context)


@login_required
def dealer_orders(request):
    """Dealer এর সব Order দেখাবে"""
    
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp
    
    orders = Order.objects.filter(dealer=dealer).order_by('-order_date')
    
    context = {
        'dealer': dealer,
        'orders': orders,
    }
    
    return render(request, 'dealers/orders.html', context)


@login_required
def confirm_order(request, order_id):
    """Dealer Order Confirm করবে"""
    
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    order = get_object_or_404(Order, id=order_id, dealer=dealer)

    if order.status == 'pending':
        order.status = 'confirmed'
        order.save(update_fields=['status', 'updated_at'])

    # notify the seller that their order was confirmed
    try:
        if order.sales_officer and getattr(order.sales_officer, 'user', None):
            create_notification(
                order.sales_officer.user,
                'Order confirmed',
                f'Your order {order.order_number} was confirmed by dealer {dealer.name}.',
                ''
            )
        notify_admins(
            'Order confirmed',
            f'Order {order.order_number} confirmed by dealer {dealer.name}.',
            ''
        )
    except Exception:
        pass

    order_item = order.items.select_related('product_package__product').first()
    if order_item and order_item.product_package and order_item.product_package.product:
        invoice_defaults = {
            'invoice_number': InvoiceGenerator._next_invoice_number(),
            'invoice_type': 'seller_order',
            'dealer': dealer,
            'seller': order.sales_officer,
            'issuer': request.user,
            'product': order_item.product_package.product,
            'quantity': order_item.carton_quantity,
            'unit_price': order_item.price_per_carton,
            'subtotal': order_item.total_price,
            'discount': Decimal('0.00'),
            'tax_rate': Decimal('0.00'),
            'tax_amount': Decimal('0.00'),
            'total_amount': order.total_amount,
            'payment_status': 'unpaid',
            'amount_paid': Decimal('0.00'),
            'issue_date': timezone.now().date(),
            'due_date': timezone.now().date() + timedelta(days=30),
            'notes': f'Auto-created from order {order.order_number}',
        }
        invoice, created = Invoice.objects.get_or_create(source_order=order, defaults=invoice_defaults)
        if created:
            # notify seller about invoice
            try:
                if order.sales_officer and getattr(order.sales_officer, 'user', None):
                    create_notification(
                        order.sales_officer.user,
                        'Invoice created',
                        f'Invoice {invoice.invoice_number} created for your order {order.order_number}.',
                        ''
                    )
            except Exception:
                pass
                messages.success(request, f'Order #{order.order_number} confirmed and invoice created.')
            else:
                messages.success(request, f'Order #{order.order_number} confirmed. Invoice already exists.')
        else:
            messages.success(request, f'Order #{order.order_number} confirmed!')
            messages.warning(request, 'Invoice was not created because order item data is incomplete.')
    else:
        messages.warning(request, 'Order cannot be confirmed!')

    return redirect('dealers:orders')


@login_required
def approve_seller(request, sales_officer_id):
    """Approve/assign a pending SalesOfficer (seller).

    Two modes:
    - Dealer (normal flow): dealer approves sellers in their region only.
    - Admin/staff: can assign a seller to any approved dealer by passing dealer_id (POST or GET).

    Sets SalesOfficer.dealer = dealer, is_active=True and updates user profile.role='seller'.
    """
    # Admin/staff override: allow assigning to a specified dealer
    user = request.user
    is_admin = _is_admin_user(user)

    if is_admin:
        # admin must provide a dealer_id to assign the seller to
        dealer_id = request.POST.get('dealer_id') or request.GET.get('dealer_id')
        if not dealer_id:
            messages.error(request, 'Admin must specify a dealer_id to assign the seller to.')
            return redirect('dealers:admin_dashboard')
        dealer = get_object_or_404(Dealer, id=dealer_id, status='approved')
    else:
        # normal dealer flow — resolve dealer for this request
        dealer, redirect_resp = _get_dealer_for_request(request)
        if redirect_resp:
            return redirect_resp

    so = get_object_or_404(SalesOfficer, id=sales_officer_id)
    # security: only allow approving sellers without a dealer
    if so.dealer is not None:
        messages.warning(request, 'This seller is already assigned to a dealer.')
        # Redirect to appropriate dashboard
        return redirect('dealers:admin_dashboard' if is_admin else 'dealers:dashboard')

    # If this is not an admin override, enforce region check
    if not is_admin:
        allowed = False
        try:
            if dealer.area_id and so.area_id and dealer.area_id == so.area_id:
                allowed = True
            elif dealer.district_id and so.district_id and dealer.district_id == so.district_id:
                allowed = True
            elif dealer.division_id and so.division_id and dealer.division_id == so.division_id:
                allowed = True
        except Exception:
            allowed = False

        if not allowed:
            messages.error(request, 'You are not authorized to approve this seller — not in your region.')
            return redirect('dealers:dashboard')

    # perform approval / assign
    so.dealer = dealer
    so.is_active = True
    so.save()

    # update user's profile role
    try:
        profile = getattr(so.user, 'profile', None)
        if profile:
            profile.role = 'seller'
            profile.save()
    except Exception:
        pass

    # notify seller user
    try:
        if so.user:
            if is_admin:
                messages.success(request, f'{so.name} approved and assigned to dealer {dealer.name} by admin.')
            else:
                messages.success(request, f'{so.name} approved and assigned to your dealership.')
    except Exception:
        pass

    return redirect('dealers:admin_dashboard' if is_admin else 'dealers:dashboard')


@login_required
def reject_seller(request, sales_officer_id):
    """Dealer rejects a pending sales officer request (optional: mark inactive or delete)."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    so = get_object_or_404(SalesOfficer, id=sales_officer_id)
    if so.dealer is not None:
        messages.warning(request, 'Cannot reject — seller already assigned.')
        return redirect('dealers:dashboard')

    # mark as inactive / rejected
    so.is_active = False
    so.save()
    messages.success(request, f'{so.name} has been marked as not approved.')
    return redirect('dealers:dashboard')


@login_required
def reject_order(request, order_id):
    """Dealer Order Reject করবে"""
    
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    order = get_object_or_404(Order, id=order_id, dealer=dealer)

    if order.status == 'pending':
        order.status = 'cancelled'
        order.save()
        messages.success(request, f'Order #{order.order_number} rejected!')
    else:
        messages.warning(request, 'Order cannot be rejected!')

    return redirect('dealers:orders')


@login_required
def invoice_detail(request, order_id):
    """Render a printable invoice for an order (basic invoice using Order & OrderItem)."""
    dealer, redirect_resp = _get_dealer_for_request(request)
    if redirect_resp:
        return redirect_resp

    order = get_object_or_404(Order, id=order_id, dealer=dealer)

    # prepare invoice totals
    items = list(order.items.select_related('product_package__product'))
    total_cartons = sum([it.carton_quantity for it in items])
    subtotal = sum([it.total_price for it in items])
    # compute cost and profit per item using ProductPackage.cost_price_per_carton
    total_cost = 0
    total_profit = 0
    detailed_items = []
    for it in items:
        cost_per_carton = getattr(it.product_package, 'cost_price_per_carton', 0) or 0
        cost_total = cost_per_carton * it.carton_quantity
        profit = float(it.total_price) - float(cost_total)
        total_cost += cost_total
        total_profit += profit
        detailed_items.append({
            'item': it,
            'cost_per_carton': cost_per_carton,
            'cost_total': cost_total,
            'profit': profit,
        })

    tax = subtotal * 0  # placeholder: no tax logic yet
    grand_total = subtotal

    context = {
        'dealer': dealer,
        'order': order,
        'items': detailed_items,
        'total_cartons': total_cartons,
        'subtotal': subtotal,
        'tax': tax,
        'grand_total': grand_total,
        'total_cost': total_cost,
        'total_profit': total_profit,
    }
    return render(request, 'dealers/invoice.html', context)


def dealer_signup(request):
    """Dealer Signup / Request. Creates a Dealer record (status=pending) and a User account."""
    if request.method == 'POST':
        name = request.POST.get('name', '')
        owner_name = request.POST.get('owner_name', '')
        phone = request.POST.get('phone', '')
        email = request.POST.get('email', '')
        address = request.POST.get('address', '')
        division = request.POST.get('division', '')
        district = request.POST.get('district', '')
        area = request.POST.get('area', '')
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        photo = request.FILES.get('photo')

        # basic validation
        if password1 != password2:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'dealers/signup.html')
        if len(password1) < 8:
            messages.error(request, 'Password must be at least 8 characters!')
            return render(request, 'dealers/signup.html')
        if not email:
            messages.error(request, 'Email is required!')
            return render(request, 'dealers/signup.html')

        # Prevent duplicate user
        if User.objects.filter(username=email).exists():
            messages.error(request, 'User with this email already exists! Please login or use a different email.')
            return render(request, 'dealers/signup.html')

        # Create a User account (so the dealer can login and check status)
        user = User.objects.create_user(username=email, email=email, password=password1, first_name=owner_name)
        # create/ensure profile
        try:
            Profile.objects.get_or_create(user=user, defaults={'role': 'dealer'})
        except Exception:
            # non-fatal
            pass

        # Create Dealer request record (not linked to user yet)
        dealer = Dealer.objects.create(
            user=None,
            name=name or email,
            owner_name=owner_name,
            phone=phone,
            email=email,
            address=address,
            division=division,
            district=district,
            area=area,
            photo=photo,
            status='pending',
        )

        messages.success(request, 'Your dealer request has been submitted. Admin will review and approve your dealership shortly.')
        return render(request, 'dealers/signup_submitted.html', {'dealer': dealer})

    # GET
    return render(request, 'dealers/signup.html')

# dealers/views.py - শেষে যোগ করুন

@login_required
def quick_stats(request):
    """Return a small partial (modal) with quick counts for the current user.
    Shows dealer-wide stock & order counts when the user is a Dealer, or seller-specific counts when a SalesOfficer.
    """
    user = request.user
    # Try dealer first
    dealer = getattr(user, 'dealer', None)
    seller = None
    try:
        seller = SalesOfficer.objects.filter(user=user).first()
    except Exception:
        seller = None

    context = {}
    if dealer:
        stock_total = StockEntry.objects.filter(dealer=dealer).aggregate(total=Sum('quantity_cartons'))['total'] or 0
        total_orders = Order.objects.filter(dealer=dealer).count()
        pending_orders = Order.objects.filter(dealer=dealer, status='pending').count()
        confirmed_orders = Order.objects.filter(dealer=dealer, status='confirmed').count()

        # ProductRequest counts (dealer -> admin)
        try:
            from .models import ProductRequest
            pr_total = ProductRequest.objects.filter(dealer=dealer).count()
            pr_pending = ProductRequest.objects.filter(dealer=dealer, status='pending').count()
        except Exception:
            pr_total = 0
            pr_pending = 0

        context.update({
            'role': 'dealer',
            'dealer': dealer,
            'stock_total': stock_total,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'confirmed_orders': confirmed_orders,
            'product_requests_total': pr_total,
            'product_requests_pending': pr_pending,
        })
    elif seller:
        orders_qs = Order.objects.filter(sales_officer=seller)
        total_orders = orders_qs.count()
        pending_orders = orders_qs.filter(status='pending').count()
        delivered = orders_qs.filter(status='delivered').count()
        # total cartons sold
        total_cartons = OrderItem.objects.filter(order__in=orders_qs).aggregate(total=Sum('carton_quantity'))['total'] or 0

        # Seller -> dealer product requests (if model exists with seller field)
        pr_total = 0
        pr_pending = 0
        try:
            from .models import ProductRequest
            pr_total = ProductRequest.objects.filter(sales_officer=seller).count()
            pr_pending = ProductRequest.objects.filter(sales_officer=seller, status='pending').count()
        except Exception:
            pr_total = 0
            pr_pending = 0

        context.update({
            'role': 'seller',
            'seller': seller,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'delivered_orders': delivered,
            'total_cartons': total_cartons,
            'product_requests_total': pr_total,
            'product_requests_pending': pr_pending,
        })
    else:
        # fallback: show general site stats for authenticated users
        total_orders = Order.objects.filter(created_by=user).count()
        context.update({
            'role': 'user',
            'total_orders': total_orders,
        })

    # Render partial suitable for ajax-modal
    return render(request, 'dealers/_quick_stats_partial.html', context)


# ================ API ViewSet ================
# DRF API এর জন্য DealerViewSet

from rest_framework import viewsets, permissions
from .models import Dealer
from .serializers import DealerSerializer
from accounts.permissions import IsAdmin


class DealerViewSet(viewsets.ModelViewSet):
    """
    API ViewSet for Dealer management
    Only Admin can access this
    """
    queryset = Dealer.objects.all()
    serializer_class = DealerSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Dealer.objects.none()
        if hasattr(user, 'profile') and user.profile.role == 'admin':
            return Dealer.objects.all()
        return Dealer.objects.filter(user=user)