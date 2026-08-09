from django.contrib.auth.models import User
from sales_officers.models import SalesOfficer
from accounts.models import Profile

email = 'seller2@example.com'
pw = 'Testpass123!'

user, created = User.objects.get_or_create(username=email, defaults={'email': email})
if created:
    user.set_password(pw)
    user.save()
    print('Created user', email)
else:
    print('User exists', email)

# ensure profile
try:
    Profile.objects.get_or_create(user=user, defaults={'role': 'seller'})
except Exception:
    pass

# create SalesOfficer record without a dealer (pending)
so_defaults = {'name': 'Seller Two', 'employee_id': f'SO{User.objects.count():04d}', 'phone': '01700000002', 'email': email, 'area': 'TestArea', 'district': 'Dist', 'division': 'Div', 'is_active': False}
so, socreated = SalesOfficer.objects.get_or_create(user=user, defaults=so_defaults)
if socreated:
    print('Created SalesOfficer', so.id)
else:
    # update area and mark inactive
    so.area = 'TestArea'
    so.district = 'Dist'
    so.division = 'Div'
    so.is_active = False
    so.dealer = None
    so.save()
    print('Updated SalesOfficer', so.id)

print('DONE')
