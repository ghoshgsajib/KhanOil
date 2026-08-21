from pathlib import Path

p = Path(r"D:\khanOil\sales_officers\views_public.py")
s = p.read_text(encoding="utf-8")

old_import = "from products.models import ProductPackage\n"
new_import = "from products.models import ProductPackage, Category\n"
assert old_import in s, "import anchor not found"
s = s.replace(old_import, new_import, 1)

old_view = """@login_required
def product_list(request):
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Seller product list is available only for seller accounts.', status=403)

    products = ProductPackage.objects.filter(is_active=True).select_related('product').order_by('product__name', 'size')
    role = request.user.profile.role if hasattr(request.user, 'profile') else 'seller'
    for product in products:
        product.display_price = product.get_price_for_role(role)
        product.price_label = 'Seller Price'
        product.category_icon = product.product.category.icon if product.product.category else '\U0001F4E6'
    return render(request, 'sellers/product_list.html', {
        'sales_officer': sales_officer,
        'products': products,
    })"""

new_view = """@login_required
def product_list(request):
    sales_officer = getattr(request.user, 'salesofficer', None)
    if not sales_officer:
        return HttpResponse('Seller product list is available only for seller accounts.', status=403)

    selected_category = request.GET.get('category', 'all')
    products = ProductPackage.objects.filter(is_active=True).select_related('product', 'product__category').order_by('product__name', 'size')
    if selected_category and selected_category.lower() != 'all':
        products = products.filter(product__category__code=Category.normalize_code(selected_category))

    category_tabs = [
        {'slug': 'all', 'label': 'ALL'},
        {'slug': 'chal', 'label': '\U0001F35A CHAL'},
        {'slug': 'dal', 'label': '\U0001FAD8 DAL'},
        {'slug': 'oil', 'label': '\U0001F6E2\uFE0F OIL'},
        {'slug': 'others', 'label': '\U0001F4E6 OTHERS'},
    ]

    role = request.user.profile.role if hasattr(request.user, 'profile') else 'seller'
    for product in products:
        product.display_price = product.get_price_for_role(role)
        product.price_label = 'Seller Price'
        product.category_icon = product.product.category.icon if product.product.category else '\U0001F4E6'
    return render(request, 'sellers/product_list.html', {
        'sales_officer': sales_officer,
        'products': products,
        'category_tabs': category_tabs,
        'selected_category': selected_category,
    })"""

assert old_view in s, "view anchor not found"
s = s.replace(old_view, new_view, 1)

p.write_text(s, encoding="utf-8")
print("PATCHED_OK")
