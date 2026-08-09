from django.contrib.auth.models import User
from dealers.models import Dealer
from sales_officers.models import SalesOfficer
from accounts.models import Profile
from orders.models import Shop
from django.test import Client

pw = 'Testpass123!'
created = []

# Create admin
admin, is_new = User.objects.get_or_create(username='admin@example.com', defaults={'email':'admin@example.com','is_staff':True,'is_superuser':True})
if is_new:
    admin.set_password(pw)
    admin.save()
    created.append('admin')

# Dealer user
dealer_user, is_new = User.objects.get_or_create(username='dealer1@example.com', defaults={'email':'dealer1@example.com'})
if is_new:
    dealer_user.set_password(pw)
    dealer_user.save()
    created.append('dealer1')

# Dealer record
dealer, dcreated = Dealer.objects.get_or_create(email='dealer1@example.com', defaults={'name':'Dealer One','owner_name':'Dealer Owner','status':'approved','area':'TestArea'})
if not dealer.user:
    dealer.user = dealer_user
    dealer.save()
try:
    Profile.objects.get_or_create(user=dealer_user, defaults={'role':'dealer'})
except Exception:
    pass

# Seller user
seller_user, is_new = User.objects.get_or_create(username='seller1@example.com', defaults={'email':'seller1@example.com'})
if is_new:
    seller_user.set_password(pw)
    seller_user.save()
    created.append('seller1')
try:
    Profile.objects.get_or_create(user=seller_user, defaults={'role':'seller'})
except Exception:
    pass

# SalesOfficer record (seller)
so_defaults = {'name':'Seller One','dealer':dealer,'area':dealer.area or 'TestArea','is_active':True}
so, socreated = SalesOfficer.objects.get_or_create(user=seller_user, defaults=so_defaults)

# Create a shop for this sales officer
shop_defaults = {'owner_name':'Shop Owner','phone':'0123456789','address':'Addr','division':'Div','district':'Dist','area':dealer.area or 'TestArea'}
shop, shcreated = Shop.objects.get_or_create(sales_officer=so, dealer=dealer, name='Test Shop 1', defaults=shop_defaults)

print('Created users:', created)

# Use Django test client to check access
c = Client()

def try_access(username, password, url):
    logged_in = c.login(username=username, password=password)
    resp = c.get(url)
    snippet = ''
    try:
        snippet = resp.content.decode('utf-8')[:300].replace('\n',' ')
    except Exception:
        snippet = '<non-text content>'
    print(username + ' | login_ok=' + str(bool(logged_in)) + ' | GET ' + url + ' | status=' + str(resp.status_code))
    print('snippet: ' + snippet)

print('\n--- Checking role pages ---')
try_access('admin@example.com', pw, '/dealers/admin-dashboard/')
try_access('dealer1@example.com', pw, '/dealers/dashboard/')
try_access('seller1@example.com', pw, '/sellers/dashboard/')

# Also check forbidden access cases
print('\n--- Negative checks (should be restricted) ---')
try_access('seller1@example.com', pw, '/dealers/dashboard/')
try_access('dealer1@example.com', pw, '/dealers/admin-dashboard/')

print('\nDone')
