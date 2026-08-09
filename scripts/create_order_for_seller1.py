from django.contrib.auth.models import User
from sales_officers.models import SalesOfficer
from orders.models import Order, OrderItem
from products.models import ProductPackage
from django.utils import timezone

u = User.objects.filter(username='seller1@example.com').first()
if not u:
    print('Seller user seller1@example.com not found')
else:
    so = getattr(u, 'salesofficer', None)
    if not so:
        print('SalesOfficer record for seller1 not found')
    else:
        shop = so.shops.first()
        if not shop:
            print('No shop found for this sales officer')
        else:
            pkg = ProductPackage.objects.filter(is_active=True).first()
            if not pkg:
                print('No product package available')
            else:
                qty = max(getattr(pkg, 'min_cartons', 5) or 5, 5)
                order_number = "AUTO{}{:03d}".format(timezone.now().strftime('%Y%m%d%H%M%S'), so.id)
                total_amount = (pkg.price_per_carton or 0) * qty
                order = Order.objects.create(order_number=order_number, shop=shop, sales_officer=so, dealer=shop.dealer, created_by=u, total_amount=total_amount, amount_paid=0, status='pending', payment_status='pending')
                oi = OrderItem.objects.create(order=order, product_package=pkg, carton_quantity=qty, price_per_carton=pkg.price_per_carton, total_price=qty * pkg.price_per_carton)
                print('CREATED_ORDER', order.id, order.order_number)
