from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from location.models import Division, District, Area


class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('dealer', 'Dealer'),
        ('seller', 'Seller'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='seller')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    division = models.ForeignKey(Division, on_delete=models.SET_NULL, null=True, blank=True)
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_dealer(self):
        return self.role == 'dealer'

    @property
    def is_seller(self):
        return self.role == 'seller'


class CompanyProfile(models.Model):
    company_name = models.CharField(max_length=200, default='Standard Vegetable Oil')
    location = models.CharField(max_length=255, default='Bhatiari, Chattogram, Bangladesh')
    business_type = models.CharField(max_length=200, default='Edible Vegetable Oil')
    products = models.CharField(max_length=255, default='Soybean Oil, Super Palm Olein')
    email = models.EmailField(default='standardvegetableoil@gmail.com')
    website = models.CharField(max_length=255, default='standardvegetableoil.com')
    hotline = models.CharField(max_length=50, default='+88 01866-241225')
    price_list_date = models.DateField(null=True, blank=True)
    chairman_name = models.CharField(max_length=200, default='Ariful Islam Khan')
    chairman_message = models.TextField(default='Welcome to Standard Vegetable Oil. We are committed to providing safe, nutritious, and affordable edible oils to families, shops, dealers, and sellers across the region.')
    chairman_image = models.ImageField(upload_to='products/images/', default='products/images/charirman.jpeg')
    footer_text = models.CharField(max_length=255, default='© 2026 Standard Vegetable Oil. All rights reserved.')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Company Profile'
        verbose_name_plural = 'Company Profiles'

    def __str__(self):
        return self.company_name

    @classmethod
    def get_active(cls):
        company = cls.objects.filter(is_active=True).order_by('-id').first()
        if company:
            return company
        return cls.objects.create()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    profile, _ = Profile.objects.get_or_create(user=instance)
    profile.save()
