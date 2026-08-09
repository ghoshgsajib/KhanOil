import os
from django.core.files import File
from products.models import Product

MEDIA_DIR = os.path.join(os.getcwd(), 'media', 'products', 'images')
placeholder = os.path.join(MEDIA_DIR, 'placeholder.png')
if not os.path.exists(placeholder):
    print('Placeholder image missing at', placeholder)
    raise SystemExit(1)

for prod in Product.objects.all():
    filename = f"{prod.code}.png"
    dest_path = os.path.join(MEDIA_DIR, filename)
    if not os.path.exists(dest_path):
        # copy placeholder
        with open(placeholder, 'rb') as src:
            with open(dest_path, 'wb') as dst:
                dst.write(src.read())
    # attach to image field if empty
    if not prod.image:
        with open(dest_path, 'rb') as f:
            prod.image.save(filename, File(f), save=True)
            print('Attached image to', prod.code)
    else:
        print('Product already has image:', prod.code)

print('Done attaching images.')
