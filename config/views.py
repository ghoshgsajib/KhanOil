from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Sum, Q
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.utils.dateparse import parse_date

from accounts.models import Profile, CompanyProfile
from products.forms import ProductForm
from products.models import Category, Product, ProductPackage
from dealers.models import Dealer, ProductRequest
from sales_officers.models import SalesOfficer
from orders.models import Order, Shop
from stock.models import Warehouse, StockEntry, StockTransaction
from inventory.models import Invoice, DealerStockRequest
from inventory.invoice_service import InvoiceGenerator
from notifications.models import Notification, create_notification


def _admin_only(view_func):
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        is_admin = request.user.is_superuser or request.user.is_staff or getattr(getattr(request.user, 'profile', None), 'role', None) == 'admin'
        if not is_admin:
            return HttpResponseForbidden('Admin access required.')
        return view_func(request, *args, **kwargs)
    return wrapped


@login_required
def home(request):
    company = CompanyProfile.get_active()
    return render(request, 'home.html', {'company': company})


def _get_product_by_slug(slug):
    normalized_slug = (slug or '').strip().lower()
    if not normalized_slug:
        return None
    products = Product.objects.filter(is_active=True).select_related('category')
    for product in products:
        candidate = slugify(product.name)
        if candidate == normalized_slug or slugify(product.code) == normalized_slug:
            return product
    return None


def products_catalog(request):
    selected_category = request.GET.get('category', 'all')
    products = Product.objects.filter(is_active=True).select_related('category').order_by('category__name', 'name')
    if selected_category and selected_category.lower() != 'all':
        products = products.filter(category__code=Category.normalize_code(selected_category))

    category_tabs = [
        {'slug': 'all', 'label': 'ALL'},
        {'slug': 'chal', 'label': '🍚 CHAL'},
        {'slug': 'dal', 'label': '🫘 DAL'},
        {'slug': 'oil', 'label': '🛢️ OIL'},
        {'slug': 'others', 'label': '📦 OTHERS'},
    ]

    for product in products:
        product.display_price = product.get_price_for_role('dealer')
        product.price_label = 'Dealer Price'

    context = {
        'products': products,
        'category_tabs': category_tabs,
        'selected_category': selected_category,
        'section_title': 'Products',
        'subtitle': 'Category-based product catalog with dealer and seller pricing.',
    }
    return render(request, 'products/catalog.html', context)


def product_detail(request, slug):
    product = _get_product_by_slug(slug)
    if product is None:
        raise Http404('Product not found.')

    category = product.category
    related_products = Product.objects.filter(category=category, is_active=True).exclude(id=product.id).select_related('category')[:4]

    all_categories = Category.objects.filter(is_active=True).order_by('name')
    packages = ProductPackage.objects.filter(product=product, is_active=True).order_by('size')

    user_role = 'public'
    if request.user.is_authenticated:
        user_role = getattr(getattr(request.user, 'profile', None), 'role', 'public') or 'public'

    package_rows = []
    total_in = total_out = total_pending = total_current = 0
    dealer = Dealer.objects.filter(user=request.user).first() if request.user.is_authenticated else None
    if not dealer and request.user.is_authenticated:
        seller = SalesOfficer.objects.filter(user=request.user).select_related('dealer').first()
        dealer = seller.dealer if seller else None
    for package in packages:
        # Carton and unit prices are calculated from package and product pricing rules
        carton_price_dealer = float(package.get_carton_total_for_role('dealer') or 0)
        carton_price_seller = float(package.get_carton_total_for_role('seller') or 0)
        unit_price_dealer = float(package.get_unit_price_for_role('dealer') or 0)
        unit_price_seller = float(package.get_unit_price_for_role('seller') or 0)

        profit = carton_price_seller - carton_price_dealer if carton_price_seller > carton_price_dealer else 0
        margin = (profit / carton_price_seller * 100) if carton_price_seller > 0 else 0

        if dealer:
            stock_cartons = StockEntry.objects.filter(dealer=dealer, package=package).aggregate(total=Sum('quantity_cartons'))['total'] or 0
        else:
            stock_cartons = int(product.admin_stock_cartons or 0)
        stock_units = int(stock_cartons * package.bottles_per_carton)

        package_rows.append({
            'package': package,
            'carton_price_dealer': carton_price_dealer,
            'carton_price_seller': carton_price_seller,
            'unit_price_dealer': unit_price_dealer,
            'unit_price_seller': unit_price_seller,
            'profit': profit,
            'margin': margin,
            'stock_cartons': stock_cartons,
            'stock_units': stock_units,
            'status': 'In Stock' if stock_cartons > 0 else 'Out of Stock',
        })

    context = {
        'product': product,
        'category': category,
        'all_categories': all_categories,
        'related_products': related_products,
        'packages': package_rows,
        'main_image': product.image,
        'gallery_images': [],
        'user_role': user_role,
        'page_title': f"{product.name} - {category.name if category else 'General'}",
        'total_in': total_in,
        'total_out': total_out,
        'total_pending': total_pending,
        'total_current': total_current,
    }
    return render(request, 'products/detail.html', context)


def about(request):
    return render(request, 'about.html', {'company': CompanyProfile.get_active()})


def contact(request):
    return render(request, 'contact.html', {'company': CompanyProfile.get_active()})


def admin_section(request, section_title='Admin', subtitle='Administrative tools and controls.'):
    return render(request, 'admin_section.html', {
        'section_title': section_title,
        'subtitle': subtitle,
    })


@_admin_only
def admin_products(request):
    products = Product.objects.filter(is_active=True).select_related('category').order_by('category__name', 'name')
    category_slug = request.GET.get('category', 'all')
    if category_slug and category_slug.lower() != 'all':
        products = products.filter(category__code=Category.normalize_code(category_slug))

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully with separate dealer and seller pricing.')
            return redirect('admin_products')
    else:
        form = ProductForm()

    category_tabs = [
        {'slug': 'all', 'label': 'ALL'},
        {'slug': 'chal', 'label': '🍚 CHAL'},
        {'slug': 'dal', 'label': '🫘 DAL'},
        {'slug': 'oil', 'label': '🛢️ OIL'},
        {'slug': 'others', 'label': '📦 OTHERS'},
    ]

    product_count = products.count()
    category_count = products.values_list('category_id', flat=True).distinct().count()
    dealer_value = sum((product.dealer_price or Decimal('0')) for product in products)
    seller_value = sum((product.seller_price or Decimal('0')) for product in products)
    pending_requests = ProductRequest.objects.filter(status='pending').count()

    stats = [
        {'label': 'Products', 'value': product_count, 'icon': 'bi-box-seam', 'tone': 'primary'},
        {'label': 'Categories', 'value': category_count, 'icon': 'bi-tags', 'tone': 'success'},
        {'label': 'Dealer Value', 'value': f'৳{dealer_value:,.2f}', 'icon': 'bi-currency-dollar', 'tone': 'warning'},
        {'label': 'Pending Requests', 'value': pending_requests, 'icon': 'bi-hourglass-split', 'tone': 'danger'},
    ]

    return render(request, 'products/admin_product_form.html', {
        'section_title': 'Products',
        'subtitle': 'Admin-only product creation. Dealers and sellers browse these products by category in their own catalogs.',
        'form': form,
        'products': products,
        'category_tabs': category_tabs,
        'selected_category': category_slug,
        'stats': stats,
    })


@_admin_only
def admin_add_product(request):
    return redirect('admin_products')


@_admin_only
def admin_orders(request):
    return admin_section(request, 'Orders', 'Review all dealer and seller orders.')


@_admin_only
def admin_product_requests(request):
    requests = ProductRequest.objects.select_related(
        'dealer',
        'sales_officer',
        'product_package',
        'product_package__product',
        'dealer__user',
    ).order_by('-created_at')
    return render(request, 'admin/admin_product_requests.html', {
        'section_title': 'Stock Requests',
        'subtitle': 'Review and approve dealer or seller stock requests.',
        'requests': requests,
    })


@_admin_only
def approve_product_request(request, request_id):
    pr = get_object_or_404(ProductRequest, id=request_id)
    if request.method != 'POST':
        return redirect('admin_product_requests')

    if pr.status != 'pending':
        messages.warning(request, f'This request is already marked as {pr.status}.')
        return redirect('admin_product_requests')

    warehouse = Warehouse.objects.first()
    if not warehouse:
        warehouse = Warehouse.objects.create(name='Main Warehouse', location='Dhaka')

    stock_entry, _ = StockEntry.objects.get_or_create(
        dealer=pr.dealer,
        package=pr.product_package,
        warehouse=warehouse,
        defaults={'quantity_cartons': 0},
    )
    stock_entry.quantity_cartons = (stock_entry.quantity_cartons or 0) + (pr.requested_cartons or 0)
    stock_entry.save()

    StockTransaction.objects.create(
        stock_entry=stock_entry,
        transaction_type='in',
        quantity_cartons=pr.requested_cartons or 0,
        remarks=f'Approved from product request #{pr.id} by admin',
    )

    stock_request, _ = DealerStockRequest.objects.get_or_create(
        dealer=pr.dealer,
        product=pr.product_package.product,
        defaults={
            'quantity': Decimal(str(pr.requested_cartons or 0)),
            'notes': pr.note or '',
            'status': 'approved',
            'approved_by': request.user,
            'approved_at': timezone.now(),
        },
    )
    stock_request.quantity = Decimal(str(pr.requested_cartons or 0))
    stock_request.notes = pr.note or stock_request.notes or ''
    stock_request.status = 'approved'
    stock_request.approved_by = request.user
    stock_request.approved_at = timezone.now()
    stock_request.save(update_fields=['quantity', 'notes', 'status', 'approved_by', 'approved_at', 'updated_at'])

    invoice = Invoice.objects.filter(dealer_stock_request=stock_request).first()
    if not invoice:
        try:
            invoice = InvoiceGenerator.create_dealer_invoice(
                stock_request,
                created_by=request.user,
                product_package=pr.product_package,
            )
            invoice.issuer = request.user
            invoice.save(update_fields=['issuer', 'updated_at'])
        except Exception as exc:
            messages.error(request, f'Approval saved, but invoice generation failed: {exc}')
            pr.status = 'approved'
            pr.save()
            return redirect('admin_product_requests')

    pr.status = 'approved'
    pr.save()

    recipient = pr.dealer.user if getattr(pr.dealer, 'user', None) else None
    if recipient:
        create_notification(
            recipient,
            'Stock request approved',
            f'Your request for {pr.product_package.product.name} has been approved. Invoice {invoice.invoice_number} was created.',
            '',
        )

    messages.success(request, f'Stock request #{pr.id} approved, stock updated for {pr.dealer.name}, and invoice {invoice.invoice_number} created.')
    return redirect('admin_product_requests')


@_admin_only
def reject_product_request(request, request_id):
    pr = get_object_or_404(ProductRequest, id=request_id)
    if request.method != 'POST':
        return redirect('admin_product_requests')

    if pr.status == 'approved':
        messages.warning(request, 'Approved requests cannot be rejected.')
        return redirect('admin_product_requests')

    pr.status = 'rejected'
    pr.save()

    recipient = pr.dealer.user if getattr(pr.dealer, 'user', None) else None
    if recipient:
        create_notification(
            recipient,
            'Stock request rejected',
            f'Your stock request #{pr.id} for {pr.product_package.product.name} was rejected by admin.',
            '',
        )

    messages.success(request, f'Stock request #{pr.id} rejected.')
    return redirect('admin_product_requests')


@_admin_only
def admin_users(request):
    user_rows = User.objects.select_related('profile').order_by('-date_joined')
    role_counts = (
        Profile.objects.values('role')
        .annotate(total=Count('id'))
        .order_by('role')
    )
    role_map = {item['role']: item['total'] for item in role_counts}
    context = {
        'section_title': 'Users',
        'subtitle': 'Manage admin, dealer, and seller access across the platform.',
        'user_rows': user_rows,
        'role_counts': role_map,
        'total_users': user_rows.count(),
        'admin_count': role_map.get('admin', 0),
        'dealer_count': role_map.get('dealer', 0),
        'seller_count': role_map.get('seller', 0),
    }
    return render(request, 'admin/admin_users.html', context)


@_admin_only
def admin_sales(request):
    selected_dealer = (request.GET.get('dealer') or '').strip()
    selected_seller = (request.GET.get('seller') or '').strip()
    start_date_raw = (request.GET.get('start_date') or '').strip()
    end_date_raw = (request.GET.get('end_date') or '').strip()
    start_date = parse_date(start_date_raw) if start_date_raw else None
    end_date = parse_date(end_date_raw) if end_date_raw else None

    orders = Order.objects.select_related('sales_officer', 'dealer', 'shop')
    relation_filter = Q()

    if selected_dealer:
        orders = orders.filter(dealer_id=selected_dealer)
        relation_filter &= Q(orders__dealer_id=selected_dealer)
    if selected_seller:
        orders = orders.filter(sales_officer_id=selected_seller)
        relation_filter &= Q(orders__sales_officer_id=selected_seller)
    if start_date:
        orders = orders.filter(order_date__date__gte=start_date)
        relation_filter &= Q(orders__order_date__date__gte=start_date)
    if end_date:
        orders = orders.filter(order_date__date__lte=end_date)
        relation_filter &= Q(orders__order_date__date__lte=end_date)

    sales_rows = SalesOfficer.objects.select_related('dealer').annotate(
        order_count=Count('orders', filter=relation_filter),
        total_sales=Sum('orders__total_amount', filter=relation_filter),
    ).order_by('-total_sales', '-order_count', 'name')
    dealer_rows = Dealer.objects.annotate(
        order_count=Count('orders', filter=relation_filter),
        total_sales=Sum('orders__total_amount', filter=relation_filter),
    ).order_by('-total_sales', '-order_count', 'name')

    recent_orders = orders.order_by('-order_date')[:20]
    total_orders = orders.count()
    delivered_orders = orders.filter(status='delivered')
    delivered_value = delivered_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    top_seller = sales_rows.first()
    top_dealer = dealer_rows.first()
    filter_dealers = Dealer.objects.filter(status='approved').order_by('name')
    filter_sellers = SalesOfficer.objects.select_related('dealer').order_by('name')
    if selected_dealer:
        filter_sellers = filter_sellers.filter(dealer_id=selected_dealer)

    context = {
        'section_title': 'Sales',
        'subtitle': 'Track sales performance by sales officer, dealer, and order status.',
        'sales_rows': sales_rows,
        'dealer_rows': dealer_rows,
        'recent_orders': recent_orders,
        'total_orders': total_orders,
        'delivered_orders': delivered_orders.count(),
        'delivered_value': delivered_value,
        'top_seller': top_seller,
        'top_dealer': top_dealer,
        'filter_dealers': filter_dealers,
        'filter_sellers': filter_sellers,
        'selected_dealer': selected_dealer,
        'selected_seller': selected_seller,
        'start_date': start_date_raw,
        'end_date': end_date_raw,
    }
    return render(request, 'admin/admin_sales.html', context)


@_admin_only
def admin_revenue(request):
    all_orders = Order.objects.filter(status__in=['confirmed', 'processing', 'loaded', 'delivered'])
    total_revenue = all_orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    paid_value = all_orders.aggregate(total_paid=Sum('amount_paid'))['total_paid'] or Decimal('0')
    pending_orders = all_orders.filter(payment_status__in=['pending', 'partial'])
    pending_collections = sum((Decimal(str(order.due_amount)) for order in pending_orders), Decimal('0'))

    by_dealer = Dealer.objects.annotate(
        total_sales=Sum('orders__total_amount'),
        total_orders=Count('orders'),
    ).order_by('-total_sales')[:10]
    context = {
        'section_title': 'Revenue',
        'subtitle': 'Review sales value, collected value, and outstanding collections.',
        'total_revenue': total_revenue,
        'paid_value': paid_value,
        'pending_collections': pending_collections,
        'by_dealer': by_dealer,
        'order_count': all_orders.count(),
    }
    return render(request, 'admin/admin_revenue.html', context)


@_admin_only
def admin_locations(request):
    return admin_section(request, 'Locations', 'Manage divisions, districts, and areas.')


@_admin_only
def admin_payments(request):
    pending_invoices = Invoice.objects.select_related('dealer', 'product').filter(
        payment_status__in=['partial', 'unpaid']
    ).order_by('-updated_at')

    submitted_invoices = pending_invoices.filter(amount_paid__gt=0)
    total_pending_amount = sum((invoice.balance_due for invoice in submitted_invoices), 0)

    context = {
        'section_title': 'Payments',
        'subtitle': 'Review and approve submitted dealer payments.',
        'pending_invoices': submitted_invoices,
        'all_pending_invoices': pending_invoices,
        'total_pending_amount': total_pending_amount,
        'submitted_count': submitted_invoices.count(),
    }
    return render(request, 'admin/admin_payments.html', context)


@_admin_only
def admin_reports(request):
    total_dealers = Dealer.objects.count()
    total_sellers = SalesOfficer.objects.count()
    total_shops = Shop.objects.count()
    total_orders = Order.objects.count()
    total_sales = Order.objects.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    context = {
        'section_title': 'Reports',
        'subtitle': 'Review business performance, stock, and activity summaries.',
        'stats': {
            'total_dealers': total_dealers,
            'total_sellers': total_sellers,
            'total_shops': total_shops,
            'total_orders': total_orders,
            'total_sales': total_sales,
        },
        'recent_orders': Order.objects.select_related('dealer', 'sales_officer', 'shop').order_by('-order_date')[:8],
    }
    return render(request, 'admin/admin_reports.html', context)


@_admin_only
def admin_settings(request):
    return admin_section(request, 'Settings', 'Control platform-wide business and security settings.')


@_admin_only
def admin_notifications(request):
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')

    if request.method == 'POST':
        if 'mark_read' in request.POST:
            notification_id = request.POST.get('notification_id')
            notification = notifications.filter(id=notification_id).first()
            if notification:
                notification.is_read = not notification.is_read
                notification.save(update_fields=['is_read'])
        elif 'mark_all_read' in request.POST:
            notifications.update(is_read=True)
        return redirect('admin_notifications')

    unread_count = notifications.filter(is_read=False).count()
    context = {
        'section_title': 'Notifications',
        'subtitle': 'Review the latest workflow updates for dealers, sellers, payments, and stock requests.',
        'notifications': notifications,
        'unread_count': unread_count,
    }
    return render(request, 'admin/admin_notifications.html', context)


@_admin_only
def admin_profile(request):
    profile = getattr(request.user, 'profile', None)
    admin_name = request.user.get_full_name() or request.user.username
    recent_orders = Order.objects.select_related('dealer', 'sales_officer', 'shop').order_by('-order_date')[:5]
    context = {
        'section_title': 'Profile',
        'subtitle': 'Admin identity, account status, and quick business overview.',
        'admin_name': admin_name,
        'profile': profile,
        'user': request.user,
        'role': getattr(profile, 'role', 'admin'),
        'last_login': request.user.last_login,
        'recent_orders': recent_orders,
    }
    return render(request, 'admin/admin_profile.html', context)


@_admin_only
def admin_stock(request):
    return render(request, 'stock/admin_stock.html', {
        'title': 'Stock Management',
        'summary': {
            'dealers': 15,
            'stock': '12,500',
            'low_stock': 8,
            'out_of_stock': 3,
        },
        'dealers': [
            {'name': 'Sajib Traders', 'products': 5, 'total_stock': '750 KG', 'low_stock': 2, 'status': 'Low Stock Alert'},
            {'name': 'Green Traders', 'products': 4, 'total_stock': '50 KG', 'low_stock': 3, 'status': 'Critical'},
        ],
    })
