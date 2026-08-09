import os
import sys
import django
# ensure project root is on sys.path so 'config' module can be found
sys.path.insert(0, r'D:\khanOil')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from dealers.models import Dealer
from sales_officers.models import SalesOfficer
from accounts.models import Profile

User = get_user_model()

linked = []
role_fixed = []
seller_fixed = []

# Fix dealers
for dealer in Dealer.objects.all():
    if dealer.user is None:
        user = User.objects.filter(email__iexact=dealer.email).first()
        if user:
            dealer.user = user
            dealer.save()
            linked.append((dealer.id, dealer.name, dealer.email, user.id, user.username))
            # ensure profile exists and is dealer
            profile, _ = Profile.objects.get_or_create(user=user)
            if profile.role != 'dealer':
                profile.role = 'dealer'
                profile.save()
                role_fixed.append((user.id, user.username, profile.role))
    else:
        user = dealer.user
        profile, _ = Profile.objects.get_or_create(user=user)
        if profile.role != 'dealer':
            profile.role = 'dealer'
            profile.save()
            role_fixed.append((user.id, user.username, profile.role))

# Fix sales officers
for so in SalesOfficer.objects.all():
    if so.user_id:
        try:
            profile, _ = Profile.objects.get_or_create(user=so.user)
            if profile.role != 'seller':
                profile.role = 'seller'
                profile.save()
                seller_fixed.append((so.user.id, so.user.username, profile.role))
        except Exception:
            pass

print('Done. Summary:')
print('Dealers total:', Dealer.objects.count())
print('Linked by email (dealer -> user):', len(linked))
for item in linked:
    print('  Dealer id', item[0], 'name:', item[1], 'email:', item[2], '-> user id', item[3], 'username', item[4])
print('Profile roles set to dealer for existing users:', len(role_fixed))
for item in role_fixed:
    print('  user id', item[0], 'username:', item[1], 'role now:', item[2])
print('SalesOfficer user profiles set to seller:', len(seller_fixed))
for item in seller_fixed:
    print('  user id', item[0], 'username:', item[1], 'role now:', item[2])
