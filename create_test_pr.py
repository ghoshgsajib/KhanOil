import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import sys
django.setup()

from dealers.models import ProductRequest, Dealer
from sales_officers.models import SalesOfficer
from products.models import ProductPackage

# Find first dealer, sales_officer, product_package
dealer = Dealer.objects.filter(status='approved').first()
so = SalesOfficer.objects.filter(dealer__isnull=False).first()
pkg = ProductPackage.objects.filter(is_active=True).first()

print('Found dealer:', dealer)
print('Found sales_officer:', so)
print('Found package:', pkg)

if not dealer or not so or not pkg:
    print('Missing required objects to create ProductRequest. Please ensure there is at least one approved Dealer, one SalesOfficer, and one ProductPackage.')
    sys.exit(1)

pr = ProductRequest.objects.create(dealer=dealer, sales_officer=so, product_package=pkg, requested_cartons=10, note='Test request from seller')
print('Created ProductRequest id=', pr.id)
