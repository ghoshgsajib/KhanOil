import os
import sys
import django
# ensure project root is on path
sys.path.insert(0, r'D:\khanOil')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from products.models import Product
qs = Product.objects.all()[:50]
for p in qs:
    img = getattr(p, 'image', None)
    url = getattr(img, 'url', None) if img else None
    print(f"{p.id}: {p.name} | has_image={bool(img)} | url={url}")
print('\nTotal products checked:', qs.count())
