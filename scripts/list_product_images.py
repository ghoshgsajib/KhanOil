import os
import sys
sys.path.insert(0, os.getcwd())
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

django.setup()
from products.models import Product

products = Product.objects.filter(is_active=True).order_by('category__name', 'name')
print(f"TOTAL_PRODUCTS: {products.count()}")
rows = []
for p in products:
    slug = p.slug
    img_field = p.image
    img_url = img_field.url if img_field else None
    img_path = img_field.path if img_field and hasattr(img_field, 'path') else None
    size = None
    if img_path and os.path.exists(img_path):
        size = os.path.getsize(img_path)
    rows.append({'name': p.name, 'slug': slug, 'img_url': img_url, 'img_path': img_path, 'size': size})
    print(p.name, "|", slug, "|", img_url or 'NO_IMAGE', "|", img_path or 'NO_PATH', "|", size if size is not None else 'MISSING')

# write simple file to allow further automation
out = 'D:\\\\khanOil\\\\scripts\\\\product_image_list.txt'
with open(out, 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(f"{r['name']}|{r['slug']}|{r['img_url'] or ''}|{r['img_path'] or ''}|{r['size'] or ''}\n")
print('WROTE', out)
