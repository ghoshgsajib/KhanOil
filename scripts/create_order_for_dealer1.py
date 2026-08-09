from dealers.models import Dealer
from orders.models import Order, OrderItem
from products.models import ProductPackage
from django.utils import timezone

try:
    dealer = Dealer.objects.get(email='dealer1@example.com')
except Dealer.DoesNotExist:
    print('Dealer dealer1@example.com not found')
else:
    shop = dealer.shops.first()
    if not shop:
        print('No shop for dealer')
    else:
        pkg = ProductPackage.objects.filter(is_active=True).first()
        if not pkg:
            print('No product package')
        else:
            qty = max(getattr(pkg, 'min_cartons', 5) or 5, 5)
            order_number = "AUTO{}{:03d}".format(timezone.now().strftime('%Y%m%d%H%M%S'), dealer.id)
            total_amount = (pkg.price_per_carton or 0) * qty
            # pick a sales officer under this dealer, or None
            so = dealer.sales_officers.filter(is_active=True).first()
            order = Order.objects.create(order_number=order_number, shop=shop, sales_officer=so, dealer=dealer, created_by=None, total_amount=total_amount, amount_paid=0, status='pending', payment_status='pending')
            OrderItem.objects.create(order=order, product_package=pkg, carton_quantity=qty, price_per_carton=pkg.price_per_carton, total_price=qty * pkg.price_per_carton)
            print('CREATED_ORDER', order.id, order.order_number)
