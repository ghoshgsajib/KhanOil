from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """প্রোডাক্ট ক্যাটাগরি (চাল, ডাল, তেল, মসলা ইত্যাদি)"""
    CATEGORY_CONFIG = {
        'chal': {
            'display_name': 'চাল',
            'english_name': 'Rice',
            'unit': 'KG',
            'icon': '🍚',
            'description': 'বিভিন্ন ধরণের চাল',
            'allowed_units': ['KG', 'GM'],
            'common_sizes': [1, 2, 5, 10, 20, 25, 50],
        },
        'dal': {
            'display_name': 'ডাল',
            'english_name': 'Pulses',
            'unit': 'KG',
            'icon': '🫘',
            'description': 'বিভিন্ন ধরণের ডাল',
            'allowed_units': ['KG', 'GM'],
            'common_sizes': [1, 2, 5, 10, 20, 25, 50],
        },
        'oil': {
            'display_name': 'তেল',
            'english_name': 'Oil',
            'unit': 'L',
            'icon': '🛢️',
            'description': 'বিভিন্ন ধরণের তেল',
            'allowed_units': ['L', 'ML'],
            'common_sizes': [0.5, 1, 2, 5, 10, 20, 50, 200],
        },
        'others': {
            'display_name': 'অন্যান্য',
            'english_name': 'Others',
            'unit': 'KG',
            'icon': '📦',
            'description': 'মসলা, প্যাকেজিং, সরঞ্জাম ও অন্যান্য পণ্য',
            'allowed_units': ['KG', 'L', 'PCS', 'GM'],
            'common_sizes': [0.5, 1, 2, 5, 10, 50, 100],
        },
    }

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Emoji or icon name (🍚, 🫘, 🫒, etc)")
    parent = models.ForeignKey('self', on_delete=models.CASCADE, related_name='subcategories', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = "Categories"

    @classmethod
    def normalize_code(cls, value):
        if not value:
            return ''
        normalized = str(value).strip().lower()
        aliases = {
            'rice': 'chal',
            'chal': 'chal',
            'pulses': 'dal',
            'dal': 'dal',
            'oil': 'oil',
            'cooking-oil': 'oil',
            'others': 'others',
            'other': 'others',
            'general': 'others',
        }
        return aliases.get(normalized, normalized)

    @classmethod
    def get_category_config(cls, category_or_code):
        code = cls.normalize_code(category_or_code)
        if code in cls.CATEGORY_CONFIG:
            return cls.CATEGORY_CONFIG[code]
        return {
            'display_name': 'বিভিন্ন',
            'english_name': 'General',
            'unit': 'PCS',
            'icon': '📦',
            'description': 'General product category',
            'allowed_units': ['PCS'],
            'common_sizes': [1],
        }

    @property
    def slug(self):
        return slugify(self.code or self.name or 'category')

    @property
    def normalized_code(self):
        return self.normalize_code(self.code)

    @property
    def default_unit(self):
        return self.get_category_config(self.normalized_code)['unit']

    @property
    def display_label(self):
        config = self.get_category_config(self.normalized_code)
        return f"{config['display_name']} - {config['english_name']}"

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} → {self.name}"
        return self.name


class Product(models.Model):
    UNIT_CHOICES = [
        ('KG', 'কেজি (Kilogram)'),
        ('L', 'লিটার (Liter)'),
        ('PCS', 'পিস (Piece)'),
        ('GM', 'গ্রাম (Gram)'),
        ('M', 'মিটার (Meter)'),
    ]
    
    PRODUCT_TYPES = [
        ('soybean', 'Soybean Oil'),
        ('palm', 'Palm Oil'),
        ('mustard', 'Mustard Oil'),
        ('sunflower', 'Sunflower Oil'),
        ('rice_bran', 'Rice Bran Oil'),
        ('blended', 'Blended Oil'),
    ]
    
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', null=True, blank=True)
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='soybean')
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='L')
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/images/', null=True, blank=True)
    
    # Pricing for different roles
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Admin price")
    dealer_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Wholesale price for dealers")
    seller_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Retail price for sellers")
    
    # Admin stock
    admin_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Total stock with admin")
    admin_stock_cartons = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Total cartons with admin")
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'name']

    def get_category_unit(self):
        if self.category:
            return Category.get_category_config(self.category.code).get('unit', self.unit)
        return self.unit

    def get_role_prices(self):
        return {
            'dealer': self.dealer_price or self.base_price,
            'seller': self.seller_price or self.base_price,
            'admin': {
                'dealer': self.dealer_price or self.base_price,
                'seller': self.seller_price or self.base_price,
            },
        }

    def get_price_for_role(self, role):
        if role == 'dealer':
            return self.dealer_price or self.base_price
        if role == 'seller':
            return self.seller_price or self.base_price
        if role == 'admin':
            return {
                'dealer': self.dealer_price or self.base_price,
                'seller': self.seller_price or self.base_price,
            }
        return None

    def validate_pricing(self):
        errors = {}
        if self.dealer_price is None or self.dealer_price <= 0:
            errors['dealer_price'] = 'Dealer price must be greater than 0.'
        if self.seller_price is None or self.seller_price <= 0:
            errors['seller_price'] = 'Seller price must be greater than 0.'
        if self.dealer_price is not None and self.seller_price is not None and self.seller_price <= self.dealer_price:
            errors['seller_price'] = 'Seller price must be greater than dealer price.'
        return errors

    @property
    def slug(self):
        return slugify(self.name or self.code or 'product')

    def __str__(self):
        return f"{self.name} ({self.get_category_unit()})" 


class ProductPackage(models.Model):
    """প্রোডাক্ট প্যাকেজ/কার্টন সাইজ"""
    PACKAGE_SIZES = [
        ('500ml', '500 ml'),
        ('1L', '1 Liter'),
        ('2L', '2 Liters'),
        ('5L', '5 Liters'),
        ('10L', '10 Liters'),
        ('20L', '20 Liters'),
        ('1KG', '1 কেজি'),
        ('5KG', '5 কেজি'),
        ('10KG', '10 কেজি'),
        ('25KG', '25 কেজি'),
    ]
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='packages')
    size = models.CharField(max_length=20, choices=PACKAGE_SIZES)
    bottles_per_carton = models.IntegerField()
    carton_weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    price_per_carton = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price_per_carton = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_cartons = models.IntegerField(default=5)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['product', 'size']

    def get_unit_price_for_role(self, role):
        if role == 'dealer':
            return self.product.dealer_price or self.price_per_carton or 0
        if role == 'seller':
            return self.product.seller_price or self.price_per_carton or 0
        return self.price_per_carton or 0

    def get_carton_total_for_role(self, role):
        unit_price = self.get_unit_price_for_role(role)
        if self.bottles_per_carton and self.bottles_per_carton > 1:
            return (unit_price * self.bottles_per_carton)
        if self.price_per_carton:
            return self.price_per_carton
        return unit_price

    def get_role_prices(self):
        return {
            'dealer': self.get_carton_total_for_role('dealer'),
            'seller': self.get_carton_total_for_role('seller'),
            'admin': {
                'dealer': self.get_carton_total_for_role('dealer'),
                'seller': self.get_carton_total_for_role('seller'),
            },
        }

    def get_price_for_role(self, role):
        if role == 'dealer':
            return self.get_carton_total_for_role('dealer')
        if role == 'seller':
            return self.get_carton_total_for_role('seller')
        if role == 'admin':
            return {
                'dealer': self.get_carton_total_for_role('dealer'),
                'seller': self.get_carton_total_for_role('seller'),
            }
        return None

    def save(self, *args, **kwargs):
        if self.bottles_per_carton and self.bottles_per_carton > 1:
            unit_price = self.product.dealer_price or self.price_per_carton or 0
            if unit_price and not self.price_per_carton:
                self.price_per_carton = unit_price * self.bottles_per_carton
        super().save(*args, **kwargs)

    def get_display_size(self):
        return self.size or ''
    
    def __str__(self):
        return f"{self.product.name} - {self.size}"