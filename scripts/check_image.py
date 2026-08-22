import os
import sys
sys.path.insert(0, os.getcwd())
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from products.models import Product
p = Product.objects.filter(name__icontains='BRRI').first()
if not p:
    print('Product not found')
    sys.exit(0)
print('Product:', p.name)
print('Image field:', repr(p.image))
if not p.image:
    print('No image assigned in DB')
    sys.exit(0)
# image path
url = p.image.url if hasattr(p.image, 'url') else None
path = p.image.path if hasattr(p.image, 'path') else None
print('Image URL:', url)
print('Image path:', path)
if path and os.path.exists(path):
    size = os.path.getsize(path)
    print('File exists. Size bytes:', size)
else:
    print('File not found on disk')
