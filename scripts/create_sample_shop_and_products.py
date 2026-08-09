import os
import base64
from django.contrib.auth.models import User
from django.core.files import File

# Models
from sales_officers.models import SalesOfficer
from orders.models import Shop
from products.models import Product, ProductPackage

MEDIA_DIR = os.path.join(os.getcwd(), 'media', 'products', 'images')
os.makedirs(MEDIA_DIR, exist_ok=True)

# tiny 1x1 PNG
png_data = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII=')

placeholder_path = os.path.join(MEDIA_DIR, 'placeholder.png')
if not os.path.exists(placeholder_path):
    with open(placeholder_path, 'wb') as f:
        f.write(png_data)

email = 'newseller2@example.com'
try:
    user = User.objects.get(email=email)
except User.DoesNotExist:
    print('User with email', email, 'does not exist. Aborting.')
    raise SystemExit(1)

sales_officer = getattr(user, 'salesofficer', None)
if not sales_officer:
    print('User has no SalesOfficer profile. Aborting.')
    raise SystemExit(1)

# Create a shop for this seller
shop, created = Shop.objects.get_or_create(
    sales_officer=sales_officer,
    dealer=sales_officer.dealer,
    name='Auto Shop - '+user.username,
    defaults={
        'owner_name': user.get_full_name() or user.username,
        'phone': '01700000000',
        'address': 'Auto-generated shop',
        'division': sales_officer.division or '',
        'district': sales_officer.district or '',
        'area': sales_officer.area or '',
    }
)
print('Shop created:' if created else 'Shop exists:', shop.name)

# Products to create
products = [
    ('Soybean Oil', 'SOY-001', 'soybean'),
    ('Palm Oil', 'PLM-001', 'palm'),
    ('Mustard Oil', 'MST-001', 'mustard'),
    ('Sunflower Oil', 'SNF-001', 'sunflower'),
    ('Rice Bran Oil', 'RBO-001', 'rice_bran'),
    ('Blended Oil', 'BLD-001', 'blended'),
]

created_products = []
for name, code, ptype in products:
    prod, pcreated = Product.objects.get_or_create(code=code, defaults={'name': name, 'product_type': ptype})
    if pcreated:
        # attach placeholder image
        with open(placeholder_path, 'rb') as f:
            prod.image.save(f'{code}.png', File(f), save=True)
        print('Created product', prod.name)
    else:
        print('Product exists', prod.name)
    created_products.append(prod)

# Create a default package for each product (1L and 500ml)
for prod in created_products:
    for size, bottles, price in [('500ml', 100, 1200.00), ('1L', 75, 2000.00)]:
        pkg, pkg_created = ProductPackage.objects.get_or_create(
            product=prod,
            size=size,
            defaults={
                'bottles_per_carton': bottles,
                'carton_weight_kg': 10.0,
                'price_per_carton': price,
                'min_cartons': 5,
            }
        )
        if pkg_created:
            print('Created package', pkg)
        else:
            print('Package exists', pkg)

print('Done: shop and products created.')
