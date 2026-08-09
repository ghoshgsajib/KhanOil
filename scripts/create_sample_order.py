from django.contrib.auth.models import User
from sales_officers.models import SalesOfficer
from orders.models import Order, OrderItem, Shop
from products.models import ProductPackage
from django.utils import timezone

email = 'newseller2@example.com'
try:
    user = User.objects.get(email=email)
except User.DoesNotExist:
    print('User not found')
    raise SystemExit(1)

sales_officer = getattr(user, 'salesofficer', None)
if not sales_officer:
    print('No sales officer')
    raise SystemExit(1)

shop = sales_officer.shops.first()
if not shop:
    print('No shop found for sales officer')
    raise SystemExit(1)

# pick the first active product package
product_package = ProductPackage.objects.filter(is_active=True).first()
if not product_package:
    print('No product packages available')
    raise SystemExit(1)

min_qty = product_package.min_cartons or 5
quantity = max(min_qty, 5)

order_number = f"AUTO{timezone.now().strftime('%Y%m%d%H%M%S')}{sales_officer.id:03d}"
total_amount = float(product_package.price_per_carton) * quantity

order = Order.objects.create(
    order_number=order_number,
    shop=shop,
    sales_officer=sales_officer,
    dealer=shop.dealer,
    created_by=user,
    total_amount=total_amount,
    amount_paid=0,
    status='pending',
    payment_status='pending',
)

OrderItem.objects.create(
    order=order,
    product_package=product_package,
    carton_quantity=quantity,
    price_per_carton=product_package.price_per_carton,
    total_price=quantity * product_package.price_per_carton,
)

print('Created order', order.order_number)
