from django.db import models

class Product(models.Model):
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
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='soybean')
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/images/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class ProductPackage(models.Model):
    PACKAGE_SIZES = [
        ('500ml', '500 ml'),
        ('1L', '1 Liter'),
        ('2L', '2 Liters'),
        ('5L', '5 Liters'),
        ('10L', '10 Liters'),
        ('20L', '20 Liters'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='packages')
    size = models.CharField(max_length=20, choices=PACKAGE_SIZES)
    bottles_per_carton = models.IntegerField()
    carton_weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    price_per_carton = models.DecimalField(max_digits=10, decimal_places=2)
    # Dealer -> Seller price. Keep existing field to avoid migrations.
    # Admin -> Dealer price is stored in cost_price_per_carton.
    cost_price_per_carton = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_cartons = models.IntegerField(default=5)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.product.name} - {self.size}"

    @property
    def dealer_price_per_carton(self):
        """Price dealer pays to admin/distributor."""
        return self.cost_price_per_carton if self.cost_price_per_carton and self.cost_price_per_carton > 0 else self.price_per_carton

    @property
    def seller_price_per_carton(self):
        """Price seller pays to dealer."""
        return self.price_per_carton