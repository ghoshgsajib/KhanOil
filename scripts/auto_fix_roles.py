import os, sys
sys.path.insert(0, r'D:\khanOil')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from accounts.models import Profile
from dealers.models import Dealer
from sales_officers.models import SalesOfficer

User = get_user_model()
changed = []
for u in User.objects.all().order_by('id'):
    has_dealer = Dealer.objects.filter(user=u).exists()
    has_so = SalesOfficer.objects.filter(user=u).exists()
    try:
        profile, _ = Profile.objects.get_or_create(user=u)
    except Exception:
        continue
    old = profile.role
    new = old
    # Priority: dealer if has dealer, else seller if has sales officer
    if has_dealer and not has_so:
        new = 'dealer'
    elif has_so and not has_dealer:
        new = 'seller'
    elif has_dealer and has_so:
        new = 'dealer'  # choose dealer priority when both exist
    # else leave unchanged
    if new != old:
        profile.role = new
        profile.save()
        changed.append((u.id, u.username, old, new))

print('Auto-fix complete. Changes:')
for c in changed:
    print('user id', c[0], 'username', c[1], 'role', c[2], '->', c[3])
print('Total changes:', len(changed))
