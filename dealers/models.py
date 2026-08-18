from django.db import models
from django.contrib.auth.models import User
from products.models import ProductPackage
from location.models import Division, District, Area


class Dealer(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('inactive', 'Inactive'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=200)
    owner_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField()
    division = models.ForeignKey(Division, on_delete=models.PROTECT, null=True, blank=True)
    district = models.ForeignKey(District, on_delete=models.PROTECT, null=True, blank=True)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, null=True, blank=True)
    photo = models.ImageField(upload_to='dealers/photos/', null=True, blank=True)
    trade_license = models.CharField(max_length=50, blank=True, default='')
    trade_license_file = models.FileField(upload_to='dealers/licenses/', null=True, blank=True)
    vat_reg = models.CharField(max_length=50, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ProductRequest(models.Model):
    REQUEST_STATUS = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='product_requests')
    # optional: who created this request (a SalesOfficer) — sellers' requests will set this
    sales_officer = models.ForeignKey('sales_officers.SalesOfficer', on_delete=models.SET_NULL, null=True, blank=True, related_name='product_requests')
    product_package = models.ForeignKey(ProductPackage, on_delete=models.CASCADE)
    requested_cartons = models.IntegerField(default=0)
    note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        so = f" by {self.sales_officer.name}" if self.sales_officer else ""
        return f"{self.dealer.name} request {self.product_package} ({self.requested_cartons}){so}"
