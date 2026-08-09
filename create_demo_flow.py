import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import sys
django.setup()

from django.contrib.auth.models import User
from dealers.models import Dealer, ProductRequest
from sales_officers.models import SalesOfficer
from products.models import ProductPackage

# credentials
DEALER_EMAIL = 'dealer_demo@example.com'
DEALER_PASSWORD = 'DemoDealer123'
SELLER_EMAIL = 'seller_demo@example.com'
SELLER_PASSWORD = 'DemoSeller123'

# create or get dealer user
dealer_user, created = User.objects.get_or_create(username=DEALER_EMAIL, defaults={'email': DEALER_EMAIL, 'first_name': 'Demo Dealer'})
if created:
    dealer_user.set_password(DEALER_PASSWORD)
    dealer_user.save()

# create or get dealer record
dealer, dcreated = Dealer.objects.get_or_create(email=DEALER_EMAIL, defaults={'user': dealer_user, 'name': 'Demo Dealer', 'owner_name': 'Owner', 'phone': '0123456789', 'address': 'Demo address', 'division': 'Div', 'district': 'Dist', 'area': 'Area', 'trade_license': 'TL', 'vat_reg': 'VAT', 'status': 'approved'})
if not dcreated:
    dealer.user = dealer_user
    dealer.status = 'approved'
    dealer.save()

# create or get seller user
seller_user, screated = User.objects.get_or_create(username=SELLER_EMAIL, defaults={'email': SELLER_EMAIL, 'first_name': 'Demo Seller'})
if screated:
    seller_user.set_password(SELLER_PASSWORD)
    seller_user.save()

# create or get sales officer
so, socreated = SalesOfficer.objects.get_or_create(user=seller_user, defaults={'dealer': dealer, 'name': 'Demo Seller', 'employee_id': 'SO-DEMO', 'phone': '0987654321', 'email': SELLER_EMAIL, 'address': 'Seller addr', 'division': 'Div', 'district': 'Dist', 'area': 'Area', 'is_active': True})
if not socreated:
    so.dealer = dealer
    so.is_active = True
    so.save()

# pick a product package
pkg = ProductPackage.objects.filter(is_active=True).first()
if not pkg:
    print('No product package available')
    sys.exit(1)

# create a ProductRequest by seller
pr = ProductRequest.objects.create(dealer=dealer, sales_officer=so, product_package=pkg, requested_cartons=5, note='Demo request from seller')
print('Created PR id', pr.id)
print('Dealer login:', DEALER_EMAIL, 'password:', DEALER_PASSWORD)
print('Seller login:', SELLER_EMAIL, 'password:', SELLER_PASSWORD)
