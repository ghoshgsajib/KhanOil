from django.db import models
from django.contrib.auth.models import User
from dealers.models import Dealer
from location.models import Division, District, Area


class SalesOfficer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='sales_officers', null=True, blank=True)
    name = models.CharField(max_length=200)
    employee_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField()
    division = models.ForeignKey(Division, on_delete=models.PROTECT, null=True, blank=True)
    district = models.ForeignKey(District, on_delete=models.PROTECT, null=True, blank=True)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, null=True, blank=True)
    photo = models.ImageField(upload_to='sales_officer_photos/', null=True, blank=True)
    shop_license_file = models.FileField(upload_to='sales_officers/licenses/', null=True, blank=True)
    joining_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.employee_id})"