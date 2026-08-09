import os,sys
sys.path.insert(0, r'D:\khanOil')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from dealers.models import Dealer
from accounts.models import Profile
from orders.models import Order
from orders.models import Shop

User = get_user_model()
try:
    u = User.objects.get(username='test')
except Exception as e:
    print('User not found:', e)
    raise SystemExit
print('User:', u.id, u.username, u.email, 'is_staff=', u.is_staff)
try:
    profile = Profile.objects.get(user=u)
    print('Profile role:', profile.role)
except Exception as e:
    print('No profile:', e)

try:
    dealer = Dealer.objects.get(user=u)
    print('Dealer:', dealer.id, dealer.name, dealer.email, 'status=', dealer.status)
    shops = Shop.objects.filter(dealer=dealer).count()
    orders = Order.objects.filter(dealer=dealer).count()
    print('Dealer shops:', shops, 'orders:', orders)
except Dealer.DoesNotExist:
    print('No Dealer linked to this user.')

# set a known password so we can test login
u.set_password('TestPass123')
u.save()
print('Password set to TestPass123 for testing (change it later).')
