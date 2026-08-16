from django.db import models
from products.models import Product


class ProductionBatch(models.Model):
    BATCH_STATUS = [
        ('planned', 'Planned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    batch_code = models.CharField(max_length=50, unique=True)
    production_date = models.DateField()
    quantity_cartons = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=BATCH_STATUS, default='planned')
    expiry_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.batch_code} - {self.product.name}"
