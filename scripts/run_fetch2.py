import os
import sys
sys.path.insert(0, os.getcwd())
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.db.models import Sum
from products.models import Product, ProductPackage
from stock.models import StockEntry

p = Product.objects.filter(name__icontains='BRRI').first()
print('PRODUCT_FOUND', bool(p))
if not p:
    print('Product not found')
    sys.exit(0)
print('Product:', p.name, 'Unit:', p.unit)
packages = ProductPackage.objects.filter(product=p)
print('PACKAGES_COUNT', packages.count())
for pkg in packages:
    print('---')
    print('Package:', pkg.size)
    print('Bottles_per_carton:', pkg.bottles_per_carton)
    print('Price_per_carton(DB):', float(pkg.price_per_carton))
    print('Dealer_carton_price(calc):', float(pkg.get_carton_total_for_role('dealer')))
    print('Seller_carton_price(calc):', float(pkg.get_carton_total_for_role('seller')))
    admin_cartons = p.admin_stock_cartons or 0
    print('Admin_cartons:', admin_cartons)
    entries = StockEntry.objects.filter(package=pkg)
    dealer_stock = list(entries.values('dealer__name').annotate(total=Sum('quantity_cartons')))
    print('Dealer_stock_entries:', dealer_stock)
    total_cartons = entries.aggregate(total=Sum('quantity_cartons'))['total'] or 0
    print('Total_cartons_in_stock_entries:', total_cartons)
    print('Computed_stock_units:', total_cartons * pkg.bottles_per_carton)
