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
print('id\tusername\temail\tprofile_role\thas_dealer\thas_salesofficer\tmismatch_reason')
for u in User.objects.all().order_by('id'):
    try:
        profile = Profile.objects.get(user=u)
        role = profile.role
    except Exception:
        role = None
    has_dealer = Dealer.objects.filter(user=u).exists()
    has_so = SalesOfficer.objects.filter(user=u).exists()
    reasons = []
    if role == 'dealer' and not has_dealer:
        reasons.append('role=dealer but no Dealer')
    if role == 'seller' and not has_so:
        reasons.append('role=seller but no SalesOfficer')
    if has_dealer and role != 'dealer':
        reasons.append('has Dealer but role!=dealer')
    if has_so and role != 'seller':
        reasons.append('has SalesOfficer but role!=seller')
    mismatch = '; '.join(reasons) if reasons else ''
    print(f"{u.id}\t{u.username}\t{u.email}\t{role}\t{has_dealer}\t{has_so}\t{mismatch}")
