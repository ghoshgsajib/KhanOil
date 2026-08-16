from django.db import models
from django.contrib.auth.models import User
from dealers.models import Dealer


class SalesOfficer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='sales_officers', null=True, blank=True)
    name = models.CharField(max_length=200)
    employee_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField()
    division = models.CharField(max_length=50)
    district = models.CharField(max_length=50)
    area = models.CharField(max_length=100)
    photo = models.ImageField(upload_to='sales_officer_photos/', null=True, blank=True)
    joining_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.employee_id})"