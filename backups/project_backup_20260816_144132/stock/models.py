from django.db import models
from products.models import ProductPackage
from dealers.models import Dealer


class Warehouse(models.Model):
    name = models.CharField(max_length=150)
    location = models.CharField(max_length=250)
    manager = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class StockEntry(models.Model):
    package = models.ForeignKey(ProductPackage, on_delete=models.CASCADE)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stock_entries')
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='stock_entries', null=True, blank=True)
    quantity_cartons = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.package} @ {self.warehouse}"


class StockTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('in', 'Stock In'),
        ('out', 'Stock Out'),
        ('adjustment', 'Adjustment'),
    ]

    stock_entry = models.ForeignKey(StockEntry, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    quantity_cartons = models.IntegerField()
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.quantity_cartons}"
